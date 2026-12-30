import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import scripture_text as s


class TextTests(unittest.TestCase):
    def setUp(self):
        self.spec = {"sourceMember": "test_vpl.txt",
                     "expectedVerses": 3, "blankVerses": ["GEN 2:1"]}
        self.canon = (("GEN", 2),)
        self.data = "GEN 1:1 En el principio.\nGEN 1:2 Y Dios habló.\nGEN 2:1 \n".encode()

    def parse(self, data=None):
        return s.parse_vpl(self.data if data is None else data, self.spec, self.canon)

    def test_exact_unicode_and_source_blank(self):
        chapters = self.parse()
        self.assertEqual(chapters["GEN", 1][1], {"verse": 2, "text": "Y Dios habló."})
        self.assertEqual(chapters["GEN", 2], [{"verse": 1, "text": ""}])

    def test_reject_gaps_reordering_duplicates_and_truncation(self):
        for changed in (
            self.data.replace(b"1:2", b"1:3"),
            self.data.replace(b"1:2", b"1:1"),
            self.data.replace(b"2:1", b"1:3"),
            self.data.splitlines()[0],
            self.data.replace(b"GEN", b"EXO"),
            self.data.replace(b"2:1 ", b"2:1 Unexpected"),
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.parse(changed)

    def test_pinned_zip_member_and_changed_content(self):
        self.spec.update(sourceSha256=hashlib.sha256(self.data).hexdigest(),
                         sourceBytes=len(self.data))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "source.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(self.spec["sourceMember"], self.data)
                archive.writestr("../never_extract", b"unsafe path ignored")
            self.assertEqual(s.read_pinned_source(path, self.spec), self.data)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(self.spec["sourceMember"], b"x" + self.data[1:])
            with self.assertRaisesRegex(ValueError, "source content changed"):
                s.read_pinned_source(path, self.spec)

    def test_bsb_tsv_preserves_punctuation_and_blank_verses(self):
        spec = {"expectedVerses": 3, "blankVerses": ["GEN 2:1"]}
        fixture = ("\ufeffThe Holy Bible, Berean Standard Bible, BSB test\t\r\n"
                   "This text of God's Word has been dedicated to the public domain.\t\r\n"
                   "Verse\tBerean Standard Bible\r\n"
                   "Genesis 1:1\tAnd God said, “Let there be light.”\r\n"
                   "Genesis 1:2\tA source—dash.\r\n"
                   "Genesis 2:1\t\r\n").encode("utf-8")
        chapters = s.parse_bsb(fixture, spec, self.canon)
        self.assertEqual(chapters["GEN", 1][0]["text"], "And God said, “Let there be light.”")
        self.assertEqual(chapters["GEN", 1][1]["text"], "A source—dash.")
        self.assertEqual(chapters["GEN", 2], [{"verse": 1, "text": ""}])
        for bad in (fixture.replace(b"Berean Standard Bible\r", b"Another Bible\r"),
                    fixture.replace(b"Genesis 1:1", b"Unknown 1:1"),
                    fixture.replace(b"1:2", b"1:1"),
                    fixture.replace(b"Genesis 2:1\t", b"Genesis 2:1\tInvented"),
                    fixture.replace(b"source", b"source\t"),
                    fixture.rsplit(b"Genesis", 1)[0]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.parse_bsb(bad, spec, self.canon)

    def test_bsb_pinned_raw_member(self):
        spec = s.load_spec("eng-bsb")
        self.assertEqual(spec["sourceFormat"], "bsb-tsv")
        self.assertEqual(spec["expectedVerses"], 31102)
        self.assertEqual(len(spec["blankVerses"]), 16)
        self.assertEqual(len(s.BSB_IDS), 66)
        sample = b"example-source-bytes"
        spec.update(sourceBytes=len(sample), sourceSha256=hashlib.sha256(sample).hexdigest())
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "bsb.txt"
            path.write_bytes(sample)
            self.assertEqual(s.read_pinned_source(path, spec), sample)
            path.write_bytes(b"X" + sample[1:])
            with self.assertRaisesRegex(ValueError, "source content changed"):
                s.read_pinned_source(path, spec)

    def test_bpm_core_scope_and_exact_placeholders(self):
        # A noncanonical book's verse-number gap is not relabelled; it is excluded.
        core = [f"{book} {chapter}:1 text" for book, last in zip(s.SOURCE_IDS, s.CHAPTER_COUNTS)
                for chapter in range(1, last + 1)]
        core[0] = "GEN 1:1 "
        extra = ["TOB 1:1 text", "TOB 1:3 text"]
        sample = ("\n".join(core[:929] + extra + core[929:]) + "\n").encode()
        spec = {"expectedVerses": 1189, "blankVerses": ["GEN 1:1"],
                "sourceBlankVerses": ["GEN 1:1"], "canon": {
                    "includedBooks": 66, "sourceBookCount": 67, "sourceChapterCount": 1190,
                    "sourceVerseCount": 1191,
                    "excludedBooks": [{"id": "TOB", "chapters": 1, "verses": 2}]}}
        chapters = s.parse_bpm_core(sample, spec)
        self.assertEqual(len(chapters), 1189)
        self.assertEqual(chapters["GEN", 1], [{"verse": 1, "text": ""}])
        self.assertNotIn(("TOB", 1), chapters)
        for bad in (sample.replace(b"TOB 1:3 text\n", b""),
                    sample.replace(b"TOB 1:3", b"TOB 2:3"),
                    sample.replace(b"GEN 1:1 ", b"GEN 1:2 "),
                    sample.replace(b"GEN 1:1 ", b"GEN 1:1 fabricated"),
                    sample.replace(b"TOB 1:3 text", b"JDT 1:3 text")):
            with self.subTest(bad=bad[:100]), self.assertRaises(ValueError):
                s.parse_bpm_core(bad, spec)

    def test_bpm_recovered_manifest_pins(self):
        spec = s.load_spec("por-bpm-20261008")
        self.assertEqual(spec["canon"]["sourceBookCount"], 81)
        self.assertEqual(spec["expectedVerses"], 31103)
        self.assertEqual(sum(b["verses"] for b in spec["canon"]["excludedBooks"]), 6955)
        self.assertEqual(s.edition_metadata(spec)["canon"], spec["canon"])
        self.assertEqual(s.tag(spec, "ot"), "scripture-por-bpm-20261008-text-ot-v1")
        self.assertEqual(len(spec["blankVerses"]), 5)

    def test_deterministic_canonical_id_scheme(self):
        spec = s.load_spec("spa-rv1909")
        self.assertEqual(s.tag(spec, "ot"), "scripture-spa-rv1909-text-ot-v1")
        self.assertEqual(s.USFM_IDS["JOH"], "JHN")
        self.assertEqual(sum(s.CHAPTER_COUNTS[:39]), 929)
        self.assertEqual(sum(s.CHAPTER_COUNTS[39:]), 260)
        self.assertEqual(len(set(s.USFM_IDS.values())), 66)
        self.assertEqual(json.loads(s.json_bytes({"text": "habló"})), {"text": "habló"})

    def test_draft_refuses_unrelated_release(self):
        spec = s.load_spec("spa-rv1909")
        existing = {"tag_name": s.tag(spec, "ot"), "body": "Unrelated"}
        with self.assertRaisesRegex(ValueError, "unrelated"):
            s.draft(spec, "ot", None, lambda _: [existing], "https://api.github.com")

    def test_draft_accepts_only_same_managed_release(self):
        spec = s.load_spec("spa-rv1909")
        existing = {"tag_name": s.tag(spec, "ot"), "body":
                    "Managed by tools/scripture_text.py; edition spa-rv1909; schema 1."}
        self.assertEqual(s.draft(spec, "ot", None, lambda _: [existing], "https://api.github.com"),
                         existing)


if __name__ == "__main__":
    unittest.main()
