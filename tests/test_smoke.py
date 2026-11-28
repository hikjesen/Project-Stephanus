"""Focused smoke coverage for key normalization, ranking and Kaikki append."""
import asyncio
from contextlib import closing
import gzip
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stephanus.compact import Builder, decode
from stephanus.database import key, search
from stephanus.importers import append_kaikki
from stephanus.paths import DATABASE, VENDOR
from stephanus.service import Service


class SmokeTests(unittest.TestCase):
    def test_key_folding(self):
        self.assertEqual(key("Ā"), "a")
        self.assertEqual(key("ガ"), key("が"))
        self.assertEqual(key("φῶς"), "φωσ")
        self.assertEqual(key("Esperantĉ"), "esperantc")
        self.assertEqual(key("øþðł"), "othdl")

    @unittest.skipUnless(DATABASE.is_file(), "local compact database is unavailable")
    def test_meaning_ranking(self):
        japanese = search("light", ["word", "character"], language="ja", mode="meaning", amount=5)
        kanji = search("light", ["word", "character"], source="kanjidic2", mode="meaning", amount=5)
        moon = search("moon", ["word", "character"], language="ja", mode="meaning", amount=5)
        latin = search("light", ["word"], source="verba", mode="meaning", amount=20)
        self.assertIn("光", [item["text"] for item in japanese])
        self.assertIn("光", [item["text"] for item in kanji])
        self.assertIn("月", [item["text"] for item in moon])
        self.assertIn("lux", [item["text"].lower() for item in latin])
        # Verify Wiktionary parenthetical glosses rank cleanly when Stage 2 languages are installed
        german = search("light", ["word"], language="de", mode="meaning", amount=5)
        if german:
            self.assertIn("Licht", [item["text"] for item in german[:3]])
        esperanto = search("light", ["word"], language="eo", mode="meaning", amount=5)
        if esperanto:
            self.assertIn("lumo", [item["text"] for item in esperanto[:3]])

    @unittest.skipUnless(DATABASE.is_file(), "local compact database is unavailable")
    def test_moon_gloss_ranking(self):
        for language, word in (("fr", "lune"), ("it", "luna"), ("el", "φεγγάρι")):
            with self.subTest(language=language):
                hits = search("moon", ["word"], language=language, mode="meaning", amount=3)
                self.assertIn(word, [hit["text"] for hit in hits])

    @unittest.skipUnless(DATABASE.is_file(), "local compact database is unavailable")
    def test_lexicon_languages(self):
        sources = Service().list_sources()
        languages = sources["lexicon_languages"]
        self.assertEqual(languages, sorted(set(languages)))
        self.assertTrue(set("la fr it es pt en grc el de non sv is ga cy gd eo ja".split()) <= set(languages))
        self.assertIn("af", sources["indexed_languages"])
        self.assertNotIn("af", languages)

    @unittest.skipUnless(DATABASE.is_file(), "local compact database is unavailable")
    def test_related_and_entry(self):
        service = Service()
        related = service.find_related_names("onomaverse:john-fn", limit=1)["items"]
        self.assertTrue(related[0]["extra"]["relation"])
        entry = service.get_entry("kanjidic2:月")
        senses = entry["extra"]["knowledge"]["senses"]
        self.assertIn("moon", [g for sense in senses for g in sense["glosses"]])

    @unittest.skipUnless((VENDOR / "verba/verba.py").is_file(), "local verba is unavailable")
    def test_analyze_latin(self):
        analyses = Service().analyze_latin("amavit")["extra"]["analyses"]
        self.assertTrue(any(a["head"] and a["morphs"] for a in analyses))

    def test_mcp_tools(self):
        from stephanus.server import mcp
        names = [tool.name for tool in asyncio.run(mcp.list_tools())]
        self.assertCountEqual(names, ["stephanus_" + name for name in (
            "list_sources", "search_names", "lookup_words", "find_related_names", "get_entry",
            "transliterate_name", "analyze_latin")])

    def test_custom_kaikki_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tiny.sqlite"
            with closing(sqlite3.connect(path)) as c:
                builder = Builder(c, [])
                builder.add("onomaverse:test", "Test", "af", "name")
                builder.finish()
                self.assertEqual(c.execute("SELECT value FROM meta WHERE key='lexicon_languages'").fetchone(), ("",))
            row = {"lang_code": "yi", "word": "לבנה", "pos": "noun", "senses": [{"glosses": ["moon"]}]}
            stream = io.BytesIO(gzip.compress((json.dumps(row) + "\n").encode()))
            with patch("stephanus.importers.urlopen", return_value=stream) as download:
                result = append_kaikki("yi:Yiddish", database=path)
            self.assertEqual(download.call_args.args[0].full_url,
                             "https://kaikki.org/dictionary/Yiddish/kaikki.org-dictionary-Yiddish.jsonl.gz")
            self.assertEqual(result["imports"], [{"language": "yi", "status": "imported", "entries": 1}])
            with closing(sqlite3.connect(path)) as c:
                self.assertEqual(c.execute("SELECT value FROM meta WHERE key='lexicon_languages'").fetchone(), ("yi",))

    def test_japanese_reading_prefers_real_names(self):
        result = Service().search_names("ありさ", language="ja", mode="reading", limit=10)
        self.assertTrue(result["items"])
        self.assertTrue(any(item["source"] == "japanese-personal-name-dataset" for item in result["items"]))
        self.assertTrue(all(any("\u3040" <= ch <= "\u9fff" for ch in item["text"])
                            for item in result["items"][:3]))

    def test_incremental_kaikki_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "stephanus.sqlite"
            source_path = Path(tmp) / "tiny.jsonl"
            c = sqlite3.connect(db_path)
            builder = Builder(c, [])
            builder.add("kaikki:7", "ancien", "fr", "word", description="old", extra={
                "pos": "noun", "senses": [{"glosses": ["old"]}]})
            builder.add("fixture:1", "þing", "und", "word", description="meeting", extra={})
            builder.finish()
            c.execute("UPDATE strings SET search_key='outdated' WHERE text='þing'")
            c.commit()
            c.close()

            rows = [
                {"lang_code": "fr", "word": "parlées", "pos": "verb", "senses": [{"form_of": [{"word": "parler"}]}]},
                {"lang_code": "fr", "word": "NomPropre", "pos": "proper-noun", "senses": [{"form_of": [{"word": "Nom"}], "glosses": ["a person"]}]},
                {"lang_code": "fr", "word": "bonjour", "pos": "noun", "senses": [{"glosses": ["hello"]}]},
                {"lang_code": "grc", "word": "φῶς", "pos": "noun", "forms": [{"form": "phos", "tags": ["romanization"]}], "senses": [{"glosses": ["light"]}]},
                {"lang_code": "grc", "word": "Ἀλέξανδρος", "pos": "name", "forms": [{"form": "alexandros", "tags": ["romanization"]}], "senses": [{"glosses": ["defender"]}]},
            ]
            source_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
            result = append_kaikki("fr,grc", input=source_path, force=True, database=db_path)
            self.assertEqual([r["entries"] for r in result["imports"]], [2, 2])

            c = sqlite3.connect(db_path)
            from stephanus.database import register_blocks
            register_blocks(c)
            entries = c.execute("SELECT s.name,e.legacy_key,t.text FROM entries e JOIN sources s ON s.id=e.source JOIN strings t ON t.id=e.form WHERE s.name='kaikki' ORDER BY cast(e.legacy_key AS INTEGER)").fetchall()
            texts = [row[2] for row in entries]
            self.assertEqual(len({row[1] for row in entries}), len(entries))
            self.assertIn("NomPropre", texts)
            self.assertNotIn("parlées", texts)
            self.assertIn("bonjour", texts)
            self.assertEqual(c.execute("SELECT search_key FROM strings WHERE text='þing'").fetchone()[0], "thing")
            greek = c.execute("SELECT e.id FROM entries e JOIN sources s ON s.id=e.source JOIN strings t ON t.id=e.form WHERE s.name='kaikki' AND t.text='φῶς'").fetchone()[0]
            readings = [row[0] for row in c.execute("SELECT t.text FROM readings r JOIN strings t ON t.id=r.reading WHERE r.entry=?", (greek,))]
            self.assertIn("phos", readings)
            greek_name = c.execute("SELECT e.id FROM entries e JOIN sources s ON s.id=e.source JOIN strings t ON t.id=e.form WHERE s.name='kaikki' AND t.text='Ἀλέξανδρος'").fetchone()[0]
            readings = [row[0] for row in c.execute("SELECT t.text FROM readings r JOIN strings t ON t.id=r.reading WHERE r.entry=?", (greek_name,))]
            self.assertIn("alexandros", readings)
            max_record = c.execute("SELECT max(id) FROM record_ids").fetchone()[0]
            block = decode(c.execute("SELECT data FROM knowledge_blocks WHERE id=0").fetchone()[0])
            self.assertEqual(len(block), max_record)
            descs = [row[0] for row in c.execute("SELECT description FROM records ORDER BY id")]
            self.assertEqual(descs, ["old", "meeting", "hello", "light", "defender"])
            c.close()
            skipped = append_kaikki("fr,grc", input=source_path, database=db_path)
            self.assertEqual([r["status"] for r in skipped["imports"]], ["skipped", "skipped"])


if __name__ == "__main__":
    unittest.main()
