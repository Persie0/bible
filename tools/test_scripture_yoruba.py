"""Preserve only publisher-attested omitted verse numbers and distinct source notes."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

import scripture_text as s
import scripture_offline_bundle as f

EDITION = "yor-oycb2017-20250625"
# Independent expected inventory from the reviewed TXT, XML and USFX.
GAPS = {
    ("MAT",17):(27,[21]),("MAT",18):(35,[11]),("MAT",23):(39,[14]),
    ("MRK",7):(37,[16]),("MRK",9):(50,[44,46]),("MRK",11):(33,[26]),("MRK",15):(47,[28]),
    ("LUK",17):(37,[36]),("LUK",23):(56,[17]),("JHN",5):(47,[4]),
    ("ACT",8):(40,[37]),("ACT",15):(41,[34]),("ACT",24):(27,[7]),("ACT",28):(31,[29]),
    ("ROM",16):(27,[24]),
}
OMITTED = [f"{b} {c}:{v}" for (b,c),(_,gaps) in GAPS.items() for v in gaps]


def synthetic_corpus():
    rows=[]
    for b,n in zip(s.SOURCE_IDS,s.CHAPTER_COUNTS):
        for c in range(1,n+1):
            end,gaps=GAPS.get((s.USFM_IDS[b],c),(1,[]))
            for v in range(1,end+1):
                if v not in gaps:rows.append(f"{b} {c}:{v} Yorùbá a\u0301 [ọ̀rọ̀] {v}")
    return rows,{"id":EDITION,"expectedVerses":len(rows),"blankVerses":[],"missingVerseIds":OMITTED}


def synthetic_notes(chapters):
    root=ET.Element("usfx")
    book=None
    before=None
    records=[]
    for (b,c),verses in chapters.items():
        book_id=s.USFM_IDS[b]
        if b!=before:
            book=ET.SubElement(root,"book",id=book_id)
            before=b
        for row in verses:
            v=row["verse"]
            ET.SubElement(book,"v",id=str(v),bcv=f"{book_id}.{c}.{v}")
            if (book_id,c) in GAPS and v+1 in GAPS[book_id,c][1]:
                note=ET.SubElement(book,"f",caller="+")
                ET.SubElement(note,"fr").text=f"{c}:{v}"
                ET.SubElement(note,"ft").text="\nÀlàyé ojúlówó.\n"
                ET.SubElement(note,"fv").text=str(v+1)
                ET.SubElement(note,"fqa").text="\nỌ̀rọ̀ àkọsílẹ̀.\n"
                records.append([book_id,c,v,v+1,"".join(note.itertext())])
    raw=ET.tostring(root,encoding="utf-8")
    sha=s.sha(json.dumps(records,ensure_ascii=False,separators=(",",":")).encode())
    return root,raw,records,sha


class YorubaTextTests(unittest.TestCase):
    def test_exact_publisher_edition_and_licenses(self):
        spec=s.load_spec(EDITION)
        self.assertEqual(spec["language"],"yo-NG")
        self.assertEqual(spec["sourcePublished"],"2017")
        self.assertEqual(spec["sourceNoticeDate"],"2025-06-25")
        self.assertEqual(spec["expectedVerses"],31087)
        self.assertEqual(spec["blankVerses"],[])
        self.assertEqual(spec["missingVerseIds"],OMITTED)
        self.assertEqual(spec["sourceNotesCount"],16)
        self.assertEqual(spec["sourceNotesSha256"],"209cd010480be8f4cc00b3a8588cfa37055519c0e32d3aa671cbced85bdf2e0f")
        self.assertEqual(spec["license"],"CC-BY-SA-4.0")
        self.assertIn("Copyright © 2009, 2017",s.edition_metadata(spec)["copyright"])
        for k in (*s.SHAREALIKE_METADATA,"name","language","license","sourceUrl","licenseUrl",
                  "sourceSha256","sourceArchiveSha256","sourceXmlSha256","sourceNoticeSha256",
                  "sourceNotesUrl","sourceNotesArchiveSha256","sourceNotesMemberSha256",
                  "sourceNotesSha256","sourceNotesCount","missingVerseIds"):
            with self.subTest(key=k),self.assertRaises(ValueError):
                s.sharealike_metadata({**spec,k:"unreviewed"})
        with self.assertRaises(ValueError):
            s.sharealike_metadata({**spec,"id":"another-edition"})

    def test_exact_omission_sequences_only(self):
        rows,spec=synthetic_corpus()
        raw=("\n".join(rows)+"\n").encode()
        parsed=s.parse_vpl(raw,spec)
        self.assertEqual(len(parsed),1189)
        for (b,c),(end,gaps) in GAPS.items():
            src=next(k for k,v in s.USFM_IDS.items() if v==b)
            self.assertEqual([r["verse"] for r in parsed[src,c]],
                             [v for v in range(1,end+1) if v not in gaps])
        self.assertEqual(parsed["GEN",1][0]["text"],"Yorùbá a\u0301 [ọ̀rọ̀] 1")
        for changed in (
            raw.replace(b"MAT 17:22 ",b"MAT 17:21 ",1), # fill absent ID in place of another
            raw.replace(b"MAT 17:27 ",b"MAT 17:28 ",1), # invalid terminal
            raw.replace(b"MAR 9:45 ",b"MAR 9:44 ",1),
            raw.replace(b"GEN 1:1 ",b"GEN 1:2 ",1),
        ):
            with self.assertRaises(ValueError):s.parse_vpl(changed,spec)
        for changed in (
            {**spec,"missingVerseIds":OMITTED[:-1]}, {**spec,"missingVerseIds":OMITTED+["GEN 1:2"]},
            {**spec,"missingVerseIds":list(reversed(OMITTED))}, {**spec,"id":"unreviewed"},
        ):
            with self.assertRaises(ValueError):s.parse_vpl(raw,changed)

    def test_source_notes_exact_marker_refs_content_and_inventory(self):
        rows,spec=synthetic_corpus();chapters=s.parse_vpl(("\n".join(rows)+"\n").encode(),spec)
        root,raw,records,digest=synthetic_notes(chapters)
        notes=s.extract_yoruba_notes(raw,chapters,digest)
        actual=[[b,c,n["afterVerse"],n["omittedVerse"],n["text"]]
                for (b,c),items in notes.items() for n in items]
        self.assertEqual(actual,records)
        self.assertEqual(len(notes),15)
        self.assertEqual(len(actual),16)
        self.assertTrue(actual[0][-1].endswith("\n"))
        for mutated in (raw.replace(b'bcv="MAT.17.20"',b'bcv="MAT.17.21"',1),
                        raw.replace(b"<fv>21</fv>",b"<fv>22</fv>",1),
                        raw.replace(b"<fr>17:20</fr>",b"<fr>17:19</fr>",1),
                        raw.replace(b"<fv>21</fv>",b"<fv>21</fv><ft>Changed</ft>",1)):
            with self.assertRaises(ValueError):s.extract_yoruba_notes(mutated,chapters,digest)
        root2=ET.fromstring(raw);fnode=next(root2.iter("f"))
        for b in root2.findall("book"):
            if fnode in list(b):
                b.remove(fnode)
                break
        with self.assertRaises(ValueError):
            s.extract_yoruba_notes(ET.tostring(root2,encoding="utf-8"),chapters,digest)
        root3=ET.fromstring(raw);fnode=next(root3.iter("f"))
        for b in root3.findall("book"):
            if fnode in list(b):
                b.insert(list(b).index(fnode)+1,ET.fromstring(ET.tostring(fnode)))
                break
        with self.assertRaisesRegex(ValueError,"duplicate Yoruba source annotation"):
            s.extract_yoruba_notes(ET.tostring(root3,encoding="utf-8"),chapters,digest)
        with self.assertRaisesRegex(ValueError,"annotation content differs"):
            s.extract_yoruba_notes(raw,chapters,"0"*64)

    def test_source_notes_archive_and_hash_fail_closed(self):
        spec=s.load_spec(EDITION)
        with tempfile.TemporaryDirectory() as d:
            archive=Path(d)/"notes.zip"
            with zipfile.ZipFile(archive,"w") as z:z.writestr("yor_usfx.xml",b"<usfx/>")
            with self.assertRaises(ValueError):s.read_yoruba_notes(archive,spec,{})
            with self.assertRaises(ValueError):s.read_yoruba_notes(None,spec,{})

    def test_standalone_chapter_manifest_bundle_and_release_note_identity(self):
        spec=s.load_spec(EDITION);spec.pop("manifestSha256")
        fake={("GEN",1):[{"verse":1,"text":"ọ̀rọ̀"}],
              ("MAT",23):[{"verse":13,"text":"ẹ̀dà"},{"verse":15,"text":"ọ̀rọ̀"}]}
        notes={("MAT",23):[{"afterVerse":13,"omittedVerse":14,"text":"13:13\nÀlàyé\n14\nỌ̀rọ̀\n"}]}
        work=None
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)/"work";bundle=Path(d)/"bundle"
            with patch.object(s,"read_pinned_source",return_value=b""),patch.object(s,"parse_vpl",return_value=fake),patch.object(s,"read_yoruba_notes",return_value=notes),patch.object(s,"COUNTS",{"ot":1,"nt":1}):
                s.build(spec,Path(d)/"source",work,Path(d)/"notes")
            with patch.object(f,"load_spec",return_value=spec),patch.object(f,"COUNTS",{"ot":1,"nt":1}):f.bundle(EDITION,work,bundle)
            name=f"{EDITION}_40_023.json"
            chapter=json.loads((work/"nt"/name).read_bytes())
            ot=json.loads((work/"ot"/f"{EDITION}_01_001.json").read_bytes())
            manifest=json.loads((work/"nt/chapters.json").read_bytes())
            data=json.loads(gzip.decompress((bundle/f"{EDITION}-nt.json.gz").read_bytes()))
            self.assertEqual(chapter["verses"],fake["MAT",23])
            self.assertEqual(chapter["sourceNotes"],notes["MAT",23])
            self.assertNotIn("sourceNotes",ot)
            self.assertEqual(chapter["license"]["id"],"CC-BY-SA-4.0")
            for k in s.SHAREALIKE_METADATA:
                self.assertEqual(chapter["license"][k],spec[k])
                self.assertEqual(manifest["edition"][k],spec[k])
            self.assertIsNone(manifest["chapters"][0]["audio"])
            self.assertIsNone(manifest["chapters"][0]["timing"])
            self.assertEqual(data[name].encode(),(work/"nt"/name).read_bytes())
        calls=[]
        with patch.dict("os.environ",{"GITHUB_SHA":"test"}):
            s.draft(spec,"nt",lambda method,url,payload:calls.append(payload),lambda url:[],"https://api.github.com/repos/Persie0/bible")
        body=calls[0]["body"]
        for key in ("copyright","attribution","licenseDeed","formatNotice"):
            self.assertIn(spec[key],body)
        self.assertIn("No prerecorded audio or timing",body)


if __name__=="__main__":
    unittest.main()
