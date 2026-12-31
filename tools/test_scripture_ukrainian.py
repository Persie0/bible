import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import gzip

import scripture_text as s
import scripture_offline_bundle as f

EDITION = "ukr-kulish1905-20250131"


class UkrainianTextTests(unittest.TestCase):
    def test_exact_published_edition(self):
        spec = s.load_spec(EDITION)
        self.assertEqual(spec["language"], "uk-UA")
        self.assertEqual(spec["sourcePublished"], "1905")
        self.assertEqual(spec["sourceDigitizationDate"], "2025-01-31")
        self.assertEqual(spec["expectedVerses"], 31082)
        self.assertEqual(spec["blankVerses"], [])
        self.assertEqual(spec["license"], "Public Domain")

    def test_preserve_exact_ukrainian_text(self):
        raw = "GEN 1:1 У початку сотворив Бог небо та землю.\nGEN 1:2 Українська\u00a0: сьвіт…\n".encode()
        parsed = s.parse_vpl(raw,{"expectedVerses":2,"blankVerses":[]},canon=(("GEN",1),))
        self.assertEqual(parsed[("GEN",1)][1],{"verse":2,"text":"Українська\u00a0: сьвіт…"})
        with self.assertRaises(ValueError):
            s.parse_vpl(raw.replace(b"1:2",b"1:3"),{"expectedVerses":2,"blankVerses":[]},canon=(("GEN",1),))

    def test_bundle_rejects_modified_chapter_and_preserves_exact_strings(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); work=root/"work"; output=root/"bundle"
            spec=s.load_spec(EDITION)
            spec.pop("manifestSha256")
            for part,number in (("ot",1),("nt",40)):
                assets=work/part;assets.mkdir(parents=True)
                name=f"{EDITION}_{number:02}_001.json"
                payload=s.json_bytes({"verse":1,"text":"Українська\u00a0: сьвіт…"})
                record=s.put(assets,name,payload)
                url=f"https://github.com/{s.REPO}/releases/download/{s.tag(spec,part)}/"
                manifest={"edition":s.edition_metadata(spec),"part":part,
                          "chapters":[{"book":number,"chapter":1,"text":{"url":url+name,
                                     "sha256":record["sha256"],"bytes":record["bytes"]}}]}
                s.put(assets,"chapters.json",s.json_bytes(manifest))
            with patch.object(f,"load_spec",return_value=spec),patch.object(f,"COUNTS",{"ot":1,"nt":1}):
                f.bundle(EDITION,work,output)
                data=json.loads(gzip.decompress((output/f"{EDITION}-ot.json.gz").read_bytes()))
                self.assertEqual(data[f"{EDITION}_01_001.json"].encode(),payload)
                (work/"ot"/f"{EDITION}_01_001.json").write_bytes(b"modified")
                with self.assertRaisesRegex(ValueError,"chapter changed"):
                    f.bundle(EDITION,work,output)


if __name__=="__main__":unittest.main()
