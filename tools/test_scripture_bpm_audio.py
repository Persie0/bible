import shutil
import subprocess
import tempfile
from pathlib import Path
import unittest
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


if __name__=="__main__":unittest.main()
