import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import gzip

import scripture_text as s
import scripture_offline_bundle as f

EDITION = "nya-occl2016-20250520"

class ChichewaTextTests(unittest.TestCase):
    def test_exact_published_edition_and_licenses(self):
        spec = s.load_spec(EDITION)
        self.assertEqual(spec['language'], 'ny-MW')
        self.assertEqual(spec['sourcePublished'], '2016')
        self.assertEqual(spec['sourceFileDate'], '2025-05-20')
        self.assertEqual(spec['expectedVerses'], 31104)
        self.assertEqual(spec['blankVerses'], [])
        self.assertNotIn('missingVerseIds',spec)
        self.assertEqual(spec['sourceNoticeDate'],'2025-05-20')
        self.assertEqual(spec['sourceRowSha256'],'7aba431f07952730801cfc7caf8bc7705681958e2a24bcf9626e8884c9ef05c5')
        self.assertEqual(spec['license'], 'CC-BY-SA-4.0')
        meta = s.edition_metadata(spec)
        self.assertEqual(meta['licenseDeed'], 'https://creativecommons.org/licenses/by-sa/4.0/')
        self.assertIn('Copyright © 2002, 2016 by Biblica, Inc.', meta['copyright'])
        self.assertIn('no verse wording, punctuation, editorial brackets or numbering changed', meta['formatNotice'])
        for k in (*s.SHAREALIKE_METADATA,'name','language','sourceUrl','licenseUrl','license','sourceSha256','sourceArchiveSha256','sourceNoticeSha256','sourceXmlSha256','sourceBytes','sourceArchiveBytes','sourceRowSha256','expectedVerses','blankVerses','translator','contributor'):
            with self.subTest(key=k), self.assertRaises(ValueError):
                s.sharealike_metadata({**spec,k:'unreviewed'})
        with self.assertRaises(ValueError):s.sharealike_metadata({**spec,'id':'other-edition'})
        with self.assertRaises(ValueError):s.sharealike_metadata({**spec,'id':s.SHAREALIKE_EDITION})

    def test_preserve_exact_chichewa_brackets_and_typography(self):
        raw = 'GEN 1:1 Mawu a Mulungu.\nGEN 1:2 [Mulungu]  “dziko”\n'.encode()
        parsed = s.parse_vpl(raw,{'expectedVerses':2,'blankVerses':[]},canon=(('GEN',1),))
        self.assertEqual(parsed[('GEN',1)][1],{'verse':2,'text':'[Mulungu]  “dziko”'})
        with self.assertRaises(ValueError):
            s.parse_vpl(raw.replace(b'1:2',b'1:3'),{'expectedVerses':2,'blankVerses':[]},canon=(('GEN',1),))

    def test_manifest_and_standalone_chapter_embed_sharealike_notice(self):
        spec = s.load_spec(EDITION);spec.pop('manifestSha256')
        fake = {('GEN',1):[{'verse':1,'text':'dziko [Mulungu]'}],('MAT',1):[{'verse':1,'text':'Yesu'}]}
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)/'work';bundle=Path(d)/'bundle'
            with patch.object(s,'read_pinned_source',return_value=b''),patch.object(s,'parse_vpl',return_value=fake),patch.object(s,'COUNTS',{'ot':1,'nt':1}):
                s.build(spec,Path(d)/'source',work)
            with patch.object(f,'load_spec',return_value=spec),patch.object(f,'COUNTS',{'ot':1,'nt':1}):f.bundle(EDITION,work,bundle)
            name=f'{EDITION}_01_001.json';chapter=json.loads((work/'ot'/name).read_bytes());manifest=json.loads((work/'ot/chapters.json').read_bytes());data=json.loads(gzip.decompress((bundle/f'{EDITION}-ot.json.gz').read_bytes()))
            self.assertEqual(chapter['verses'],fake[('GEN',1)])
            self.assertEqual(chapter['license']['id'],'CC-BY-SA-4.0')
            self.assertEqual(chapter['license']['sourceUrl'],spec['sourceUrl'])
            for k in s.SHAREALIKE_METADATA:
                self.assertEqual(chapter['license'][k],spec[k]);self.assertEqual(manifest['edition'][k],spec[k])
            self.assertEqual(data[name].encode(),(work/'ot'/name).read_bytes())

    def test_draft_release_has_sharealike_attribution(self):
        spec=s.load_spec(EDITION);calls=[]
        def api(method,url,payload):calls.append(payload);return {'id':1,'draft':True}
        with patch.dict('os.environ',{'GITHUB_SHA':'test'}):s.draft(spec,'ot',api,lambda url:[],'https://api.github.com/repos/Persie0/bible')
        body=calls[0]['body']
        self.assertIn(spec['copyright'],body);self.assertIn(spec['attribution'],body);self.assertIn(spec['licenseDeed'],body);self.assertIn(spec['formatNotice'],body)
        self.assertIn('No prerecorded audio or timing',body)

if __name__=='__main__':unittest.main()
