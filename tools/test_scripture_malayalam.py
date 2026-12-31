import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import scripture_text as s
import scripture_offline_bundle as f

EDITION = "mal-satyavedapustakam2015-20250512"


class MalayalamTextTests(unittest.TestCase):
    def test_exact_published_edition_and_license(self):
        spec = s.load_spec(EDITION)
        self.assertEqual(spec['language'], 'ml-IN')
        self.assertEqual(spec['expectedVerses'], 31098)
        self.assertEqual(spec['blankVerses'], [])
        self.assertEqual(spec['license'], 'CC-BY-SA-4.0')
        meta = s.edition_metadata(spec)
        self.assertEqual(meta['licenseDeed'], 'https://creativecommons.org/licenses/by-sa/4.0/')
        self.assertEqual(meta['copyright'], 'Copyright © 2015 The Free Bible Foundation')
        self.assertIn('brackets', meta['formatNotice'])
        for k in (*s.SHAREALIKE_METADATA, 'name', 'language', 'sourceUrl', 'licenseUrl', 'id'):
            with self.subTest(key=k), self.assertRaises(ValueError):
                s.sharealike_metadata({**spec, k: 'unreviewed'})

    def test_preserve_brackets_and_exact_unicode(self):
        raw = 'GEN 1:1 ആദിയിൽ  ദൈവം.\nGEN 1:2 [ഭൂമി] “വെള്ളം”\n'.encode()
        spec = {'expectedVerses': 2, 'blankVerses': []}
        parsed = s.parse_vpl(raw, spec, canon=(('GEN', 1),))
        self.assertEqual(parsed[('GEN', 1)], [
            {'verse': 1, 'text': 'ആദിയിൽ  ദൈവം.'},
            {'verse': 2, 'text': '[ഭൂമി] “വെള്ളം”'},
        ])
        for bad in (raw.replace(b'1:2', b'1:3'), raw.replace(b'1:2', b'1:1')):
            with self.assertRaises(ValueError):
                s.parse_vpl(bad, spec, canon=(('GEN', 1),))

    def test_standalone_assets_and_offline_bundle_keep_license(self):
        spec = s.load_spec(EDITION)
        spec.pop('manifestSha256', None)
        fake = {('GEN', 1): [{'verse': 1, 'text': '[ഭൂമി]'}], ('MAT', 1): [{'verse': 1, 'text': 'യേശു'}]}
        with tempfile.TemporaryDirectory() as d:
            work = Path(d) / 'work'
            bundle = Path(d) / 'bundle'
            with patch.object(s, 'read_pinned_source', return_value=b''), patch.object(s, 'parse_vpl', return_value=fake), patch.object(s, 'COUNTS', {'ot': 1, 'nt': 1}):
                s.build(spec, Path(d) / 'source', work)
            with patch.object(f, 'load_spec', return_value=spec), patch.object(f, 'COUNTS', {'ot': 1, 'nt': 1}):
                f.bundle(EDITION, work, bundle)
            name = f'{EDITION}_01_001.json'
            chapter = json.loads((work / 'ot' / name).read_bytes())
            manifest = json.loads((work / 'ot/chapters.json').read_bytes())
            data = json.loads(gzip.decompress((bundle / f'{EDITION}-ot.json.gz').read_bytes()))
            self.assertEqual(chapter['verses'], fake[('GEN', 1)])
            self.assertEqual(chapter['license']['id'], 'CC-BY-SA-4.0')
            self.assertEqual(chapter['license']['sourceUrl'], spec['sourceUrl'])
            for k in s.SHAREALIKE_METADATA:
                self.assertEqual(chapter['license'][k], spec[k])
                self.assertEqual(manifest['edition'][k], spec[k])
            self.assertEqual(manifest['narration'], {'mode': 'device-tts', 'language': 'ml-IN'})
            self.assertIsNone(manifest['chapters'][0]['audio'])
            self.assertIsNone(manifest['chapters'][0]['timing'])
            self.assertEqual(data[name].encode(), (work / 'ot' / name).read_bytes())

    def test_draft_release_has_sharealike_attribution(self):
        spec = s.load_spec(EDITION)
        calls = []
        def api(method, url, payload):
            calls.append(payload)
            return {'id': 1, 'draft': True}
        with patch.dict('os.environ', {'GITHUB_SHA': 'test'}):
            s.draft(spec, 'ot', api, lambda url: [], 'https://api.github.com/repos/Persie0/bible')
        body = calls[0]['body']
        for k in s.SHAREALIKE_METADATA:
            self.assertIn(spec[k], body)
        self.assertIn('No prerecorded audio or timing', body)


if __name__ == '__main__':
    unittest.main()
