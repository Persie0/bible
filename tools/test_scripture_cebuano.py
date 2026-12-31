import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import scripture_text as s
import scripture_offline_bundle as f

EDITION = "ceb-ulb2019-20200608"
VERSE_IDS = list(range(1,14)) + list(range(15,40))

def fake_chapters():
    return ('\n'.join([f'MAT {i}:1 Source' for i in range(1,23)] +
                      [f'MAT 23:{i} [Source {i}]' for i in VERSE_IDS]) + '\n').encode()


class CebuanoTextTests(unittest.TestCase):
    def test_exact_published_edition_and_license(self):
        spec = s.load_spec(EDITION)
        self.assertEqual(spec['language'], 'ceb-PH')
        self.assertEqual(spec['expectedVerses'], 31103)
        self.assertEqual(spec['blankVerses'], [])
        self.assertEqual(spec['missingVerseIds'], ['MAT 23:14'])
        self.assertEqual(spec['license'], 'CC-BY-SA-4.0')
        meta = s.edition_metadata(spec)
        self.assertEqual(meta['licenseDeed'], 'https://creativecommons.org/licenses/by-sa/4.0/')
        self.assertEqual(meta['copyright'], 'Copyright © 2019 Door43 World Missions Community')
        self.assertIn(spec['contributor'], meta['attribution'])
        self.assertIn('Verse 14 is absent from this edition (Matthew 23).', meta['formatNotice'])
        for k in (*s.SHAREALIKE_METADATA, 'name', 'language', 'sourceUrl', 'licenseUrl', 'id'):
            with self.subTest(key=k), self.assertRaises(ValueError):
                s.sharealike_metadata({**spec, k: 'unreviewed'})

    def test_exact_omission_only(self):
        spec = {'id': EDITION, 'expectedVerses': 60, 'blankVerses': [], 'missingVerseIds': ['MAT 23:14']}
        data = fake_chapters()
        parsed = s.parse_vpl(data, spec, canon=(('MAT', 23),))
        self.assertEqual([r['verse'] for r in parsed['MAT',23]], VERSE_IDS)
        self.assertEqual(parsed['MAT',23][13], {'verse':15,'text':'[Source 15]'})
        for bad in (
            data.replace(b'MAT 23:15', b'MAT 23:14',1),
            data.replace(b'MAT 23:15', b'MAT 23:13',1),
            data.replace(b'MAT 23:15 [Source 15]\n', b'',1),
            data.replace(b'MAT 23:39 [Source 39]\n', b'',1),
            data+b'MAT 23:40 Extra\n',
            data.replace(b'MAT 23:15',b'MAT 23:14 Inserted\nMAT 23:15',1),
            data.replace(b'MAT 22:1',b'MAT 22:2',1),
            data.replace(b'MAT 23:16 [Source 16]', b'MAT 23:16 ',1),
        ):
            with self.subTest(bad=bad[-100:]), self.assertRaises(ValueError):
                s.parse_vpl(bad, {**spec,'expectedVerses':len(bad.splitlines())},canon=(('MAT',23),))
        for bad_spec in ({**spec,'id':'other'},{**spec,'missingVerseIds':['MAT 23:15']},
                         {**spec,'missingVerseIds':[]},{**spec,'missingVerseIds':['MAT 23:14','MAT 22:2']},
                         {k:v for k,v in spec.items() if k!='missingVerseIds'}):
            with self.assertRaises(ValueError):
                s.parse_vpl(data,bad_spec,canon=(('MAT',23),))

    def test_other_editions_fail_on_gap_even_with_config(self):
        data = b'GEN 1:1 A\nGEN 1:3 B\n'
        spec = {'expectedVerses':2, 'blankVerses':[]}
        for extra in ({}, {'missingVerseIds':['GEN 1:2']}, {'id':EDITION,'missingVerseIds':['GEN 1:2']}):
            with self.assertRaises(ValueError):
                s.parse_vpl(data, {**spec, **extra}, canon=(('GEN',1),))

    def test_standalone_assets_and_offline_bundle_keep_license(self):
        spec = s.load_spec(EDITION)
        spec.pop('manifestSha256',None)
        fake = {('GEN',1):[{'verse':1,'text':'[Sinugdan]'}],
                ('MAT',23):[{'verse':i,'text':f'Text {i}'} for i in VERSE_IDS]}
        with tempfile.TemporaryDirectory() as d:
            work, bundle = Path(d)/'work',Path(d)/'bundle'
            with patch.object(s,'read_pinned_source',return_value=b''),patch.object(s,'parse_vpl',return_value=fake),patch.object(s,'COUNTS',{'ot':1,'nt':1}):
                s.build(spec,Path(d)/'source',work)
            with patch.object(f,'load_spec',return_value=spec),patch.object(f,'COUNTS',{'ot':1,'nt':1}):
                f.bundle(EDITION,work,bundle)
            name = f'{EDITION}_40_023.json'
            chapter = json.loads((work/'nt'/name).read_bytes())
            manifest = json.loads((work/'nt/chapters.json').read_bytes())
            data = json.loads(gzip.decompress((bundle/f'{EDITION}-nt.json.gz').read_bytes()))
            self.assertEqual(chapter['verses'],fake['MAT',23])
            self.assertEqual(chapter['license']['id'],'CC-BY-SA-4.0')
            self.assertEqual(chapter['license']['sourceUrl'],spec['sourceUrl'])
            for k in s.SHAREALIKE_METADATA:
                self.assertEqual(chapter['license'][k],spec[k])
                self.assertEqual(manifest['edition'][k],spec[k])
            self.assertEqual(manifest['narration'],{'mode':'device-tts','language':'ceb-PH'})
            self.assertIsNone(manifest['chapters'][0]['audio'])
            self.assertIsNone(manifest['chapters'][0]['timing'])
            self.assertEqual(data[name].encode(),(work/'nt'/name).read_bytes())

    def test_draft_release_has_sharealike_attribution(self):
        spec=s.load_spec(EDITION)
        calls=[]
        def api(method,url,payload):
            calls.append(payload)
            return {'id':1,'draft':True}
        with patch.dict('os.environ',{'GITHUB_SHA':'test'}):
            s.draft(spec,'nt',api,lambda url:[],'https://api.github.com/repos/Persie0/bible')
        body=calls[0]['body']
        for k in s.SHAREALIKE_METADATA: self.assertIn(spec[k],body)
        self.assertIn('No prerecorded audio or timing',body)


if __name__ == '__main__':
    unittest.main()
