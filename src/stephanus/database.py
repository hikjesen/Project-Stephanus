"""Compact knowledge index with integer references and source-local public IDs."""
from contextlib import closing
import json
import sqlite3
import unicodedata
import zlib
from collections import defaultdict
from functools import lru_cache
import re
from .paths import DATABASE

KINDS = {1: "name", 2: "word", 3: "character"}
MATCHES = {0: "text_exact", 1: "reading_exact", 2: "prefix", 3: "meaning"}
JSON_DICTIONARY = (b'{"senses":[{"id":0,"glosses":[],"tags":[],"pos":[],"written_forms":[],"readings":[],'
 b'"field":[],"dialect":[],"source_words":[],"related":[],"notes":[],"antonyms":[]}],'
 b'"etymology":"","forms":[],"related_words":[{"text":"","relation":"","grammar":""}],'
 b'"attestations":[{"NAME":"","CNF":"","ORIGIN":"","AREA":"","EARLIEST":"","LATEST":"","CASE":"","GENDER":"","CITATION":"","LINK":""}],'
 b'"pronunciations":[],"principal_parts":[],"grammar":{},"latin_equivalents":[],"headings":[],"name_id":"","country":"","frequency":0')

def description_text(value):
    return zlib.decompress(value).decode("utf-8") if isinstance(value, bytes) else value

KANA_FOLD = str.maketrans({
    **{c: c - 0x60 for c in range(0x30A1, 0x30F7)},
    ord("æ"): "ae", ord("œ"): "oe", ord("ø"): "o", ord("þ"): "th", ord("ð"): "d", ord("ł"): "l",
})

def kana_key(text):
    return unicodedata.normalize("NFKC", str(text)).casefold().strip().translate(KANA_FOLD)

def key(text):
    s = str(text)
    if s.isascii():
        return s.lower().strip()
    s = kana_key(s)
    if s.isascii():
        return s
    return unicodedata.normalize("NFC", "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn" or ord(c) in (0x3099, 0x309A)
    ))

LEXICON_LANGUAGES_SQL = """SELECT DISTINCT l.code FROM entries e JOIN languages l ON l.id=e.language
    WHERE e.kind IN (2, 3) ORDER BY l.code"""

def connect(path=None):
    c = sqlite3.connect((path or DATABASE).as_uri() + "?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    c.create_function("stephanus_description", 1, description_text, deterministic=True)
    register_blocks(c)
    return c

def register_blocks(c):
    @lru_cache(maxsize=512)
    def block(identifier):
        return decode(c.execute("SELECT data FROM knowledge_blocks WHERE id=?", (identifier,)).fetchone()[0])
    def record(identifier, field):
        if identifier is None:
            return None
        item = block((identifier - 1) // 256)[(identifier - 1) % 256]
        value = item[field]
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")) if field == 2 and value else None if field == 2 else value
    c.create_function("stephanus_record", 2, record, deterministic=True)

def split_id(identifier):
    source, value = identifier.split(":", 1)
    variant = 0
    if source in ("jmnedict", "jmdict"):
        record, form = value.rsplit(":", 1)
        value = (int(record) << 16) | int(form)
    elif source == "onomaverse" and value.startswith("localized:"):
        variant, value = 1, int(value.split(":", 1)[1])
    elif source == "medieval-names":
        prefix, value = value.split(":", 1)
        variant = {"canonical": 0, "app_name_data.csv": 1, "app_variations.csv": 2}[prefix]
        if variant:
            value = int(value)
    elif source in ("kaikki", "latin-proper-names"):
        value = int(value)
    elif source == "verba":
        prefix, value = value.split(":", 1)
        variant = {"ls": 1, "sh": 2}[prefix]
        if variant == 2:
            value = int(value)
    return source, variant, value

def public_id(source, variant, value):
    if source in ("jmnedict", "jmdict"):
        value = f"{value >> 16}:{value & 65535}"
    elif source == "onomaverse" and variant:
        value = f"localized:{value}"
    elif source == "medieval-names":
        value = f"{('canonical', 'app_name_data.csv', 'app_variations.csv')[variant]}:{value}"
    elif source == "verba":
        value = f"{('unused', 'ls', 'sh')[variant]}:{value}"
    return f"{source}:{value}"

def encode(data):
    if not data:
        return None
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    compressor = zlib.compressobj(level=9, zdict=JSON_DICTIONARY)
    packed = compressor.compress(raw) + compressor.flush()
    return b"d" + packed if len(packed) < len(raw) else b"j" + raw

def decode(blob):
    if not blob:
        return {}
    if isinstance(blob, str):
        return json.loads(blob)
    if blob[:1] == b"d":
        decoder = zlib.decompressobj(zdict=JSON_DICTIONARY)
        return json.loads(decoder.decompress(blob[1:]) + decoder.flush())
    return json.loads(zlib.decompress(blob[1:]) if blob[:1] == b"z" else blob[1:])

ENTRY_COLUMNS = """e.id,e.source,e.variant,e.legacy_key,e.kind,e.record,
 e.language AS language_id,s.name AS source_name,s.version AS source_version,l.code AS language,
 t.text,coalesce(t.search_key,t.text) AS search_key,cat.value AS category"""
ENTRY_JOINS = """JOIN sources s ON s.id=e.source JOIN languages l ON l.id=e.language
 JOIN strings t ON t.id=e.form LEFT JOIN labels cat ON cat.id=e.category"""
DESCRIPTION = "coalesce(stephanus_description(r.description),'') AS description"
SELECT = f"""SELECT {ENTRY_COLUMNS},{DESCRIPTION},r.data,r.record_key
 FROM entries e {ENTRY_JOINS} LEFT JOIN records r ON r.id=e.record"""

def entry_row(c, identifier):
    try:
        source, variant, value = split_id(identifier)
    except (ValueError, KeyError):
        return None
    return c.execute(SELECT + " WHERE s.name=? AND e.variant=? AND e.legacy_key=?", (source, variant, value)).fetchone()

def readings_for(c, rows):
    ids = list(dict.fromkeys(row["id"] for row in rows))
    readings = defaultdict(list)
    if ids:
        placeholders = ",".join("?" for _ in ids)
        for entry, reading in c.execute(f"""SELECT r.entry,t.text FROM readings r JOIN strings t ON t.id=r.reading
                WHERE r.entry IN ({placeholders}) ORDER BY r.entry,r.ordinal""", ids):
            readings[entry].append(reading)
    return readings

@lru_cache(maxsize=2)
def label_values(path, modified_ns):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as c:
        return dict(c.execute("SELECT id,value FROM labels"))

def unpack(c, row, readings=None, detail=False):
    source = row["source_name"]
    if readings is None:
        readings = readings_for(c, [row])[row["id"]]
    result = {"id": public_id(source, row["variant"], row["legacy_key"]), "source": source,
              "kind": KINDS[row["kind"]], "language": row["language"], "text": row["text"],
              "category": row["category"] or "", "readings": readings,
              "description": row["description"] if detail else row["description"][:240], "extra": {}}
    if "priority" in row.keys():
        result["extra"]["match"] = ("meaning" if row["priority"] == 2 and source == "verba" and row["variant"] == 2
                                    else MATCHES[row["priority"]])
        result["_sort"] = (row["priority"], row["search_key"], source, row["variant"], str(row["legacy_key"]))
    if not detail:
        if source == "kaikki" and not row["record"]:
            result["extra"]["is_form"] = True
        return result
    knowledge = {"senses": [], "etymology": None, "forms": [], "related_words": [], "attestations": []}
    knowledge.update(decode(row["data"]))
    if knowledge["forms"]:
        labels = label_values(DATABASE, DATABASE.stat().st_mtime_ns)
        knowledge["forms"] = [{"text": f[0], "tags": labels.get(f[1], "").split("|") if f[1] else []} for f in knowledge["forms"]]
    aliases = [{"text": r[0], "language": row["language"], "tags": r[1].split("|") if r[1] else [], "relation": {1: "form_of", 2: "alt_of"}[r[2]]}
               for r in c.execute("SELECT t.text,coalesce(g.value,''),a.relation FROM aliases a JOIN strings t ON t.id=a.target LEFT JOIN labels g ON g.id=a.tags WHERE a.entry=?", (row["id"],))]
    if aliases:
        knowledge["lemma_links"] = aliases
        for alias in aliases:
            targets = c.execute(SELECT + " WHERE t.text=? AND e.language=? AND e.source=? AND e.record>0 LIMIT 5", (alias["text"], row["language_id"], row["source"])).fetchall()
            alias["entry_ids"] = [public_id(source, r["variant"], r["legacy_key"]) for r in targets]
            for target in targets:
                data = decode(target["data"])
                knowledge["senses"].extend(data.get("senses", []))
                if not knowledge["etymology"]:
                    knowledge["etymology"] = data.get("etymology")
        result["description"] = "; ".join(f"{a['relation']} {a['text']} ({', '.join(a['tags'])})" for a in aliases)
    supplements = [{"dataset": r[0], "data": decode(r[1])} for r in c.execute("SELECT g.value,p.data FROM supplements p JOIN labels g ON g.id=p.dataset WHERE p.entry=?", (row["id"],))]
    if supplements:
        knowledge["supplements"] = supplements
    result["extra"] = {"knowledge": knowledge, "provenance": {"source": source,
        "version": row["source_version"], "record": row["record_key"] or result["id"],
        "retention": "purpose-specific knowledge; source full text removed"}}
    return result

SOURCE_RANK = {"jmdict": 0, "verba": 0, "medieval-names": 0, "kanjidic2": 1, "kaikki": 2}
PAREN_RE = re.compile(r"\s*\([^)]*\)")

GLOSS_PREFIX_RE = re.compile(r"^(?:the|an?|to)\s+")

def _meaning_rank(row, normalized_query, word_pattern):
    description = row["description"] or ""
    glosses = [GLOSS_PREFIX_RE.sub("", key(PAREN_RE.sub("", part))) for part in description.split(";") if part.strip()]
    glosses = [g for g in glosses if g]
    source = row["source_name"]
    matched_len = len(description)
    if glosses and glosses[0] == normalized_query:
        gloss_rank, matched_len = 0, len(glosses[0])
    elif normalized_query in glosses:
        gloss_rank = 0 if source == "kanjidic2" and normalized_query in glosses[:2] else 1
        matched_len = len(normalized_query)
    else:
        starts = [g for g in glosses if g.startswith(normalized_query) and (len(g) == len(normalized_query) or not g[len(normalized_query)].isalnum())]
        if starts:
            gloss_rank = 2 if glosses and glosses[0] == starts[0] else 3
            matched_len = len(starts[0])
        elif word_pattern and word_pattern.search(key(description)):
            gloss_rank = 4
        else:
            gloss_rank = 5

    text = row["text"]
    if source == "kanjidic2":
        script_rank = 0 if all(0x4E00 <= ord(ch) <= 0x9FFF for ch in text) else 1
    elif row["language"] == "ja":
        script_rank = 1 if text.isascii() or key(text).isascii() else 0
    else:
        script_rank = 0
    return (gloss_rank, script_rank, SOURCE_RANK.get(source, 3), len(text), matched_len,
            row["search_key"], source, row["variant"], str(row["legacy_key"]))

def search(query, kinds, language=None, source=None, category=None, mode="auto", amount=21):
    normalized = key(query)
    if not normalized:
        return []
    ordinary, ordinary_params, meaning_clause, meaning_params = [], [], None, []
    form = "FROM strings t CROSS JOIN entries e ON e.form=t.id WHERE "
    index_key = "coalesce(t.search_key,t.text)"
    smith_hall = "(e.source=(SELECT id FROM sources WHERE name='verba') AND e.variant=2)"
    if mode in ("auto", "text"):
        exclude = f"COALESCE({smith_hall},0)=0"
        ordinary += [f"SELECT e.id,0 AS priority {form}{index_key}=? AND {exclude}",
                     f"SELECT e.id,2 AS priority {form}{index_key}>=? AND {index_key}<? AND {exclude}"]
        ordinary_params += [normalized, normalized, normalized + "\U0010ffff"]
    if mode in ("auto", "reading"):
        ordinary.append(f"SELECT r.entry AS id,1 AS priority FROM strings t CROSS JOIN readings r ON r.reading=t.id WHERE {index_key}=?")
        ordinary_params.append(normalized)
    if mode in ("auto", "meaning") and "word" in kinds and source in (None, "verba"):
        ordinary.append(f"SELECT e.id,2 AS priority {form}{index_key}=? AND {smith_hall}")
        ordinary_params.append(normalized)
    if mode in ("auto", "meaning"):
        terms = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", query))
        if terms:
            meaning_clause = "SELECT e.id,3 AS priority FROM record_fts f CROSS JOIN entries e ON e.record=f.rowid WHERE record_fts MATCH ? AND e.record>0"
            meaning_params = [" AND ".join('"' + term + '"' for term in terms)]
    if not ordinary and meaning_clause is None:
        if mode not in ("auto", "text", "reading", "meaning"):
            raise ValueError("mode must be auto, text, reading, or meaning")
        return []

    kind_ids = [identifier for identifier, name in KINDS.items() if name in kinds]
    predicates = ["e.kind IN (" + ",".join("?" for _ in kind_ids) + ")"]
    filter_params = list(kind_ids)
    for column, value in (("l.code", language), ("s.name", source)):
        if value:
            predicates.append(column + "=?")
            filter_params.append(value)
    if category:
        predicates.append("instr(','||cat.value||',',','||?||',')>0")
        filter_params.append(category)
    filters = " AND ".join(predicates)
    results = []
    with closing(connect()) as c:
        if ordinary:
            sql = f"""WITH matches AS ({' UNION ALL '.join(ordinary)}),
              best AS MATERIALIZED (SELECT id,min(priority) AS priority FROM matches GROUP BY id),
              top_hits AS MATERIALIZED (
                SELECT best.priority,{ENTRY_COLUMNS}
                FROM best CROSS JOIN entries e ON e.id=best.id {ENTRY_JOINS}
                WHERE {filters}
                ORDER BY priority,search_key,source_name,e.variant,cast(e.legacy_key AS TEXT) LIMIT ?
              )
              SELECT top_hits.*,{DESCRIPTION} FROM top_hits LEFT JOIN records r ON r.id=top_hits.record
              ORDER BY priority,search_key,source_name,variant,cast(legacy_key AS TEXT)"""
            rows = c.execute(sql, [*ordinary_params, *filter_params, amount]).fetchall()
            readings = readings_for(c, rows)
            results.extend(unpack(c, row, readings[row["id"]]) for row in rows)
        if meaning_clause and len(results) < amount:
            cap = -1 if (language or source) else 5000
            sql = f"""WITH matches AS ({meaning_clause}),
              best AS MATERIALIZED (SELECT id,min(priority) AS priority FROM matches GROUP BY id),
              filtered AS MATERIALIZED (
                SELECT best.priority,{ENTRY_COLUMNS}
                FROM best CROSS JOIN entries e ON e.id=best.id {ENTRY_JOINS}
                WHERE {filters} ORDER BY e.record LIMIT ?
              )
              SELECT filtered.*,{DESCRIPTION} FROM filtered LEFT JOIN records r ON r.id=filtered.record"""
            rows = c.execute(sql, [*meaning_params, *filter_params, cap]).fetchall()
            ordinary_ids = {item["id"] for item in results}
            word_pattern = re.compile(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)")
            scored = []
            for row in rows:
                pid = public_id(row["source_name"], row["variant"], row["legacy_key"])
                if pid not in ordinary_ids:
                    scored.append((_meaning_rank(row, normalized, word_pattern), row))
            scored.sort(key=lambda pair: pair[0])
            top_rows = [row for _, row in scored[:amount - len(results)]]
            readings = readings_for(c, top_rows)
            for row in top_rows:
                results.append(unpack(c, row, readings[row["id"]]))
    return results[:amount]
