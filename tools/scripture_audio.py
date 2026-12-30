#!/usr/bin/env python3
"""Licensed RV1909 synthetic chapter recordings, separate from immutable text v1."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

from scripture_text import ROOT, REPO, SECTIONS, COUNTS, SOURCE_IDS, USFM_IDS, CHAPTER_COUNTS
from scripture_text import require, json_bytes, put
from publish import api, pages, upload_all, BASE, sha, probe

PRODUCER = "https://www.publicdomainaudiobibles.com/RVA1909.html"
LEGAL = "https://www.publicdomainaudiobibles.com/Legal.html"
ENCODING = "MP3 mono 22050 Hz 24 kbps CBR"
# Source defect independently diagnosed against the pinned ZIP member's CRC and SHA.
# Do not silently skip any different member or transient conversion error.
KNOWN_UNAVAILABLE = {
    "23_Isa005.mp3": {
        "sourceSha256": "998ffbfdb9c323433df5602ddeb8c732d20152a2353fb422d3072012f346d3ba",
        "sourceBytes": 1549588,
        "sourceCrc32": "37cfb06d",
        "unavailableReason": "source-mp3-corrupt-frame-stream",
        "evidence": "MP3 frame chain interrupted at byte 1072948; strict FFmpeg decoder reports Header missing / invalid data",
    },
}
PREFIXES = ("Gen Exo Lev Num Deu Jos Jue Rut 1Sam 2Sam 1Rey 2Rey 1Cron 2Cron Esd Neh "
            "Est Job Sal Pro Ecl Can Isa Jer Lam Eze Dan Ose Joel Amos Abd Jon Miq Nah Hab "
            "Sof Hag Zac Mal Mat Mar Luc Juan Hec Rom 1Cor 2Cor Gal Efe Fil Col 1Tes 2Tes "
            "1Tim 2Tim Tito Fil Heb San 1Ped 2Ped 1Juan 2Juan 3Juan Jud Apo").split()


def tag(section):
    return f"scripture-spa-rv1909-audio-{section}-v1"


def names(section):
    return [f"{number:02}_{PREFIXES[number-1]}{chapter:03}.mp3"
            for number, count in enumerate(CHAPTER_COUNTS, 1)
            if (number <= 39) == (section == "ot")
            for chapter in range(1, count + 1)]


def identity(name):
    match = re.fullmatch(r"([0-9]{2})_([A-Za-z0-9]+)([0-9]{3})\.mp3", name)
    require(match is not None, "invalid source filename")
    number, chapter = int(match[1]), int(match[3])
    require(1 <= number <= 66 and 1 <= chapter <= CHAPTER_COUNTS[number-1]
            and name == f"{number:02}_{PREFIXES[number-1]}{chapter:03}.mp3",
            "source chapter identity mismatch")
    return {"book": number, "bookId": USFM_IDS[SOURCE_IDS[number-1]], "chapter": chapter}


def load_index():
    index = json.loads((ROOT / "editions/spa-rv1909-audio-index.json").read_text())
    for section in SECTIONS:
        spec = index[section]
        require(spec["url"] ==
                f"https://www.publicdomainaudiobibles.com/content/mp3/RVA1909/RVA1909_{section.upper()}.zip",
                "unexpected source host")
        require([e["name"] for e in spec["entries"]] == names(section), "source index coverage mismatch")
        require(len(spec["entries"]) == COUNTS[section], "invalid chapter count")
        for entry in spec["entries"]:
            known = KNOWN_UNAVAILABLE.get(entry["name"])
            if known:
                require(entry["bytes"] == known["sourceBytes"] and entry["crc32"] == known["sourceCrc32"],
                        "known corrupt source identity changed; review before publication")
    return index


def verify_archive(path, spec):
    require(path.stat().st_size == spec["bytes"], "archive size mismatch")
    with zipfile.ZipFile(path) as source:
        entries = source.infolist()
        actual = [(e.filename, e.file_size, f"{e.CRC:08x}") for e in entries]
        expected = [(e["name"], e["bytes"], e["crc32"]) for e in spec["entries"]]
        require(actual == expected, "source archive entry inventory changed")


def unavailable(source, publisher_record):
    """Only exempt the exact independently diagnosed malformed source byte sequence."""
    known = KNOWN_UNAVAILABLE.get(publisher_record["name"])
    if known is None:
        return None
    require(publisher_record["bytes"] == known["sourceBytes"]
            and publisher_record["crc32"] == known["sourceCrc32"]
            and source.stat().st_size == known["sourceBytes"]
            and sha(source) == known["sourceSha256"],
            "known corrupt source identity changed; review before publication")
    return known.copy()


def convert(source, dest):
    before = probe(source)
    require(before["codec_name"] == "mp3", "source must be MP3")
    require(float(before["duration"]) > 0, "source duration missing")
    temp = dest.with_suffix(".partial.mp3")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-y",
                    "-i", str(source), "-map", "0:a:0", "-vn", "-ac", "1",
                    "-ar", "22050", "-c:a", "libmp3lame", "-b:a", "24k",
                    "-map_metadata", "-1", str(temp)], check=True)
    after = probe(temp)
    require(after["codec_name"] == "mp3" and after["channels"] == 1
            and int(after["sample_rate"]) == 22050 and int(after["bit_rate"]) == 24000,
            "wrong compressed MP3 format")
    require(abs(float(after["duration"]) - float(before["duration"])) < 0.15,
            f"converted duration changed: source={before['duration']}s output={after['duration']}s")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(temp),
                    "-f", "null", "-"], check=True)
    temp.replace(dest)
    return {"name": dest.name, "bytes": dest.stat().st_size, "sha256": sha(dest),
            "durationMs": round(float(after["duration"]) * 1000),
            "sourceSha256": sha(source), "sourceBytes": source.stat().st_size}


def chapter_descriptor(section, ident, record, skipped=None):
    if skipped is not None:
        require(record is None, "unavailable chapter must not have an audio asset")
        return {**ident, "audio": None, "timing": None,
                "unavailableReason": skipped["unavailableReason"],
                "sourceSha256": skipped["sourceSha256"],
                "sourceBytes": skipped["sourceBytes"],
                "sourceCrc32": skipped["sourceCrc32"]}
    return {**ident,
            "audio": {"url": f"https://github.com/{REPO}/releases/download/{tag(section)}/{record['name']}",
                      "sha256": record["sha256"], "bytes": record["bytes"],
                      "durationMs": record["durationMs"],
                      "sourceSha256": record["sourceSha256"],
                      "sourceBytes": record["sourceBytes"]},
            "timing": None}


def build(section, spec, work):
    archive = work / f"{section}.zip"
    if not archive.exists():
        temp = archive.with_suffix(".part")
        subprocess.run(["curl", "--fail", "--location", "--proto", "=https",
                        "--retry", "5", "--connect-timeout", "30", "--max-time", "3600",
                        "--max-filesize", str(spec["bytes"]), "--output", str(temp),
                        spec["url"]], check=True)
        temp.replace(archive)
    verify_archive(archive, spec)
    archive_hash = sha(archive)
    dest = work / section
    temp = work / f"{section}-source"
    dest.mkdir(parents=True, exist_ok=True)
    temp.mkdir(parents=True, exist_ok=True)
    # Strict exact names from the independently pinned central directory avoid zip traversal.
    with zipfile.ZipFile(archive) as source:
        for record in spec["entries"]:
            name = record["name"]
            ident = identity(name)
            with source.open(name) as inp, (temp / name).open("wb") as out:
                shutil.copyfileobj(inp, out)
            require((temp / name).stat().st_size == record["bytes"], "extracted size mismatch")

    def one(record):
        name = record["name"]
        ident = identity(name)
        out = dest / f"spa-rv1909_{ident['book']:02}_{ident['chapter']:03}.mp3"
        source_path = temp / name
        skipped = unavailable(source_path, record)
        if skipped:
            require(not out.exists(), "stale output for known unavailable chapter")
            print(f"{section} unavailable {name}: {skipped['unavailableReason']} "
                  f"(source SHA256 {skipped['sourceSha256']})", flush=True)
            return ident, None, skipped
        try:
            converted = convert(source_path, out)
        except (ValueError, subprocess.CalledProcessError) as error:
            raise RuntimeError(f"{section} chapter {name} failed strict conversion: {error}") from error
        return ident, converted, None

    records, chapters = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 2)) as pool:
        for i, (ident, record, skipped) in enumerate(pool.map(one, spec["entries"]), 1):
            chapters.append(chapter_descriptor(section, ident, record, skipped))
            if record is not None:
                records.append(record)
            if i % 50 == 0 or i == len(spec["entries"]):
                print(section, "processed", i, "recordings validated", len(records), flush=True)
    expected_missing = {name for name in names(section) if name in KNOWN_UNAVAILABLE}
    actual_missing = {names(section)[i] for i, row in enumerate(chapters) if row["audio"] is None}
    require(len(chapters) == COUNTS[section] and actual_missing == expected_missing
            and len(records) + len(actual_missing) == COUNTS[section], "wrong converted chapter coverage")
    manifest = {"schemaVersion": 1, "edition": "spa-rv1909", "language": "es", "part": section,
                "narration": {"mode": "recorded", "kind": "synthetic-tts", "quality": "not-human-reviewed",
                              "sourceUrl": PRODUCER, "license": "Public Domain", "licenseUrl": PRODUCER,
                              "legalUrl": LEGAL, "sourceArchive": spec["url"],
                              "sourceSha256": archive_hash, "encoding": ENCODING,
                              "alignment": "chapter-only; exact verse matching not verified",
                              "sourceYear": 2017,
                              "availableChapterCount": len(records),
                              "totalChapterCount": COUNTS[section],
                              "coverage": "partial" if actual_missing else "complete",
                              "unavailableFallback": "device-tts"},
                "chapters": chapters}
    records.append(put(dest, "chapters.json", json_bytes(manifest)))
    require(set(p.name for p in dest.iterdir()) == {r["name"] for r in records}, "unexpected output")
    print(section, "manifest", records[-1], flush=True)
    return records


def draft(section):
    current = tag(section)
    marker = "Managed by tools/scripture_audio.py; edition spa-rv1909; schema 1."
    found = [r for r in pages(BASE + "/releases") if r["tag_name"] == current]
    require(len(found) <= 1, "duplicate release tag")
    if found:
        require(marker in (found[0].get("body") or ""), "unrelated release")
        return found[0]
    part = "Old Testament" if section == "ot" else "New Testament"
    missing = [name for name in names(section) if name in KNOWN_UNAVAILABLE]
    coverage = (f"{COUNTS[section] - len(missing)}/{COUNTS[section]} chapters available; "
                + ("Unavailable corrupt source chapters: " + ", ".join(missing)
                   + ". Use licensed text/device TTS. " if missing else ""))
    return api("POST", BASE + "/releases", {
        "tag_name": current, "target_commitish": os.environ["GITHUB_SHA"],
        "name": f"Reina-Valera 1909 — {part} (synthetic MP3 v1)",
        "body": (coverage + "Historical synthetic male TTS released into the public domain in 2017 "
                 f"by the producer; {ENCODING}. Transcoded, not quality-enhanced. "
                 f"Source and express commercial permission: {PRODUCER}\nDisclaimer: {LEGAL}\n"
                 "Chapter-level correspondence only. No verified verse timings.\n\n" + marker),
        "draft": True, "prerelease": False})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    index = load_index()
    results = {s: build(s, index[s], args.work) for s in SECTIONS}
    if not args.publish:
        return
    require(os.environ.get("GITHUB_REPOSITORY") == REPO, "wrong target repository")
    require(os.environ.get("GITHUB_REF") == "refs/heads/main", "publication only from main")
    releases = {s: draft(s) for s in SECTIONS}
    for section in SECTIONS:
        upload_all(section, releases[section], results[section], args.work)
    for section, release in releases.items():
        if release["draft"]:
            api("PATCH", BASE + f"/releases/{release['id']}", {"draft": False, "make_latest": "false"})
        print("Verified published release", tag(section), flush=True)


if __name__ == "__main__":
    main()
