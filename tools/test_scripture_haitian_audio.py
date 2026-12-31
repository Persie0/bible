import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import json
import shutil
import subprocess

import scripture_haitian_audio as a

class HaitianAudioTests(unittest.TestCase):
    def test_exact_publisher_index(self):
        index=a.load_index()
        self.assertEqual(len(index),1189)
        self.assertEqual(len({(r['book'],r['chapter']) for r in index}),1189)
        self.assertEqual(a.identity('13020I_KWO_20.mp3'),{'book':13,'bookId':'1CH','chapter':20})
        self.assertEqual(a.identity('17001_EST_2.mp3'),{'book':17,'bookId':'EST','chapter':2})
        self.assertEqual(a.identity('33006_MIC_7.mp3'),{'book':33,'bookId':'MIC','chapter':7})
    def test_unreviewed_filename_rejected(self):
        for name in ['../01001_JEN_1.mp3','01001_JEN_2.mp3','13020_I_KWO_20.mp3','17002_EST_2.mp3','33007_MIC_7.mp3','01001_EXO_1.mp3','01051_JEN_51.mp3','66022_REV_23.mp3','02001EGZ_1.mp3']:
            with self.subTest(name=name),self.assertRaises(ValueError):
                a.identity(name)
    def test_archive_inventory_rejects_altered_member_and_extras(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.zip'
            with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('01001_JEN_1.mp3',b'fixture')
                z.writestr('copr.htm',b'copyright')
            with zipfile.ZipFile(p) as z:
                v=z.infolist()[0]
            idx=[{**a.identity(v.filename),'sourceName':v.filename,'sourceBytes':v.file_size,'crc32':f'{v.CRC:08x}','zipCompressedBytes':v.compress_size,'zipLocalHeaderOffset':v.header_offset}]
            with patch.object(a,'ANCILLARY',{'copr.htm'}),patch.object(a,'NOTICE_SHA',a.hash_bytes(b'copyright')):
                a.verify_inventory(p,idx)
                for key in ['crc32','sourceBytes','zipCompressedBytes','zipLocalHeaderOffset','sourceName']:
                    with self.subTest(key=key),self.assertRaises(ValueError):
                        a.verify_inventory(p,[{**idx[0],key:'bogus'}])
                with patch.object(a,'ANCILLARY',set()),self.assertRaises(ValueError):
                    a.verify_inventory(p,idx)
    def test_manifest_independent_of_text_and_truthful_license(self):
        record={'name':'chapter.mp3','sourceBytes':100,'durationMs':123,'sha256':'a'*64,'bytes':50}
        member={'sourceName':'01001_JEN_1.mp3','crc32':'0'*8,'book':1,'bookId':'GEN','chapter':1}
        desc=a.chapter_descriptor('ot',member,record)
        with self.assertRaisesRegex(ValueError,'incomplete audio manifest'):
            a.manifest('ot',[desc])
        with patch.object(a,'COUNTS',{'ot':1,'nt':1}):
            m=a.manifest('ot',[desc])
        self.assertEqual(m['edition'],'hat-bsa2023-20261229')
        self.assertEqual(m['narration']['audioEdition'],'hat-bsa2023-audio20261229')
        self.assertEqual(m['narration']['license'],'CC-BY-SA-4.0')
        self.assertIn('2017–2024 Ron Smith',m['narration']['copyright'])
        self.assertIn('not verified',m['narration']['alignment'])
        self.assertIsNone(desc['timing'])
        self.assertEqual(desc['audio']['sourceName'],'01001_JEN_1.mp3')
        self.assertEqual(desc['audio']['sourceCrc32'],'0'*8)
        self.assertEqual(desc['audio']['textEdition'],'hat-bsa2023-20261229')
        self.assertNotIn('text',desc)
    def test_single_release_snapshot_duplicate_and_unrelated_fail_closed(self):
        good={'id':1,'tag_name':a.tag('ot'),'body':a.MARKER,'draft':True}
        self.assertEqual(a.managed_release('ot',[good]),good)
        with self.assertRaises(ValueError):a.managed_release('ot',[good,{**good,'id':2}])
        with self.assertRaises(ValueError):a.managed_release('ot',[{**good,'body':'unrelated'}])
        with patch.object(a,'api') as api,patch.dict(os.environ,{'GITHUB_SHA':'test'}):
            self.assertEqual(a.draft('ot',[good]),good);api.assert_not_called()
    def test_published_text_must_match_before_audio_drafts(self):
        good=[{'id':i+1,'tag_name':f'scripture-{a.EDITION}-text-{part}-v1','draft':False} for i,part in enumerate(a.SECTIONS)]
        def pages(url):
            if url.endswith('/releases'):return good
            return [{'name':'chapters.json','state':'uploaded','digest':'sha256:'+a.TEXT_MANIFESTS['ot' if '/1/' in url else 'nt']}]
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'GITHUB_REPOSITORY':a.REPO,'GITHUB_REF':'refs/heads/main'}),patch.object(a,'pages',side_effect=pages),patch.object(a,'draft',side_effect=RuntimeError('both verified')):
            with self.assertRaisesRegex(RuntimeError,'both verified'):a.publish(Path(d),{})
            good[1]['draft']=True
            with self.assertRaisesRegex(ValueError,'matching text release not public'):a.publish(Path(d),{})
    def test_exact_explicit_push_trigger(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);trigger=root/a.TRIGGER_PATH
            trigger.parent.mkdir(parents=True)
            trigger.write_text(json.dumps(a.expected_trigger(),indent=2)+"\n")
            with patch.object(a,'ROOT',root),patch.dict(os.environ,{'GITHUB_EVENT_NAME':'push'}):
                a.validate_publish_event(trigger)
                for key in ('action','audioEdition','textEdition','sourceArchiveSha256','textManifestSha256'):
                    bad={**a.expected_trigger(),key:'wrong'}
                    trigger.write_text(json.dumps(bad,indent=2)+"\n")
                    with self.subTest(key=key),self.assertRaises(ValueError):a.validate_publish_event(trigger)
                trigger.write_text(json.dumps({**a.expected_trigger(),'extra':True}))
                with self.assertRaises(ValueError):a.validate_publish_event(trigger)
                with self.assertRaises(ValueError):a.validate_publish_event(None)
                with self.assertRaises(ValueError):a.validate_publish_event(root/'other.json')
            with patch.dict(os.environ,{'GITHUB_EVENT_NAME':'workflow_dispatch'}):
                a.validate_publish_event(None)
                with self.assertRaises(ValueError):a.validate_publish_event(trigger)
            with patch.dict(os.environ,{'GITHUB_EVENT_NAME':'pull_request'}):
                with self.assertRaises(ValueError):a.validate_publish_event(None)
    def test_full_archive_pin_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive.zip';p.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'unreviewed audio archive revision'):
                a.verify_archive(p,[])
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
    def test_real_encoding_nonmusical_signal(self):
        with tempfile.TemporaryDirectory() as d:
            src,dst=Path(d)/'source.mp3',Path(d)/'encoded.mp3'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=997:sample_rate=24000','-t','1.023','-c:a','libmp3lame','-b:a','48k',str(src)],check=True)
            record=a.convert(src,dst)
            self.assertEqual(record['decodedSamples'],record['sourceSamples']+record['terminalEncoderPaddingSamples'])
            self.assertGreaterEqual(record['alignedPcmCorrelation'],0.80)
            self.assertEqual(record['bytes'],dst.stat().st_size)

if __name__=='__main__':unittest.main()
