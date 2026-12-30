import json, tempfile, zipfile, unittest, pathlib, subprocess, hashlib
import publish

class TestAudio(unittest.TestCase):
    def test_index(self):
        data = publish.read_index()
        self.assertEqual(len(data['ot']['entries']),929)
        self.assertEqual(len(data['nt']['entries']),260)
        self.assertEqual(len({publish.output_name(e['name']) for s in data.values() for e in s['entries']}),1189)
        self.assertEqual(publish.output_name('BSB_01_Gen_001_H.m4a'),'BSB_01_Gen_001_H.mp3')
    def test_archive_rejects_modified_and_extra(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'archive.zip'
            with zipfile.ZipFile(p,'w') as z: z.writestr('BSB_01_Gen_001_H.m4a',b'abc')
            spec={'bytes':p.stat().st_size,'entries':[{'name':'BSB_01_Gen_001_H.m4a','bytes':3,'crc32':'352441c2'}]}
            publish.verify_zip(p,spec)
            with self.assertRaises(ValueError):publish.verify_zip(p,{**spec,'entries':[]})
            spec['entries'][0]['crc32']='00000000'
            with self.assertRaises(ValueError):publish.verify_zip(p,spec)
    def test_output_format_and_duration(self):
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/'BSB_01_Gen_001_H.m4a';dst=src.with_suffix('.mp3')
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2','-c:a','aac','-b:a','64k',str(src)],check=True)
            result=publish.convert(src,dst)
            self.assertEqual(result['sha256'],hashlib.sha256(dst.read_bytes()).hexdigest())
            self.assertEqual(result['bytes'],dst.stat().st_size)
            self.assertLess(abs(result['duration_seconds']-2),.2)
            self.assertLess(dst.stat().st_size,src.stat().st_size)
    def test_asset_guard(self):
        p={'name':'x.mp3','bytes':123,'sha256':'a'*64}
        self.assertTrue(publish.asset_matches({'name':'x.mp3','size':123,'state':'uploaded','digest':'sha256:'+'a'*64},p))
        self.assertFalse(publish.asset_matches({'name':'x.mp3','size':123,'state':'uploaded','digest':'sha256:'+'b'*64},p))

if __name__=='__main__':unittest.main()
