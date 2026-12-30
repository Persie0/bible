import shutil
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import zipfile
import zlib

import scripture_audio as a


class AudioTests(unittest.TestCase):
    def test_exact_publisher_index(self):
        index = a.load_index()
        self.assertEqual(len(index["ot"]["entries"]), 929)
        self.assertEqual(len(index["nt"]["entries"]), 260)
        self.assertEqual(a.identity("41_Mar001.mp3"),
                         {"book": 41, "bookId": "MRK", "chapter": 1})
        self.assertEqual(a.identity("66_Apo022.mp3"),
                         {"book": 66, "bookId": "REV", "chapter": 22})

    def test_known_bad_chapter_is_exactly_pinned_not_generic_skip(self):
        index = a.load_index()
        entry = next(r for r in index["ot"]["entries"] if r["name"] == "23_Isa005.mp3")
        expected = a.KNOWN_UNAVAILABLE[entry["name"]]
        self.assertEqual(a.identity(entry["name"]), {"book": 23, "bookId": "ISA", "chapter": 5})
        self.assertEqual(set(a.KNOWN_UNAVAILABLE), {"23_Isa005.mp3"})
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / entry["name"]
            source.write_bytes(b"\x00" * expected["sourceBytes"])
            with self.assertRaisesRegex(ValueError, "identity changed"):
                a.unavailable(source, entry)
            with patch.object(a, "sha", return_value=expected["sourceSha256"]):
                result = a.unavailable(source, entry)
                self.assertEqual(result["unavailableReason"], "source-mp3-corrupt-frame-stream")
                self.assertEqual(result["sourceSha256"], expected["sourceSha256"])
                descriptor = a.chapter_descriptor("ot", a.identity(entry["name"]), None, result)
                self.assertEqual(descriptor["chapter"], 5)
                self.assertIsNone(descriptor["audio"])
                self.assertIsNone(descriptor["timing"])
                self.assertEqual(descriptor["sourceCrc32"], "37cfb06d")
                self.assertEqual(descriptor["unavailableReason"], "source-mp3-corrupt-frame-stream")
                with self.assertRaisesRegex(ValueError, "must not have"):
                    a.chapter_descriptor("ot", a.identity(entry["name"]), {"name": "invalid.mp3"}, result)
                with self.assertRaisesRegex(ValueError, "identity changed"):
                    a.unavailable(source, {**entry, "crc32": "00000000"})
            self.assertIsNone(a.unavailable(source, {"name": "23_Isa006.mp3"}))

    def test_known_bad_chapter_still_counts_in_canon(self):
        index = a.load_index()
        self.assertEqual(len(a.names("ot")), 929)
        self.assertEqual(len(a.names("nt")), 260)
        self.assertEqual(sum(r["name"] not in a.KNOWN_UNAVAILABLE
                             for r in index["ot"]["entries"]), 928)

    def test_reject_invalid_names(self):
        for name in ("../01_Gen001.mp3", "01_Gen051.mp3", "00_Gen001.mp3",
                     "01_Exo001.mp3", "66_Apo023.mp3"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                a.identity(name)

    def test_changed_inventory_fails(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "sample.zip"
            member = b"unit test fixture"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("01_Gen001.mp3", member)
            spec = {"bytes": path.stat().st_size,
                    "entries": [{"name": "01_Gen001.mp3", "bytes": len(member),
                                 "crc32": f"{zlib.crc32(member):08x}"}]}
            a.verify_archive(path, spec)
            spec["entries"][0]["crc32"] = "00000000"
            with self.assertRaisesRegex(ValueError, "inventory changed"):
                a.verify_archive(path, spec)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg unavailable")
    def test_real_encoding_silent_fixture(self):
        # A silent codec fixture, not a purported Scripture recording.
        with tempfile.TemporaryDirectory() as work:
            source, dest = Path(work) / "source.mp3", Path(work) / "result.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=16000:cl=mono", "-t", "1",
                            "-c:a", "libmp3lame", "-b:a", "40k", str(source)], check=True)
            result = a.convert(source, dest)
            self.assertGreater(result["durationMs"], 0)
            self.assertEqual(result["bytes"], dest.stat().st_size)
            metadata = a.probe(dest)
            self.assertEqual(int(metadata["sample_rate"]), 22050)
            self.assertEqual(int(metadata["bit_rate"]), 24000)
            self.assertEqual(metadata["channels"], 1)


if __name__ == "__main__":
    unittest.main()
