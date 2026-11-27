"""Query upstream Japanese formats directly and reuse upstream programs."""

from collections import defaultdict
from contextlib import closing
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
import json
import sqlite3
import sys

from .database import kana_key, key
from .paths import DATA, VENDOR

JINMEI = "jinmei-dict"
PERSONAL = "japanese-personal-name-dataset"

def native_entry(identifier, source, text, readings, category, extra):
    return {"id": identifier, "source": source, "kind": "name", "language": "ja", "text": text,
            "readings": readings, "category": category, "description": "", "extra": extra}

def ordered(items, query, amount):
    normalized = key(query)
    for item in items:
        priority = 0 if key(item['text']) == normalized else 1
        item['extra']['match'] = 'text_exact' if priority == 0 else 'reading_exact'
        personal_rank = -int(item['extra'].get('popular') or item['extra'].get('population_estimate') or 0) if priority == 1 and item['source'] == PERSONAL else 0
        item['_sort'] = (priority, key(item['text']), item['source'], 0, item['id'], personal_rank)
    return sorted(items, key=lambda item: (item['_sort'][0], item['_sort'][5] if len(item['_sort']) > 5 else 0,
                                           item['_sort'][1:5]))[:amount]

@lru_cache(maxsize=2)
def jinmei_indexes(group):
    by_reading, by_text = defaultdict(list), defaultdict(list)
    with (VENDOR / JINMEI / "jinmei" / (group + ".json")).open(encoding="utf-8") as f:
        for reading, forms in json.load(f).items():
            entries = [(reading, i, text) for i, text in enumerate(forms)]
            by_reading[kana_key(reading)].extend(entries)
            for entry in entries:
                by_text[kana_key(entry[2])].append(entry)
    return by_reading, by_text

def search_jinmei(query, amount, category=None, mode="auto"):
    result, normalized = [], key(query)
    for group, kind in (("mei", "given"), ("sei", "surname")):
        if category and category not in (kind, "name"):
            continue
        by_reading, by_text = jinmei_indexes(group)
        matches = []
        if mode in ("auto", "reading"):
            matches.extend(by_reading.get(normalized, ()))
        if mode in ("auto", "text"):
            matches.extend(by_text.get(normalized, ()))
        for reading, index, text in dict.fromkeys(matches):
            result.append(native_entry(f"{JINMEI}:{group}:{reading}:{index}", JINMEI, text, [reading], kind, {}))
    return ordered(result, query, amount)

def personal_db():
    return sqlite3.connect((DATA / "raw" / PERSONAL / "japanese_names.sqlite").as_uri() + "?mode=ro", uri=True)

def search_personal(query, amount, category=None, mode="auto"):
    result = []
    normalized = key(query)
    with closing(personal_db()) as c:
        if category != "surname":
            condition, parameters = [], []
            if mode in ("auto", "text"):
                condition.append("k.kanji=?")
                parameters.append(query)
            if mode in ("auto", "reading"):
                condition.extend(["f.reading=?", "f.romaji=?"])
                parameters.extend([normalized, normalized])
            rows = c.execute("SELECT f.id,k.position,k.kanji,f.reading,f.romaji,f.gender,f.popular FROM first_names f JOIN first_name_kanji k ON k.first_name_id=f.id WHERE " + " OR ".join(condition), parameters)
            for row in rows:
                result.append(native_entry(f"{PERSONAL}:first:{row[0]}:{row[1]}", PERSONAL, row[2], [row[3]], "given", {"romaji": row[4], "gender": row[5], "popular": row[6]}))
        if category != "given":
            condition, parameters = [], []
            if mode in ("auto", "text"):
                condition.append("kanji=?")
                parameters.append(query)
            if mode in ("auto", "reading"):
                condition.extend(["reading=?", "romaji=?"])
                parameters.extend([normalized, normalized])
            for row in c.execute("SELECT kanji,reading,romaji,count FROM last_names WHERE " + " OR ".join(condition), parameters):
                result.append(native_entry(f"{PERSONAL}:last:{row[0]}", PERSONAL, row[0], [row[1]], "surname", {"romaji": row[2], "population_estimate": row[3]}))
    return ordered(result, query, amount)

def get_native(identifier):
    if identifier.startswith(JINMEI + ":"):
        _, group, reading, position = identifier.split(":", 3)
        by_reading, _ = jinmei_indexes(group)
        for form_reading, index, text in by_reading.get(key(reading), ()):
            if form_reading == reading and str(index) == position:
                return native_entry(identifier, JINMEI, text, [reading], "given" if group == "mei" else "surname", {})
        return None
    if identifier.startswith(PERSONAL + ":"):
        parts = identifier.split(":")
        with closing(personal_db()) as c:
            if parts[1] == "first":
                row = c.execute("SELECT k.kanji,f.reading,f.romaji,f.gender,f.popular FROM first_names f JOIN first_name_kanji k ON k.first_name_id=f.id WHERE f.id=? AND k.position=?", (int(parts[2]), int(parts[3]))).fetchone()
                return native_entry(identifier, PERSONAL, row[0], [row[1]], "given", {"romaji": row[2], "gender": row[3], "popular": row[4]}) if row else None
            row = c.execute("SELECT kanji,reading,romaji,count FROM last_names WHERE kanji=?", (parts[2],)).fetchone()
            return native_entry(identifier, PERSONAL, row[0], [row[1]], "surname", {"romaji": row[2], "population_estimate": row[3]}) if row else None
    return None

@lru_cache(maxsize=1)
def verba_engine():
    spec = spec_from_file_location("_stephanus_verba", VENDOR / "verba" / "verba.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    module.COLOR = False
    return module

def verba(text, limit=20):
    try:
        module = verba_engine()
        analyses = module.analyze(text, *module._engine())[:limit]
    except FileNotFoundError:
        return {"status": "unavailable", "source": "verba", "description": "Download the verba source first: stephanus fetch --group sources"}
    lines = [text] if analyses else [f"{text}: no analysis found."]
    for analysis in analyses:
        head = f"{analysis['head']}  {analysis['info']}"
        if analysis["enc"]:
            head += f" ({analysis['enc']})"
        lines.append("  " + head.rstrip())
        lines.extend("    " + morph for morph in analysis["morphs"])
        if analysis["meaning"]:
            lines.append("    = " + analysis["meaning"])
    return {"id": "verba:parse:" + text, "source": "verba", "kind": "analysis", "text": text,
            "language": "la", "readings": [], "description": "\n".join(lines),
            "extra": {"mode": "parse", "analyses": analyses}, "status": "available"}

def transliterate(text, scheme="hepburn"):
    # The upstream package's setup.py imports removed `imp`; its actual module works on Python 3.12.
    library = VENDOR / "python-romkan" / "src"
    if not library.exists():
        return {"status": "unavailable", "source": "python-romkan", "description": "Download python-romkan source first."}
    sys.path.insert(0, str(library)) if str(library) not in sys.path else None
    import romkan
    converters = {"hepburn": romkan.to_hepburn, "kunrei": romkan.to_kunrei, "hiragana": romkan.to_hiragana, "katakana": romkan.to_katakana}
    if scheme not in converters:
        raise ValueError("scheme must be hepburn, kunrei, hiragana, or katakana")
    converted = converters[scheme](text)
    return {"source": "python-romkan", "kind": "transliteration", "text": converted, "language": "ja",
            "description": scheme, "extra": {"input": text, "scheme": scheme}}
