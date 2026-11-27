"""Focused smoke coverage for key normalization, ranking and Kaikki append."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from stephanus.compact import Builder, decode
from stephanus.database import key, search
from stephanus.importers import append_kaikki
from stephanus.paths import DATABASE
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
