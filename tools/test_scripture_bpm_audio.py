import http.client
import shutil
import subprocess
import tempfile
from pathlib import Path
import unittest
import urllib.error
from unittest.mock import patch
import zipfile

import scripture_bpm_audio as a


class BPMAudioTests(unittest.TestCase):
    def test_exact_publisher_index(self):
        index = a.load_index()
        self.assertEqual(len(index["ot"]["entries"]),929)
        self.assertEqual(len(index["nt"]["entries"]),260)
        self.assertEqual(a.identity("porbrbsl_002_GÊN_01.mp3"),{"book":1,"bookId":"GEN","chapter":1})
        self.assertEqual(a.identity("porbrbsl_020_SAL_001.mp3"),{"book":19,"bookId":"PSA","chapter":1})
        self.assertEqual(a.identity("porbrbsl_079_EFÉ _01.mp3"),{"book":49,"bookId":"EPH","chapter":1})
        self.assertEqual(a.identity("porbrbsl_096_APO_22.mp3"),{"book":66,"bookId":"REV","chapter":22})
        self.assertEqual(a.identity("porbrbsl_070_MAT_01.mp3"),{"book":40,"bookId":"MAT","chapter":1})

    def test_invalid_source_identity(self):
        for name in ("../porbrbsl_002_GÊN_01.mp3","porbrbsl_002_GÊN_51.mp3",
                     "porbrbsl_020_SAL_01.mp3","porbrbsl_049_MAT_01.mp3",
                     "porbrbsl_079_EFÉ_01.mp3","porbrbsl_096_APO_23.mp3"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                a.identity(name)

    def test_archive_inventory_changed_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.zip"
            with zipfile.ZipFile(p,"w",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("porbrbsl_002_GÊN_01.mp3",b"fixture")
            with zipfile.ZipFile(p) as z:
                i=z.infolist()[0]
            spec={"bytes":p.stat().st_size,"entries":[{"name":i.filename,"bytes":i.file_size,
                  "compressedBytes":i.compress_size,"crc32":f"{i.CRC:08x}","offset":i.header_offset,"method":i.compress_type}]}
            a.verify_archive(p,spec)
            spec["entries"][0]["crc32"]="00000000"
            with self.assertRaisesRegex(ValueError,"inventory changed"):
                a.verify_archive(p,spec)

    def test_transport_padding(self):
        self.assertEqual(a.transport_padding(576),0)
        self.assertEqual(a.transport_padding(577),46)
        self.assertEqual(a.transport_padding(622),1)
        self.assertEqual(a.transport_padding(623),0)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_real_encoding_nonmusical_signal(self):
        with tempfile.TemporaryDirectory() as d:
            src,dst=Path(d)/"source.mp3",Path(d)/"encoded.mp3"
            # Technical test signal, not Scripture and not a musical passage.
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",
                            "sine=frequency=997:sample_rate=24000","-t","1.023",
                            "-c:a","libmp3lame","-b:a","48k",str(src)],check=True)
            record=a.convert(src,dst)
            self.assertEqual(record["decodedSamples"],record["sourceSamples"]+record["terminalEncoderPaddingSamples"])
            self.assertGreaterEqual(record["alignedPcmCorrelation"],0.8)
            self.assertEqual(record["bytes"],dst.stat().st_size)



class UploadTransportRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        (self.work / "ot").mkdir()
        path = self.work / "ot" / "chapter.mp3"
        path.write_bytes(b"fixture exact bytes")
        self.rec = {"name":path.name,"bytes":path.stat().st_size,"sha256":a.sha(path)}
        self.release = {"id":42,"tag_name":a.tag("ot"),"draft":True,
                        "body": "Managed by tools/scripture_bpm_audio.py; edition "+a.AUDIO_EDITION+"; schema 1.",
                        "upload_url":"https://uploads.github.com/repos/Persie0/bible/releases/42/assets{?name,label}"}
        self.assets = {}
        self.posts = 0
        self.deletes = 0
        self.refreshes = 0
        self.listings = 0
        self.remote = dict(self.release)

    def good_asset(self):
        return {"id":7,"name":self.rec["name"],"state":"uploaded","size":self.rec["bytes"],
                "digest":"sha256:"+self.rec["sha256"]}

    def run_upload(self, first_result, *, always=False, error=None):
        def pages(url):
            self.assertEqual(url,a.BASE+"/releases/42/assets")
            self.listings += 1
            return list(self.assets.values())

        def api(method,url,data=None,content_type=None):
            if method == "GET":
                self.assertEqual(url,a.BASE+"/releases/42")
                self.refreshes += 1
                return dict(self.remote)
            if method == "DELETE":
                self.deletes += 1
                self.assertEqual(url,a.BASE+"/releases/assets/7")
                self.assets.clear()
                return None
            self.assertEqual(method,"POST")
            self.assertTrue(url.startswith("https://uploads.github.com/"))
            self.assertEqual(data,b"fixture exact bytes")
            self.posts += 1
            if self.posts == 1 or always:
                first_result()
                raise error or http.client.RemoteDisconnected("ambiguous response")
            result=self.good_asset()
            self.assets[result["name"]]=result
            return result
        # Exercise the actual shared reconciler, rather than mocking the function under test.
        with patch("publish.pages",side_effect=pages),patch("publish.api",side_effect=api), \
             patch.object(a,"api",side_effect=api),patch("time.sleep"):
            return a.upload_reconciled("ot",self.release,[self.rec],self.work)

    def test_committed_ambiguous_post_is_not_uploaded_twice(self):
        result=self.run_upload(lambda:self.assets.update({self.rec["name"]:self.good_asset()}))
        self.assertEqual(self.posts,1)
        self.assertEqual(self.deletes,0)
        self.assertEqual(self.refreshes,1)
        self.assertGreaterEqual(self.listings,3)
        self.assertTrue(result["draft"])

    def test_absent_ambiguous_post_is_retried_after_relisting(self):
        self.run_upload(lambda:None,error=ConnectionResetError("reset"))
        self.assertEqual(self.posts,2)
        self.assertEqual(self.deletes,0)
        self.assertEqual(self.refreshes,1)
        self.assertGreaterEqual(self.listings,3)

    def test_transport_retry_limit_is_bounded(self):
        with self.assertRaises(http.client.RemoteDisconnected):
            self.run_upload(lambda:None,always=True)
        self.assertEqual(self.posts,a.UPLOAD_PASSES)
        self.assertEqual(self.refreshes,a.UPLOAD_PASSES-1)
        self.assertEqual(self.deletes,0)

    def test_mismatching_committed_asset_fails_closed(self):
        def committed_wrong():
            bad=self.good_asset()
            bad["digest"]="sha256:"+"0"*64
            self.assets[bad["name"]]=bad
        with self.assertRaisesRegex(ValueError,"preexisting asset differs"):
            self.run_upload(committed_wrong)
        self.assertEqual(self.posts,1)
        self.assertEqual(self.deletes,0)

    def test_published_after_ambiguous_post_is_not_mutated(self):
        def now_published():
            self.remote["draft"]=False
        with self.assertRaisesRegex(ValueError,"published release does not match"):
            self.run_upload(now_published)
        self.assertEqual(self.posts,1)
        self.assertEqual(self.deletes,0)

    def test_empty_starter_reconciled_only_in_draft(self):
        def starter():
            self.assets[self.rec["name"]]={"id":7,"name":self.rec["name"],"state":"starter","size":0}
        self.run_upload(starter)
        self.assertEqual(self.posts,2)
        self.assertEqual(self.deletes,1)

    def test_published_exact_commit_is_verified_without_mutation(self):
        def published_exact():
            self.assets[self.rec["name"]]=self.good_asset()
            self.remote["draft"]=False
        result=self.run_upload(published_exact)
        self.assertFalse(result["draft"])
        self.assertEqual(self.posts,1)
        self.assertEqual(self.deletes,0)

    def test_changed_release_identity_fails_before_relisting(self):
        def replaced():
            self.remote["tag_name"]="other-release"
        with self.assertRaisesRegex(ValueError,"release identity changed"):
            self.run_upload(replaced)
        self.assertEqual(self.posts,1)
        self.assertEqual(self.deletes,0)
        self.assertEqual(self.listings,1)

    def test_only_ambiguous_transport_wrapped_by_urlerror_retries(self):
        self.assertTrue(a.retryable_transport(urllib.error.URLError(ConnectionResetError("reset"))))
        self.assertTrue(a.retryable_transport(http.client.IncompleteRead(b"x")))
        self.assertFalse(a.retryable_transport(urllib.error.HTTPError("https://example.invalid",403,"forbidden",{},None)))
        self.assertFalse(a.retryable_transport(urllib.error.URLError("certificate invalid")))

    def test_nontransport_error_not_retried(self):
        with self.assertRaisesRegex(ValueError,"invalid"):
            self.run_upload(lambda:None,error=ValueError("invalid"))
        self.assertEqual(self.posts,1)
        self.assertEqual(self.refreshes,0)


if __name__=="__main__":unittest.main()
