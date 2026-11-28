"""Shared compact, read-only queries for CLI and MCP."""
from contextlib import closing
from functools import lru_cache
import re
import sqlite3
from . import database as db
from .native import JINMEI, PERSONAL, get_native, search_jinmei, search_personal, transliterate, verba
from .paths import DATABASE, DATA, VENDOR
from .resources import read_manifest

JAPANESE_SCRIPT = re.compile(r"[\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff"
                             r"\uf900-\ufaff\uff66-\uff9f\U00020000-\U000323af]")

def page(items, limit, offset):
    selected = items[offset:offset + limit]
    for item in selected:
        item.pop("_sort", None)
    more = len(items) > offset + limit
    return {"items": selected, "limit": limit, "offset": offset, "has_more": more,
            "next_offset": offset + limit if more else None}

def sort_key(item):
    priority, text, source, variant, identifier = item["_sort"][:5]
    native_exact = priority == 0 and source in (PERSONAL, JINMEI)
    personal_reading = priority == 1 and source == PERSONAL
    extra = item.get("extra", {})
    population = extra.get("popular") or extra.get("population_estimate") or 0
    return (priority, 0 if personal_reading else 1, -int(population) if personal_reading else 0,
            text, not native_exact, source, variant, identifier)

@lru_cache(maxsize=2)
def _source_index(path, modified_ns):
    with closing(db.connect(path)) as c:
        languages = [r[0] for r in c.execute("SELECT code FROM languages ORDER BY code")]
        row = c.execute("SELECT value FROM meta WHERE key='lexicon_languages'").fetchone()
        if row is None:
            lexicons = [r[0] for r in c.execute(db.LEXICON_LANGUAGES_SQL)]
        else:
            lexicons = row[0].split(",") if row[0] else []
        imports = c.execute("SELECT i.*,s.version FROM imports i JOIN sources s ON s.name=i.source").fetchall()
    return languages, lexicons, imports

class Service:
    def source_unavailable(self, source, limit, offset):
        if not source:
            return None
        if DATABASE.exists():
            with closing(db.connect()) as c:
                if c.execute("SELECT 1 FROM imports WHERE source=?", (source,)).fetchone():
                    return None
        return {**page([], limit, offset), "status": "unavailable", "description": f"Source '{source}' is not indexed. See list_sources."}

    def list_sources(self, include_resources=False):
        backends = []
        languages, lexicons, imports = _source_index(DATABASE, DATABASE.stat().st_mtime_ns) if DATABASE.exists() else ([], [], [])
        for row in imports:
            name = row["source"]
            capabilities = ["lexicon_lookup"] if name in ("jmdict", "kanjidic2", "verba") else ["name_lookup"]
            if name == "kaikki":
                capabilities.append("lexicon_lookup")
            if name in ("onomaverse", "medieval-names"):
                capabilities.append("name_relations")
            if name == "verba":
                capabilities.append("morphology")
            backends.append({"status": "indexed", "capabilities": capabilities, **dict(row)})
        for name, path, capabilities in [
            (JINMEI, VENDOR / JINMEI / "jinmei/mei.json", ["name_lookup"]),
            (PERSONAL, DATA / "raw" / PERSONAL / "japanese_names.sqlite", ["name_lookup"]),
            ("python-romkan", VENDOR / "python-romkan/src/romkan", ["transliteration"]),
        ]:
            backends.append({"source": name, "status": "native" if path.exists() else "unavailable", "languages": ["ja"], "capabilities": capabilities})
        result = {"backends": backends, "indexed_languages": list(languages),
                  "lexicon_languages": list(lexicons), "format": "compact-v1"}
        if include_resources:
            result["resources"] = read_manifest()
        return result

    def search_names(self, query, language=None, category=None, source=None, mode="auto", limit=20, offset=0):
        if source and source not in (JINMEI, PERSONAL):
            unavailable = self.source_unavailable(source, limit, offset)
            if unavailable:
                return unavailable
        amount = offset + limit + 1
        items = db.search(query, ["name"], language, source, category, mode, amount) if DATABASE.exists() else []
        missing = []
        if language in (None, "ja") and mode in ("auto", "text", "reading"):
            for name, function in [(JINMEI, search_jinmei), (PERSONAL, search_personal)]:
                if source and source != name:
                    continue
                if name == JINMEI and not JAPANESE_SCRIPT.search(query):
                    continue
                try:
                    items.extend(function(query, amount, category, mode))
                except (FileNotFoundError, sqlite3.OperationalError) as exc:
                    missing.append({"source": name, "status": "unavailable", "description": str(exc)})
        unique = {i["id"]: i for i in items}
        result = page(sorted(unique.values(), key=sort_key), limit, offset)
        if missing:
            result["unavailable_sources"] = missing
        return result

    def lookup_words(self, query, language=None, source=None, mode="auto", limit=20, offset=0):
        unavailable = self.source_unavailable(source, limit, offset)
        if unavailable:
            return unavailable
        items = db.search(query, ["word", "character"], language, source, mode=mode, amount=offset + limit + 1) if DATABASE.exists() else []
        return page(items, limit, offset)

    def get_entry(self, identifier):
        if identifier.startswith((JINMEI + ":", PERSONAL + ":")):
            item = get_native(identifier)
            if item:
                item["extra"]["knowledge"] = {"senses": [], "etymology": None, "forms": [], "related_words": [], "attestations": []}
                item["extra"]["provenance"] = {"source": item["source"], "record": identifier, "version": next((r.get("version") or r.get("revision") or r.get("acquired_at") for r in read_manifest() if item["source"] in r.get("local_path", "")), None)}
            return item
        if not DATABASE.exists():
            return None
        with closing(db.connect()) as c:
            row = db.entry_row(c, identifier)
            return db.unpack(c, row, detail=True) if row else None

    def find_related_names(self, identifier, relation=None, limit=20, offset=0):
        if not DATABASE.exists():
            return page([], limit, offset)
        with closing(db.connect()) as c:
            entry = db.entry_row(c, identifier)
            if not entry:
                return page([], limit, offset)
            sql = f"""WITH edges AS (
              SELECT right_id AS target,relation,source FROM relations WHERE left_id=?
              UNION ALL SELECT left_id,relation,source FROM relations WHERE right_id=?
            ), related AS MATERIALIZED (
              SELECT target,relation,min(source) AS source FROM edges GROUP BY target,relation
            ), top_hits AS MATERIALIZED (
              SELECT {db.ENTRY_COLUMNS},rel.value AS relation_type,origin.name AS relation_source
              FROM related CROSS JOIN entries e ON e.id=related.target {db.ENTRY_JOINS}
              JOIN labels rel ON rel.id=related.relation JOIN sources origin ON origin.id=related.source
              WHERE (? IS NULL OR rel.value=?)
              ORDER BY search_key,source_name,e.variant,cast(e.legacy_key AS TEXT),relation_type LIMIT ? OFFSET ?
            ) SELECT top_hits.*,{db.DESCRIPTION} FROM top_hits LEFT JOIN records r ON r.id=top_hits.record
              ORDER BY search_key,source_name,variant,cast(legacy_key AS TEXT),relation_type"""
            rows = c.execute(sql, (entry["id"], entry["id"], relation, relation, limit + 1, offset)).fetchall()
            readings = db.readings_for(c, rows)
            items = []
            for row in rows:
                item = db.unpack(c, row, readings[row["id"]])
                item["extra"].update(relation=row["relation_type"], relation_source=row["relation_source"])
                items.append(item)
        result = page(items, limit, 0)
        result.update(offset=offset, next_offset=offset + limit if result["has_more"] else None)
        return result

    def transliterate_name(self, text, scheme="hepburn"):
        return transliterate(text, scheme)

    def analyze_latin(self, text, limit=20):
        return verba(text, limit)
