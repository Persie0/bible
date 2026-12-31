import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import scripture_text as s
import scripture_offline_bundle as f

EDITION="arb-vandyck1865-20261222"

class ArabicTextTests(unittest.TestCase):
    def test_exact_published_edition(self):
        spec=s.load_spec(EDITION)
        self.assertEqual(spec['language'],'ar')
        self.assertEqual(spec['name'],'الكتاب المقدس باللغة العربية، فان دايك')
        self.assertEqual(spec['license'],'Public Domain')
        self.assertEqual(spec['sourcePublished'],'1865')
        self.assertEqual(spec['sourceFileDate'],'2026-12-22')
        self.assertEqual(spec['expectedVerses'],31104)
        self.assertEqual(spec['blankVerses'],[])
        self.assertEqual(spec['contributor'],'American Bible Society')
        self.assertEqual(spec['sourceRowSha256'],'4948f0c0c0e10b627e5d1e4c25e3ee53aebdb4e389aca3e514b84b8d3a43081c')
        for k in ('name','language','license','sourceUrl','licenseUrl','sourceSha256','sourceArchiveSha256','sourceXmlSha256','sourceNoticeSha256','sourceRowSha256','expectedVerses','blankVerses','translator','contributor','attribution','formatNotice'):
            with self.subTest(key=k),self.assertRaises(ValueError):
                s.arabic_metadata({**spec,k:'unreviewed'})
    def test_exact_rtl_diacritics_and_reject_gaps(self):
        rows=['السَّلَامُ عَلَيْكُمْ.','كِتَابٌ، عَرَبِيٌّ!  ١٢٣']
        raw=('GEN 1:1 '+rows[0]+'\nGEN 1:2 '+rows[1]+'\n').encode()
        parsed=s.parse_vpl(raw,{'expectedVerses':2,'blankVerses':[]},canon=(('GEN',1),))
        self.assertEqual(parsed[('GEN',1)],[{'verse':i,'text':t} for i,t in enumerate(rows,1)])
        for bad in (raw.replace(b'1:2',b'1:3'),raw.replace(b'1:2',b'1:1'),raw.replace(b'1:2',b'1:2-3')):
            with self.assertRaises(ValueError):s.parse_vpl(bad,{'expectedVerses':2,'blankVerses':[]},canon=(('GEN',1),))
    def test_manifest_and_chapter_provenance(self):
        spec=s.load_spec(EDITION);spec.pop('manifestSha256')
        fake={('GEN',1):[{'verse':1,'text':'كِتَابٌ، عَرَبِيٌّ'}],('MAT',1):[{'verse':1,'text':'كَلَام'}]}
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)/'work';bundle=Path(d)/'bundle'
            with patch.object(s,'read_pinned_source',return_value=b''),patch.object(s,'parse_vpl',return_value=fake),patch.object(s,'COUNTS',{'ot':1,'nt':1}):
                s.build(spec,Path(d)/'source',work)
            with patch.object(f,'load_spec',return_value=spec),patch.object(f,'COUNTS',{'ot':1,'nt':1}):f.bundle(EDITION,work,bundle)
            name=f'{EDITION}_01_001.json'
            chapter=json.loads((work/'ot'/name).read_bytes());manifest=json.loads((work/'ot/chapters.json').read_bytes())
            self.assertEqual(chapter['verses'],fake[('GEN',1)])
            self.assertEqual(chapter['license']['id'],'Public Domain')
            for k in ('attribution','formatNotice','publisher','translator','contributor'):
                self.assertEqual(chapter['license'][k],spec[k])
                self.assertEqual(manifest['edition'][k],spec[k])
            self.assertEqual(manifest['narration'],{'mode':'device-tts','language':'ar'})
            self.assertEqual(json.loads(gzip.decompress((bundle/f'{EDITION}-ot.json.gz').read_bytes()))[name].encode(),(work/'ot'/name).read_bytes())

if __name__=='__main__':unittest.main()
