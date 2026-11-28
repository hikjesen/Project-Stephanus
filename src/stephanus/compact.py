"""One-pass purpose-specific extraction; no raw-record archive, hashing or acceptance."""
from collections import Counter
from datetime import datetime, timezone
import json
import re
from .database import LEXICON_LANGUAGES_SQL, decode, encode, key, register_blocks, split_id

SCHEMA = """
PRAGMA page_size=4096;
PRAGMA journal_mode=OFF;
PRAGMA synchronous=OFF;
PRAGMA temp_store=MEMORY;
PRAGMA cache_size=-196608;
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
CREATE TABLE sources(id INTEGER PRIMARY KEY,name TEXT UNIQUE,version TEXT);
CREATE TABLE languages(id INTEGER PRIMARY KEY,code TEXT UNIQUE);
CREATE TABLE labels(id INTEGER PRIMARY KEY,value TEXT);
CREATE TABLE strings(id INTEGER PRIMARY KEY,text TEXT,search_key TEXT);
CREATE TABLE knowledge_blocks(id INTEGER PRIMARY KEY,data BLOB);
CREATE TABLE record_ids(id INTEGER PRIMARY KEY);
CREATE VIEW records AS SELECT id,stephanus_record(id,0) AS record_key,
 stephanus_record(id,1) AS description,stephanus_record(id,2) AS data FROM record_ids;
CREATE VIEW record_search AS SELECT id,description FROM records;
CREATE VIRTUAL TABLE record_fts USING fts5(description,content='record_search',content_rowid='id',columnsize=0,detail=none,tokenize='unicode61 remove_diacritics 2');
CREATE TABLE imports(source TEXT PRIMARY KEY,entries INTEGER,imported_at TEXT);
CREATE TABLE entries(id INTEGER PRIMARY KEY,source INTEGER,variant INTEGER,legacy_key,
 form INTEGER,language INTEGER,kind INTEGER,category INTEGER,record INTEGER);
CREATE TABLE readings(entry INTEGER,ordinal INTEGER,reading INTEGER,PRIMARY KEY(entry,ordinal)) WITHOUT ROWID;
CREATE TABLE aliases(entry INTEGER,target INTEGER,tags INTEGER,relation INTEGER,
 PRIMARY KEY(entry,target,tags,relation)) WITHOUT ROWID;
CREATE TABLE relations(left_id INTEGER,right_id INTEGER,relation INTEGER,source INTEGER,
 PRIMARY KEY(left_id,right_id,relation,source)) WITHOUT ROWID;
CREATE TABLE supplements(entry INTEGER,dataset INTEGER,ordinal INTEGER,data BLOB,
 PRIMARY KEY(entry,dataset,ordinal)) WITHOUT ROWID;
"""

def clean(value):
    return re.sub(r"[\x00-\x1f]", "", str(value or "")).strip()

class Builder:
    def __init__(self, c, manifest, incremental=False):
        self.c = c
        register_blocks(c)
        self.incremental = incremental
        if not incremental:
            c.executescript(SCHEMA)
        self.manifest = manifest
        if incremental:
            self.strings = {}
            updates = []
            for identifier, text, stored in c.execute("SELECT id,text,search_key FROM strings"):
                self.strings[text] = identifier
                normalized = key(text)
                expected = normalized if normalized != text else None
                if stored != expected:
                    updates.append((expected, identifier))
            if updates:
                c.executemany("UPDATE strings SET search_key=? WHERE id=?", updates)
            self.labels = dict(c.execute("SELECT value,id FROM labels"))
            self.languages = dict(c.execute("SELECT code,id FROM languages"))
            self.sources = dict(c.execute("SELECT name,id FROM sources"))
            self.next_ids = {
                "strings": max(self.strings.values(), default=0) + 1,
                "labels": max(self.labels.values(), default=0) + 1,
                "languages": max(self.languages.values(), default=0) + 1,
                "sources": max(self.sources.values(), default=0) + 1,
            }
            self.next_record = c.execute("SELECT coalesce(max(id),0) FROM record_ids").fetchone()[0]
            tail_size = self.next_record % 256
            if tail_size:
                block = (self.next_record - 1) // 256
                self.records = decode(c.execute("SELECT data FROM knowledge_blocks WHERE id=?", (block,)).fetchone()[0])
            else:
                self.records = []
        else:
            self.strings, self.labels, self.languages, self.sources = {}, {}, {}, {}
            self.next_ids = {"strings": 1, "labels": 1, "languages": 1, "sources": 1}
            self.next_record = 0
            self.records = []
        self.record_ids, self.linked_entries = {}, {}
        self.counts = Counter()
        self.supplement_ordinals = Counter()

    def intern(self, table, cache, value):
        if value not in cache:
            identifier = self.next_ids[table]
            self.next_ids[table] = identifier + 1
            if table == "strings":
                normalized = key(value)
                self.c.execute("INSERT INTO strings VALUES (?,?,?)", (identifier, value, normalized if normalized != value else None))
            else:
                self.c.execute(f"INSERT INTO {table} VALUES (?,?)", (identifier, value))
            cache[value] = identifier
        return cache[value]

    def text(self, value):
        return self.intern("strings", self.strings, str(value))

    def label(self, value):
        return self.intern("labels", self.labels, value) if value else 0

    def source(self, name):
        if name not in self.sources:
            source_id = self.next_ids["sources"]
            self.next_ids["sources"] = source_id + 1
            prefix = "jmdict-simplified" if name in ("jmdict", "jmnedict", "kanjidic2") else name
            versions = list(dict.fromkeys(r.get("version") or r.get("revision") or r.get("acquired_at", "") for r in self.manifest if prefix in r.get("local_path", "").replace("\\", "/")))
            self.c.execute("INSERT INTO sources VALUES (?,?,?)", (source_id, name, "; ".join(v for v in versions if v) or "2026-11-10 local snapshot"))
            self.sources[name] = source_id
        return self.sources[name]

    def project(self, source, description, extra):
        data, aliases = {}, []
        if source == "jmdict":
            senses = []
            for index, sense in enumerate(extra.get("sense", [])):
                glosses = [g["text"] for g in sense.get("gloss", []) if g.get("lang") == "eng"]
                item = {"id": index, "glosses": glosses}
                for field, target in [("partOfSpeech", "pos"), ("field", "field"), ("dialect", "dialect"), ("misc", "tags"), ("info", "notes"), ("languageSource", "source_words"), ("related", "related"), ("antonym", "antonyms")]:
                    if sense.get(field):
                        item[target] = sense[field]
                for field, target in [("appliesToKanji", "written_forms"), ("appliesToKana", "readings")]:
                    if sense.get(field) not in (None, [], ["*"]):
                        item[target] = sense[field]
                senses.append(item)
            data["senses"] = senses
        elif source == "kanjidic2":
            rm = extra.get("readingMeaning") or {}
            data["senses"] = [{"glosses": [v["value"] for v in g.get("meanings", []) if v.get("lang") == "en"]} for g in rm.get("groups", [])]
            data["pronunciations"] = [v for g in rm.get("groups", []) for v in g.get("readings", []) if v.get("type", "").startswith("ja_")]
            data["nanori"] = rm.get("nanori", [])
            variants = (extra.get("misc") or {}).get("variants")
            if variants:
                data["variants"] = variants
        elif source == "medieval-names":
            allowed = {"NAME", "CNF", "ORIGIN", "AREA", "EARLIEST", "LATEST", "CASE", "GENDER", "CITATION", "LINK", "ETYMOLOGY", "MEANING"}
            history = {k: v for k, v in extra.items() if k in allowed - {"ETYMOLOGY", "MEANING"} and v not in (None, "", "NA")}
            data["attestations"] = [history] if history else []
            etymology = extra.get("ETYMOLOGY")
            meaning = extra.get("MEANING")
            data["etymology"] = etymology if etymology not in (None, "", "NA") else None
            data["senses"] = [{"glosses": [meaning]}] if meaning not in (None, "", "NA") else []
            description = "; ".join(v for v in (meaning, etymology) if v not in (None, "", "NA"))
        elif source == "onomaverse":
            description = ""
        elif source == "latin-proper-names":
            description = ""
        elif source == "kaikki":
            senses = extra.get("senses", [])
            pure_form = bool(senses) and all(s.get("form_of") or s.get("alt_of") for s in senses)
            for sense in senses:
                for field, relation in [("form_of", 1), ("alt_of", 2)]:
                    for link in sense.get(field, []):
                        if link.get("word"):
                            aliases.append((self.text(link["word"]), self.label("|".join(sense.get("tags", []))), relation))
            if pure_form:
                return {}, "", aliases
            normalized_senses = []
            for index, sense in enumerate(senses):
                item = {"id": index, "glosses": sense.get("glosses", [])}
                for field in ("tags", "topics", "qualifier", "form_of", "alt_of"):
                    if sense.get(field):
                        item[field] = sense[field]
                normalized_senses.append(item)
            data["senses"] = normalized_senses
            data["pos"] = extra.get("pos", "")
            if extra.get("etymology_text"):
                data["etymology"] = extra["etymology_text"]
            if extra.get("etymology_links"):
                data["source_words"] = extra["etymology_links"]
            forms = set()
            for form in extra.get("forms", []):
                if form.get("form"):
                    forms.add((form["form"], self.label("|".join(form.get("tags", [])))))
            if forms:
                data["forms"] = sorted(forms)
            related = []
            for field in ("related", "synonyms", "antonyms", "derived", "descendants", "hypernyms", "hyponyms"):
                for word in extra.get(field, []):
                    if word.get("word"):
                        item = {"text": word["word"], "relation": field}
                        for k in ("lang_code", "sense", "tags"):
                            if word.get(k):
                                item[k] = word[k]
                        related.append(item)
            if related:
                data["related_words"] = related
            pronunciations = [{k: v for k, v in sound.items() if k in ("ipa", "roman", "other", "tags")} for sound in extra.get("sounds", [])]
            if any(pronunciations):
                data["pronunciations"] = [p for p in pronunciations if p]
            description = "; ".join(g for s in normalized_senses for g in s["glosses"])
            if data.get("etymology"):
                description += ("; " if description else "") + data["etymology"]
        return data, description, aliases

    def add(self, identifier, text, language="und", kind="name", readings=(), description="", category="", extra=None, *, data=None):
        source, variant, legacy = split_id(identifier)
        linked = source in ("onomaverse", "medieval-names")
        if linked and identifier in self.linked_entries:
            return self.linked_entries[identifier]
        sid = self.source(source)
        shared = source in ("jmnedict", "jmdict")
        record_key = legacy >> 16 if shared else legacy
        cache_key = (sid, record_key)
        aliases = []
        if shared and cache_key in self.record_ids:
            rid = self.record_ids[cache_key]
        else:
            if data is None:
                data, description, aliases = self.project(source, description, extra or {})
            rid = self.add_record(record_key, description, data) if description or data else 0
            if shared:
                self.record_ids[cache_key] = rid
        language_id = self.intern("languages", self.languages, language or "und")
        eid = self.c.execute("INSERT INTO entries(source,variant,legacy_key,form,language,kind,category,record) VALUES (?,?,?,?,?,?,?,?)",
            (sid, variant, legacy, self.text(text), language_id, {"name": 1, "word": 2, "character": 3}[kind], self.label(category), rid)).lastrowid
        self.c.executemany("INSERT INTO readings VALUES (?,?,?)", ((eid, i, self.text(r)) for i, r in enumerate(dict.fromkeys(readings))))
        self.c.executemany("INSERT OR IGNORE INTO aliases VALUES (?,?,?,?)", ((eid, *alias) for alias in aliases))
        if linked:
            self.linked_entries[identifier] = eid
        self.counts[source] += 1
        return eid

    def add_record(self, record_key, description, data):
        self.next_record += 1
        self.c.execute("INSERT INTO record_ids VALUES (?)", (self.next_record,))
        if description:
            self.c.execute("INSERT INTO record_fts(rowid,description) VALUES (?,?)", (self.next_record, description))
        self.records.append((record_key, description, data))
        if len(self.records) == 256:
            self.flush_records()
        return self.next_record

    def flush_records(self, clear=True):
        if self.records:
            block = (self.next_record - 1) // 256
            statement = "INSERT OR REPLACE" if self.incremental else "INSERT"
            self.c.execute(f"{statement} INTO knowledge_blocks VALUES (?,?)", (block, encode(self.records)))
            if clear or len(self.records) == 256:
                self.records.clear()

    def checkpoint(self):
        self.flush_records(clear=False)
        now = datetime.now(timezone.utc).isoformat()
        self.c.executemany("""INSERT INTO imports VALUES (?,?,?)
            ON CONFLICT(source) DO UPDATE SET entries=imports.entries+excluded.entries,imported_at=excluded.imported_at""",
            ((source, count, now) for source, count in self.counts.items()))
        self.counts.clear()
        self.c.commit()

    def relation(self, left, right, relation, source):
        if left != right:
            left, right = sorted((left, right))
            self.c.execute("INSERT OR IGNORE INTO relations VALUES (?,?,?,?)",
                (left, right, self.label(relation), self.source(source)))

    def supplement(self, entry, dataset, data):
        group = (entry, self.label(dataset))
        content = {k: v for k, v in data.items() if k not in ("name_id", "name", "type")}
        self.c.execute("INSERT INTO supplements VALUES (?,?,?,?)", (*group, self.supplement_ordinals[group], encode(content)))
        self.supplement_ordinals[group] += 1

    def verba(self, root):
        source = root / "vendor" / "verba" / "source"
        if not all((source / name).is_file() for name in ("ls_schema.jsonl", "smithhall_schema.jsonl")):
            raise FileNotFoundError("Latin lexical inputs not downloaded")
        for line_number, line in enumerate((source / "ls_schema.jsonl").open(encoding="utf-8")):
            node = json.loads(line)
            gloss = clean(node.get("gloss"))[:240]
            senses = []
            if gloss:
                senses.append({"id": "lead", "glosses": [gloss]})
            else:
                def collect(nodes, path=""):
                    for i, sense in enumerate(nodes):
                        location = path + "/" + str(i)
                        if sense.get("gloss"):
                            senses.append({"id": location, "glosses": [clean(sense["gloss"])[:240]]})
                        collect(sense.get("children", []), location)
                collect(node.get("senses", []))
            data = {"senses": senses}
            for field, target in [("etym", "etymology"), ("pos", "pos"), ("morph", "grammar"), ("principal_parts", "principal_parts"), ("alt_keys", "alternative_keys"), ("xref", "cross_reference")]:
                if node.get(field):
                    data[target] = node[field]
            self.add("verba:ls:" + (node.get("id") or str(line_number)),
                node.get("display") or node.get("lemma") or node["key"], "la", "word",
                [node["key"], *node.get("alt_keys", [])], "; ".join(g for s in senses for g in s["glosses"]), data=data)
        for line_number, line in enumerate((source / "smithhall_schema.jsonl").open(encoding="utf-8")):
            node = json.loads(line)
            equivalents = []
            def collect(nodes, headings=()):
                for s in nodes:
                    path = headings + ((clean(s["heading"]),) if s.get("heading") else ())
                    if s.get("latin"):
                        equivalents.append({"text": clean(s["latin"]), "grammar": clean(s.get("gram")), "headings": path})
                    collect(s.get("children", []), path)
            collect(node.get("senses", []))
            data = {"senses": [{"glosses": [node["head"]], "latin_equivalents": equivalents}], "related_words": [{"text": e["text"], "relation": "English-Latin equivalent", "grammar": e["grammar"]} for e in equivalents]}
            self.add(f"verba:sh:{line_number}", node["head"], "la", "word",
                description=node["head"] + "; " + "; ".join(e["text"] for e in equivalents), data=data)

    def finish(self):
        self.flush_records()
        languages = ",".join(row[0] for row in self.c.execute(LEXICON_LANGUAGES_SQL))
        self.c.execute("INSERT OR REPLACE INTO meta VALUES ('lexicon_languages', ?)", (languages,))
        now = datetime.now(timezone.utc).isoformat()
        if self.incremental:
            self.c.executemany("""INSERT INTO imports VALUES (?,?,?)
                ON CONFLICT(source) DO UPDATE SET entries=imports.entries+excluded.entries,imported_at=excluded.imported_at""",
                ((source, count, now) for source, count in self.counts.items()))
            self.c.execute("INSERT INTO record_fts(record_fts) VALUES ('optimize')")
            self.c.commit()
            return
        self.c.executemany("INSERT INTO imports VALUES (?,?,?)", ((s, n, now) for s, n in self.counts.items()))
        self.c.executescript("""
        CREATE INDEX strings_key ON strings(coalesce(search_key,text));
        CREATE UNIQUE INDEX entries_identity ON entries(source,variant,legacy_key);
        CREATE INDEX entries_form ON entries(form);
        CREATE INDEX entries_record ON entries(record) WHERE record>0;
        CREATE INDEX readings_reading ON readings(reading);
        CREATE INDEX relations_right ON relations(right_id,left_id,relation,source);
        INSERT INTO record_fts(record_fts) VALUES ('optimize');
        INSERT INTO meta VALUES ('format','compact-v1');
        """)
        self.c.commit()
