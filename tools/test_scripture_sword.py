import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

import scripture_sword as s
import scripture_text as shared


class SwordTextTests(unittest.TestCase):
    def fixture(self):
        rendered=[]
        raw=[("$$$[ Module Heading ]",""),("$$$[ Testament 1 Heading ]","")]
        canonical=[]
        source_rows=[]
        for i,(name,book,count) in enumerate(zip(s.NAMES,s.SOURCE_IDS,s.CHAPTER_COUNTS)):
            if name=="Matthew":raw.append(("$$$[ Testament 2 Heading ]",""))
            raw.append(("$$$"+name+" 0:0",""))
            for chapter in range(1,count+1):
                text=f"Synthetic tésṭ fixture {i}-{chapter}."
                raw.extend([("$$$"+f"{name} {chapter}:0",""),("$$$"+f"{name} {chapter}:1",text)])
                rendered.append(f"{name} {chapter}:1 {text}")
                canonical.append(f"{book} {chapter}:1 {text}")
                source_rows.append([book,chapter,1,text])
        imp=("\n".join(x for row in raw for x in row)+"\n\n").encode()
        vpl=("\n".join(rendered)+"\n").encode()
        expected=("\n".join(canonical)+"\n").encode()
        spec={"sourceHeadingCount":1258,"sourceBytes":len(expected),"sourceSha256":s.sha(expected),
              "sourceRowSha256":s.sha(json.dumps(source_rows,ensure_ascii=False,separators=(",",":")).encode()),
              "expectedVerses":1189,"blankVerses":[]}
        return imp,vpl,expected,spec

    def test_exact_published_module_pins(self):
        spec=s.load_spec()
        self.assertEqual(spec["sourceModule"],"TagAngBiblia")
        self.assertEqual(spec["sourceModuleVersion"],"1.2")
        self.assertEqual(spec["language"],"tl-PH")
        self.assertEqual(spec["sourceHeadingCount"],1258)
        self.assertEqual(spec["expectedVerses"],31102)
        self.assertEqual(len(spec["sourceMembers"]),7)

    def test_raw_rendered_match_and_exact_source_conversion(self):
        imp,vpl,expected,spec=self.fixture()
        self.assertEqual(s.canonicalize(imp,vpl,spec),expected)

    def test_reject_headings_markup_or_lost_and_changed_rows(self):
        imp,vpl,_,spec=self.fixture()
        for bad in (imp.replace(b"Heading ]\n\n",b"Heading ]\nUnreviewed title\n",1),
                    imp.replace(b"Synthetic",b"Different",1),
                    imp.replace(b"fixture",b"fixture\nline",1),
                    imp[:-1]):
            with self.assertRaises((ValueError,UnicodeDecodeError)):
                s.canonicalize(bad,vpl,spec)
        for bad in (vpl.replace(b"fixture",b"<i>fixture</i>",1),
                    vpl.replace(b"Genesis 1:1",b"Genesis 1:2",1),
                    vpl.replace(b"fixture",b"changed",1),
                    vpl[:vpl.find(b"Genesis 2:1")]+vpl[vpl.find(b"Genesis 3:1"):]):
            with self.assertRaises(ValueError):
                s.canonicalize(imp,bad,spec)

    def test_source_archive_pin_and_raw_tool_output_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source.zip";source.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                s.unpack(source,s.load_spec(),root/"module")
            record={"bytes":3,"sha256":s.sha(b"abc")}
            for stdout,stderr in ((b"abd",b""),(b"abc",b"unexpected")):
                with patch.object(s.subprocess,"run",return_value=subprocess.CompletedProcess([],0,stdout,stderr)):
                    with self.assertRaises(ValueError):s.tool_export(["mod2imp"],root,record)

    def test_generated_dictionaries_preserve_strings_and_reject_modified_assets(self):
        spec=s.load_spec();spec.pop("manifestSha256")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);work=root/"work";output=root/"bundles"
            for part,number in (("ot",1),("nt",40)):
                assets=work/part;assets.mkdir(parents=True)
                name=f"{s.EDITION}_{number:02}_001.json"
                payload=s.json_bytes({"verse":1,"text":"Synthetic tésṭ fixture."})
                record=s.put(assets,name,payload)
                url=f"https://github.com/{s.REPO}/releases/download/{s.tag(spec,part)}/"
                manifest={"edition":shared.edition_metadata(spec),"part":part,
                          "chapters":[{"book":number,"chapter":1,"text":{"url":url+name,
                                     "sha256":record["sha256"],"bytes":record["bytes"]}}]}
                s.put(assets,"chapters.json",s.json_bytes(manifest))
            with patch.object(s,"load_spec",return_value=spec),patch.object(s,"COUNTS",{"ot":1,"nt":1}):
                s.bundle(s.EDITION,work,output)
                data=json.loads(s.gzip.decompress((output/f"{s.EDITION}-ot.json.gz").read_bytes()))
                self.assertEqual(data[f"{s.EDITION}_01_001.json"].encode(),payload)
                (work/"ot"/f"{s.EDITION}_01_001.json").write_bytes(b"modified")
                with self.assertRaisesRegex(ValueError,"chapter changed"):
                    s.bundle(s.EDITION,work,output)


if __name__=="__main__":unittest.main()
