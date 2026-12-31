import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import scripture_text as s
import scripture_offline_bundle as f

EDITION = "vie-cadman1923-1925-20251212"


class VietnameseTextTests(unittest.TestCase):
    def test_exact_published_edition(self):
        spec = s.load_spec(EDITION)
        self.assertEqual(spec["language"], "vi-VN")
        self.assertEqual(spec["name"], "Kinh Thánh (1923/1925)")
        self.assertEqual(spec["license"], "Public Domain")
        self.assertEqual(spec["expectedVerses"], 31102)
        self.assertEqual(spec["blankVerses"], [])
        self.assertNotIn("missingVerseIds", spec)
        self.assertEqual(spec["sourcePublished"], "1923 NT; 1925 OT")
        self.assertEqual(spec["sourceFileDate"], "2025-12-12")
        self.assertEqual(spec["translator"], "William Cadman (1883–1948)")
        self.assertEqual(spec["contributor"], "Christian and Missionary Alliance")
        self.assertEqual(spec["sourceArchiveSha256"], "205608d08b2519c2351418e6a28d76291c32f8a32dfdaa1a933f6f5bc5d935f4")
        self.assertEqual(spec["sourceSha256"], "f8433c875bb670628a1f0b9cc548237f033c9320170731f3be1b38482e45705f")
        self.assertEqual(spec["sourceRowSha256"], "9c54a281d7c00f1c91fc5be6da01069b00c9f9813615fac6fa3514a329224929")
        self.assertEqual(spec["manifestSha256"], {
            "ot": "357e2ddd85ba0e9ada69ab9ae3755977c2f5c7288295bcffde9de3075498be0b",
            "nt": "3f20de09b0a423dfe1463c3678c13c9427ddee6f0e37d03231f92a8836193218",
        })

    def test_exact_vietnamese_and_strict_consecutive_numbering(self):
        first = "Tôi học tiếng Việt."
        second = "Dấu: chữ Việt–Nam, a\u0301\u00a0!"
        raw = f"GEN 1:1 {first}\nGEN 1:2 {second}\n".encode()
        spec = {"expectedVerses": 2, "blankVerses": []}
        canon = (("GEN", 1),)
        parsed = s.parse_vpl(raw, spec, canon=canon)
        self.assertEqual(parsed[("GEN", 1)], [
            {"verse": 1, "text": first},
            {"verse": 2, "text": second},
        ])
        for malformed in (raw.replace(b"1:2", b"1:3"),
                          raw.replace(b"1:2", b"1:1"),
                          raw.replace(b"1:2", b"2:1"),
                          raw.splitlines()[0] + b"\nGEN 1:2 \n",
                          raw.splitlines()[0] + b"\n",
                          raw + b"GEN 1:3 extra\n"):
            with self.subTest(malformed=malformed[:20]), self.assertRaises(ValueError):
                s.parse_vpl(malformed, spec, canon=canon)
        with self.assertRaisesRegex(ValueError, "unreviewed omitted verse"):
            s.parse_vpl(raw, {**spec, "id": EDITION, "missingVerseIds": ["GEN 1:2"]}, canon=canon)

    def test_source_pins_fail_closed(self):
        raw = "GEN 1:1 Tôi học tiếng Việt.\n".encode()
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d)/"source.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("source.txt", raw)
                z.writestr("notice.htm", "Original source notice")
            spec = {**s.load_spec(EDITION), "sourceMember": "source.txt",
                    "sourceBytes": len(raw), "sourceSha256": s.sha(raw),
                    "sourceArchiveSha256": s.sha(archive.read_bytes())}
            self.assertEqual(s.read_pinned_source(archive, spec), raw)
            with self.assertRaisesRegex(ValueError, "source content changed"):
                s.read_pinned_source(archive, {**spec, "sourceSha256": "0"*64})
            with self.assertRaisesRegex(ValueError, "source ZIP changed"):
                s.read_pinned_source(archive, {**spec, "sourceArchiveSha256": "0"*64})
            with self.assertRaisesRegex(ValueError, "source member size changed"):
                s.read_pinned_source(archive, {**spec, "sourceBytes": len(raw)+1})

    def test_exact_bundle_and_no_unreviewed_manifest_or_chapter(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); work = root/"work"; output = root/"bundle"
            spec = s.load_spec(EDITION)
            spec.pop("manifestSha256")
            for part,number in (("ot",1),("nt",40)):
                assets = work/part; assets.mkdir(parents=True)
                name = f"{EDITION}_{number:02}_001.json"
                payload = s.json_bytes({"verse": 1, "text": "Dấu: chữ Việt–Nam, a\u0301\u00a0!"})
                record = s.put(assets, name, payload)
                url = f"https://github.com/{s.REPO}/releases/download/{s.tag(spec,part)}/"
                manifest={"edition":s.edition_metadata(spec),"part":part,
                          "chapters":[{"book":number,"chapter":1,"text":{"url":url+name,
                                     "sha256":record["sha256"],"bytes":record["bytes"]},
                                     "audio":None,"timing":None}]}
                s.put(assets,"chapters.json",s.json_bytes(manifest))
            with patch.object(f,"load_spec",return_value=spec),patch.object(f,"COUNTS",{"ot":1,"nt":1}):
                f.bundle(EDITION,work,output)
                data=json.loads(gzip.decompress((output/f"{EDITION}-ot.json.gz").read_bytes()))
                self.assertEqual(data[f"{EDITION}_01_001.json"].encode(),payload)
                (work/"ot"/f"{EDITION}_01_001.json").write_bytes(b"modified")
                with self.assertRaisesRegex(ValueError,"chapter changed"):
                    f.bundle(EDITION,work,output)
            with patch.object(f,"COUNTS",{"ot":1,"nt":1}):
                with self.assertRaisesRegex(ValueError,"unreviewed manifest"):
                    f.bundle(EDITION,work,output)


if __name__ == "__main__":
    unittest.main()
