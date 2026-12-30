import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import gzip

import scripture_text as s
import scripture_french_bundle as f


class FrenchTextTests(unittest.TestCase):
    def test_exact_published_edition(self):
        spec = s.load_spec(f.EDITION)
        self.assertEqual(spec["language"], "fr-FR")
        self.assertEqual(spec["translator"], "Louis Segond")
        self.assertEqual(spec["sourceDigitizationDate"], "2026-12-25")
        self.assertEqual(spec["expectedVerses"], 31170)
        self.assertEqual(spec["blankVerses"], [])
        self.assertEqual(spec["license"], "Public Domain")

    def test_preserve_exact_french_text(self):
        raw = "GEN 1:1 Au commencement, Dieu créa les cieux et la terre.\nGEN 1:2 L’Éternel\u00a0: parole…\n".encode()
        parsed = s.parse_vpl(raw,{"expectedVerses":2,"blankVerses":[]},canon=(("GEN",1),))
        self.assertEqual(parsed[("GEN",1)][1],{"verse":2,"text":"L’Éternel\u00a0: parole…"})
        with self.assertRaises(ValueError):
            s.parse_vpl(raw.replace(b"1:2",b"1:3"),{"expectedVerses":2,"blankVerses":[]},canon=(("GEN",1),))

    def test_bundle_rejects_modified_chapter_and_preserves_exact_strings(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); work=root/"work"; output=root/"bundle"
            spec=s.load_spec(f.EDITION)
            spec.pop("manifestSha256")
            for part,number in (("ot",1),("nt",40)):
                assets=work/part;assets.mkdir(parents=True)
                name=f"{f.EDITION}_{number:02}_001.json"
                payload=s.json_bytes({"verse":1,"text":"L’Éternel\u00a0: parole…"})
                record=s.put(assets,name,payload)
                url=f"https://github.com/{s.REPO}/releases/download/{s.tag(spec,part)}/"
                manifest={"edition":s.edition_metadata(spec),"part":part,
                          "chapters":[{"book":number,"chapter":1,"text":{"url":url+name,
                                     "sha256":record["sha256"],"bytes":record["bytes"]}}]}
                s.put(assets,"chapters.json",s.json_bytes(manifest))
            with patch.object(f,"load_spec",return_value=spec),patch.object(f,"COUNTS",{"ot":1,"nt":1}):
                f.bundle(work,output)
                data=json.loads(gzip.decompress((output/f"{f.EDITION}-ot.json.gz").read_bytes()))
                self.assertEqual(data[f"{f.EDITION}_01_001.json"].encode(),payload)
                (work/"ot"/f"{f.EDITION}_01_001.json").write_bytes(b"modified")
                with self.assertRaisesRegex(ValueError,"chapter changed"):
                    f.bundle(work,output)


if __name__=="__main__":unittest.main()
