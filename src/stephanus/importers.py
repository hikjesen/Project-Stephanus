"""Source-specific imports; native datasets are queried by their own adapters."""

import csv
from contextlib import closing
import gzip
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
import shutil
from urllib.parse import quote
from urllib.request import Request, urlopen

import ijson

from .compact import Builder
from .resources import read_manifest
from .paths import DATA, VENDOR, DATABASE, ROOT

def json_items(pattern, prefix):
    path = next((DATA / "raw" / "jmdict-simplified").glob(pattern), None)
    if path is None:
        raise FileNotFoundError("Dataset not downloaded: " + pattern)
    with path.open("rb") as f:
        yield from ijson.items(f, prefix + ".item", use_float=True)

def jmnedict(w):
    name_types = {"surname", "given", "masc", "fem", "person", "unclass", "full", "male", "female"}
    for row in json_items("jmnedict-*.json", "words"):
        types = [t for tr in row["translation"] for t in tr["type"]]
        if not name_types.intersection(types):
            continue
        categories = list(types)
        if set(types).intersection({"given", "masc", "fem", "male", "female"}) and "given" not in categories:
            categories.append("given")
        forms = row["kanji"] or row["kana"]
        description = "; ".join(t["text"] if isinstance(t, dict) else t for tr in row["translation"] for t in tr["translation"])
        for i, form in enumerate(forms):
            readings = [r["text"] for r in row["kana"] if not row["kanji"] or "*" in r["appliesToKanji"] or form["text"] in r["appliesToKanji"]]
            w.add(f"jmnedict:{row['id']}:{i}", form["text"], "ja", readings=readings, category=",".join(categories), description=description, extra=row)

def jmdict(w):
    for row in json_items("jmdict-*.json", "words"):
        description = "; ".join(g["text"] for s in row["sense"] for g in s["gloss"] if g["lang"] == "eng")
        for i, form in enumerate(row["kanji"] or row["kana"]):
            readings = [r["text"] for r in row["kana"] if not row["kanji"] or "*" in r["appliesToKanji"] or form["text"] in r["appliesToKanji"]]
            w.add(f"jmdict:{row['id']}:{i}", form["text"], "ja", "word", readings, description, extra=row)

def kanjidic(w):
    for row in json_items("kanjidic2-*.json", "characters"):
        rm = row.get("readingMeaning") or {}
        groups = rm.get("groups", [])
        readings = [r["value"] for g in groups for r in g["readings"] if r["type"].startswith("ja_")] + rm.get("nanori", [])
        description = "; ".join(m["value"] for g in groups for m in g["meanings"] if m["lang"] == "en")
        w.add("kanjidic2:" + row["literal"], row["literal"], "ja", "character", readings, description, extra=row)

def medieval(w):
    for filename in ["app_name_data.csv", "app_variations.csv"]:
        with (VENDOR / "medieval-names" / filename).open(encoding="utf-8-sig", newline="") as f:
            for index, row in enumerate(csv.DictReader(f)):
                name = row["NAME"]
                # CNF groups supply stable links without inventing a language for a citation.
                canonical = row.get("CNF") or name
                root = w.add("medieval-names:canonical:" + canonical, canonical, description=row.get("ETYMOLOGY", ""), category="given", extra={"LINK": row.get("LINK"), "ORIGIN": row.get("ORIGIN")})
                identifier = w.add(f"medieval-names:{filename}:{index}", name, description="; ".join(row.get(k, "") for k in ("MEANING", "ETYMOLOGY", "NOTES") if row.get(k) not in (None, "NA", "")), category="given", extra=row)
                w.relation(root, identifier, "historical_variant", "medieval-names")

def onomaverse(w):
    directory = DATA / "raw" / "onomaverse"
    paths = list(directory.glob("*.csv"))
    if not paths:
        raise FileNotFoundError("Onomaverse CSV release not downloaded")
    for path in sorted(paths):
        with path.open(encoding="utf-8-sig", newline="") as f:
            for index, row in enumerate(csv.DictReader(f)):
                base = "onomaverse:" + row["name_id"]
                name_type = row.get("type") or ("surname" if row["name_id"].endswith("-sn") else "given")
                name_type = "given" if name_type == "forename" else name_type
                entry = w.add(base, row["name"], category=name_type)
                if path.name == "name-equivalence.csv":
                    target = w.add("onomaverse:" + row["related_id"], row["related_name"], category="surname" if row["related_id"].endswith("-sn") else "given", extra={"name_id": row["related_id"]})
                    w.relation(entry, target, row["relation"], "onomaverse")
                elif path.name == "name-transliterations.csv":
                    localized = w.add(f"onomaverse:localized:{index}", row["localized_form"], row["lang_code"], category=name_type, extra=row)
                    w.relation(entry, localized, "transliteration", "onomaverse")
                else:
                    w.supplement(entry, path.stem, row)

def cltk(w):
    with (VENDOR / "latin-proper-names" / "proper_names.txt").open(encoding="utf-8") as f:
        for i, line in enumerate(f):
            text = line.strip()
            if text:
                w.add(f"latin-proper-names:{i}", text, "la", category="proper_name", description="PHI5 classical proper-name word list; persons and places.")

def kaikki_romanizations(row):
    readings = [sound["roman"] for sound in row.get("sounds", []) if sound.get("roman")]
    readings.extend(form["form"] for form in row.get("forms", [])
                    if form.get("form") and "romanization" in form.get("tags", []))
    return list(dict.fromkeys(readings))

def kaikki(w, languages):
    directory = DATA / "raw" / "kaikki"
    raw = directory / "raw-wiktextract-data.jsonl.gz"
    extracted = directory / "ja-la.jsonl"
    use_raw = raw.is_file() or not languages <= {"ja", "la"}
    reader = gzip.open(raw, "rt", encoding="utf-8") if use_raw else extracted.open(encoding="utf-8")
    selected = re.compile(r'"lang_code"\s*:\s*"(?:' + "|".join(map(re.escape, sorted(languages))) + r')"')
    with reader:
        for i, line in enumerate(reader):
            if not selected.search(line):
                continue
            row = json.loads(line)
            language = row.get("lang_code")
            if language not in languages:
                continue
            readings = kaikki_romanizations(row)
            kind = "name" if row.get("pos") in ("name", "proper-noun") else "word"
            w.add(f"kaikki:{i}", row.get("word", ""), language, kind, readings, category=row.get("pos", ""), extra=row)


KAIKKI_LANGUAGES = {
    "fr": "French", "it": "Italian", "es": "Spanish", "pt": "Portuguese", "en": "English",
    "grc": "Ancient Greek", "el": "Greek", "de": "German", "non": "Old Norse", "sv": "Swedish",
    "is": "Icelandic", "ga": "Irish", "cy": "Welsh", "gd": "Scottish Gaelic", "eo": "Esperanto",
    "nl": "Dutch", "da": "Danish", "no": "Norwegian", "br": "Breton", "ang": "Old English",
    "ro": "Romanian", "ca": "Catalan", "gl": "Galician", "ru": "Russian",
    "pl": "Polish", "cs": "Czech", "uk": "Ukrainian", "fi": "Finnish", "hu": "Hungarian",
    "tr": "Turkish", "ar": "Arabic", "he": "Hebrew", "fa": "Persian", "zh": "Chinese",
    "ko": "Korean", "sa": "Sanskrit", "hi": "Hindi", "vi": "Vietnamese", "id": "Indonesian",
}

def append_kaikki(languages, input=None, keep_forms=False, force=False, database=DATABASE):
    """Append selected Kaikki language files directly to an installed compact database."""
    from collections import Counter

    selected = {}
    for item in filter(None, map(str.strip, languages.split(","))):
        code, sep, name = item.partition(":")
        code = code.strip().lower()
        name = name.strip() if sep else KAIKKI_LANGUAGES.get(code)
        if not code or not name:
            raise ValueError(f"Expected a known Kaikki code or code:LanguageName, got {item!r}")
        selected[code] = name
    if not selected:
        raise ValueError("Select at least one Kaikki language")
    if not database.is_file():
        raise FileNotFoundError(f"Compact database not found: {database}")

    results = []
    c = sqlite3.connect(database)
    try:
        builder = Builder(c, read_manifest(), incremental=True)
        next_legacy = c.execute("""SELECT coalesce(max(cast(e.legacy_key AS INTEGER)),0)+1
            FROM entries e JOIN sources s ON s.id=e.source WHERE s.name='kaikki'""").fetchone()[0]
        changed = False
        for language, name in selected.items():
            existing = c.execute("""SELECT 1 FROM entries e JOIN sources s ON s.id=e.source
                JOIN languages l ON l.id=e.language WHERE s.name='kaikki' AND l.code=? LIMIT 1""", (language,)).fetchone()
            if existing and not force:
                results.append({"language": language, "status": "skipped", "entries": 0})
                continue
            if input:
                path = Path(input)
                if not path.is_file():
                    raise FileNotFoundError(path)
                temporary = None
            else:
                temporary = TemporaryDirectory()
                filename = f"kaikki.org-dictionary-{name.replace(' ', '')}.jsonl.gz"
                url = f"https://kaikki.org/dictionary/{quote(name, safe='')}/{filename}"
                path = Path(temporary.name) / "dictionary.jsonl.gz"
                print(f"[kaikki] downloading {language} ({name})...", file=sys.stderr, flush=True)
                try:
                    req = Request(url, headers={"User-Agent": "Project-Stephanus/0.1"})
                    with urlopen(req, timeout=180) as response, path.open("wb") as output:
                        shutil.copyfileobj(response, output, length=1024 * 1024)
                except Exception:
                    temporary.cleanup()
                    raise
            opener = gzip.open if path.suffix.lower() == ".gz" else open
            imported = 0
            try:
                with opener(path, "rt", encoding="utf-8") as stream:
                    for line in stream:
                        if not line.strip():
                            continue
                        row = json.loads(line)
                        if row.get("lang_code") != language:
                            continue
                        pos = row.get("pos", "")
                        senses = row.get("senses", [])
                        pure_form = bool(senses) and all(sense.get("form_of") or sense.get("alt_of") for sense in senses)
                        if pure_form and not keep_forms and pos not in ("name", "proper-noun"):
                            continue
                        text = row.get("word", "")
                        if not text:
                            continue
                        builder.add(f"kaikki:{next_legacy}", text, language,
                                    "name" if pos in ("name", "proper-noun") else "word",
                                    kaikki_romanizations(row), category=pos, extra=row)
                        next_legacy += 1
                        imported += 1
            finally:
                if temporary:
                    temporary.cleanup()
            builder.checkpoint()
            changed = True
            print(f"[kaikki] imported {language}: {imported} entries", file=sys.stderr, flush=True)
            results.append({"language": language, "status": "imported", "entries": imported})
        if changed:
            builder.finish()
        else:
            c.commit()
        c.execute("PRAGMA journal_mode=DELETE")
    finally:
        c.close()
    return {"imports": results}

IMPORTERS = {"jmnedict": jmnedict, "jmdict": jmdict, "kanjidic2": kanjidic, "medieval-names": medieval,
             "onomaverse": onomaverse, "latin-proper-names": cltk, "kaikki": kaikki, "verba": Builder.verba}

def import_data(source=None, languages="ja,la"):
    """Reuse an installed database or publish a completed build from local inputs."""
    if source is not None and source not in IMPORTERS:
        raise ValueError(f"Unknown import source: {source}")
    selected = {code.strip().lower() for code in languages.split(",") if code.strip()}
    if not selected:
        raise ValueError("Select at least one Kaikki language")
    if DATABASE.exists():
        with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)) as c:
            return [{"source": row[0], "entries": row[1], "status": "indexed"}
                    for row in c.execute("SELECT source,entries FROM imports") if source is None or row[0] == source]
    summary = []
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATABASE.parent) as directory:
        candidate = Path(directory) / DATABASE.name
        with closing(sqlite3.connect(candidate)) as c:
            builder = Builder(c, read_manifest())
            for name, importer in IMPORTERS.items():
                if source and source != name:
                    continue
                try:
                    if name == "kaikki":
                        importer(builder, selected)
                    elif name == "verba":
                        importer(builder, ROOT)
                    else:
                        importer(builder)
                except FileNotFoundError as exc:
                    if builder.counts[name]:
                        raise
                    summary.append({"source": name, "status": "unavailable", "entries": 0, "error": str(exc)})
                else:
                    summary.append({"source": name, "status": "imported", "entries": builder.counts[name]})
            if not builder.counts:
                return {"imports": summary}
            builder.finish()
        candidate.replace(DATABASE)
    return {"imports": summary, "compact": {"database_bytes": DATABASE.stat().st_size,
            "sources": dict(builder.counts), "languages": list(builder.languages)}}
