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
