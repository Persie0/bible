#!/usr/bin/env python3
"""Public-domain Portuguese BPM chapter audio, separate from the October text."""
import argparse
from array import array
import concurrent.futures
import http.client
import json
import math
import os
from pathlib import Path
import re
import subprocess
import ssl
import time
import urllib.error
import tempfile
import zipfile

from scripture_text import ROOT, REPO, SECTIONS, COUNTS, SOURCE_IDS, USFM_IDS, CHAPTER_COUNTS
from scripture_text import require, json_bytes, put
from publish import api, pages, upload_all, BASE, sha, probe

EDITION = "por-bpm-20261008"
AUDIO_EDITION = "por-bpm-20261107"
PRODUCER = "https://www.publicdomainaudiobibles.com/PORBSL.html"
SOURCE_BASE = "https://www.publicdomainaudiobibles.com/content/mp3/PORBSL/"
SOURCES = {"ot": ("Antigo_Testamento_porbsl.zip", 1260297880, '"4b1e9e98-65fb7e374cb00"'),
           "nt": ("Novo_Testamento_porbsl.zip", 379999469, '"16a654ed-65fb7d9ccde80"')}
INDEX_SHA = "5ee0921c98b85e15a5040b60bc8f065883ee96452f02b249cf6694c00fb4bd12"
RATE = 22050
MAX_PCM = RATE * 2 * 60 * 45
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-xerror", "-threads", "1"]
ENCODING = "MP3 mono 22050 Hz 24 kbps CBR"
PREFIXES = ['GÊN', 'EXO', 'LEV', 'NUM', 'DEU', 'JOS', 'JUI', 'RUT', '1SM', '2SM', '1RS', '2RS', '1CR', '2CR', 'ESD', 'NEE', 'EST', 'JÓ', 'SAL', 'PRO', 'ECL', 'CAN', 'ISA', 'JER', 'LAM', 'EZE', 'DAN', 'OSE', 'JOE', 'AMO', 'OBA', 'JON', 'MIQ', 'NAU', 'HAB', 'SOF', 'AGE', 'ZAC', 'MAL', 'MAT', 'MAR', 'LUC', 'JOÃ', 'ATO', 'ROM', '1CO', '2CO', 'GAL', 'EFÉ ', 'FIL', 'COL', '1TE', '2TE', '1TI', '2TI', 'TIT', 'FLM', 'HEB', 'TIA', '1PE', '2PE', '1JO', '2JO', '3JO', 'JUD', 'APO']  # reviewed source abbreviations in canonical book order


def tag(section):
    return f"scripture-{AUDIO_EDITION}-audio-{section}-v1"


def identity(name):
    m = re.fullmatch(r"porbrbsl_([0-9]{3})_([^_/\\]+)_([0-9]{2,3})\.mp3", name)
    require(m is not None, "invalid source filename")
    source_number, chapter = int(m[1]), int(m[3])
    number = source_number - (1 if source_number <= 40 else 30)
    require(1 <= number <= 66 and source_number == (number+1 if number <= 39 else number+30)
            and 1 <= chapter <= CHAPTER_COUNTS[number-1], "invalid canonical source identity")
    require(m[2] == PREFIXES[number-1] and m[3] == (f"{chapter:03}" if number==19 else f"{chapter:02}"), "source abbreviation or chapter format changed")
    return {"book": number, "bookId": USFM_IDS[SOURCE_IDS[number-1]], "chapter": chapter}


def load_index():
    import hashlib
    raw = (ROOT / "editions" / f"{AUDIO_EDITION}-audio-index.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == INDEX_SHA, "unreviewed publisher inventory")
    index = json.loads(raw)
    require(set(index) == set(SECTIONS), "unexpected source sections")
    for section in SECTIONS:
        spec = index[section]
        name, size, etag = SOURCES[section]
        require((spec["url"], spec["bytes"], spec["etag"]) == (SOURCE_BASE+name, size, etag), "source pin changed")
        ids = [(identity(r["name"])["book"], identity(r["name"])["chapter"]) for r in spec["entries"]]
        expected = {(n,c) for n,count in enumerate(CHAPTER_COUNTS,1) if (n<=39)==(section=="ot")
                    for c in range(1,count+1)}
        require(len(ids)==len(expected)==COUNTS[section] and set(ids)==expected, "source chapter inventory changed")
        require(all(0 < r["bytes"] < 20*1024*1024 and 0 < r["compressedBytes"] < size
                    and 0 <= r["offset"] < size and r["method"] == 8
                    and re.fullmatch(r"[a-f0-9]{8}", r["crc32"]) for r in spec["entries"]), "invalid source index member")
    return index


def verify_archive(path, spec):
    require(path.stat().st_size == spec["bytes"], "archive length changed")
    with zipfile.ZipFile(path) as source:
        actual = [{"name": i.filename, "bytes": i.file_size, "compressedBytes": i.compress_size,
                   "crc32": f"{i.CRC:08x}", "offset": i.header_offset, "method": i.compress_type}
                  for i in source.infolist()]
        require(actual == spec["entries"] and all(not i.is_dir() and not i.flag_bits & 1 for i in source.infolist()),
                "source archive inventory changed")


def decoded(path, pcm):
    subprocess.run(FFMPEG + ["-y", "-i", str(path), "-map", "0:a:0", "-vn", "-sn", "-dn",
                    "-ac", "1", "-ar", str(RATE), "-acodec", "pcm_s16le", "-f", "s16le", str(pcm)],
                   check=True, timeout=600)
    length = pcm.stat().st_size
    require(0 < length <= MAX_PCM and length % 2 == 0, "invalid decoded sample count")
    return length // 2


def transport_padding(samples):
    require(type(samples) is int and samples > 0, "invalid sample count")
    # MPEG-2 LAME delay/decoder skip can consume more than the final frame can
    # express for final remainders 1..46. Append only the necessary zero tail.
    remainder = samples % 576
    return 47-remainder if 0 < remainder < 47 else 0


def waveform(a, b, samples):
    xx = yy = xy = 0
    remain = samples*2
    with a.open("rb") as left, b.open("rb") as right:
        while remain:
            x = left.read(min(131072, remain)); y = right.read(len(x))
            require(x and len(y)==len(x), "decoded waveform truncated")
            remain -= len(x)
            ax, ay = array("h",x), array("h",y)
            for u,v in zip(ax[::16],ay[::16]):
                xx += u*u; yy += v*v; xy += u*v
    require(xx>0 and yy>0, "silent narration")
    corr = xy/math.sqrt(xx*yy)
    require(corr>=0.80, f"waveform quality/alignment failed: {corr:.3f}")
    return round(corr,6)


def convert(source, dest):
    before = probe(source)
    require(before["codec_name"]=="mp3" and float(before["duration"])>0
            and float(before["duration"])<=45*60, "invalid source MP3 duration")
    with tempfile.TemporaryDirectory(prefix="bpm-pcm-",dir=dest.parent) as tmp:
        tmp=Path(tmp); pcm=tmp/"source.pcm"; check=tmp/"decoded.pcm"; encoded=tmp/"encoded.mp3"
        samples=decoded(source,pcm)
        padding=transport_padding(samples)
        if padding:
            with pcm.open("ab") as f: f.write(b"\0"*(padding*2))
        subprocess.run(FFMPEG+["-y","-f","s16le","-ar",str(RATE),"-ac","1","-i",str(pcm),
                        "-map_metadata","-1","-c:a","libmp3lame","-b:a","24k","-write_xing","1",
                        "-id3v2_version","0","-write_id3v1","0",str(encoded)],check=True,timeout=600)
        after=probe(encoded)
        require(after["codec_name"]=="mp3" and after["channels"]==1 and int(after["sample_rate"])==RATE
                and int(after["bit_rate"])==24000, "invalid compressed MP3 profile")
        require(decoded(encoded,check)==samples+padding, "gapless decoded length mismatch")
        corr=waveform(pcm,check,samples)
        encoded.replace(dest)
    return {"name":dest.name,"bytes":dest.stat().st_size,"sha256":sha(dest),
            "durationMs":round((samples+padding)*1000/RATE),"sourceSha256":sha(source),
            "sourceBytes":source.stat().st_size,"sourceSamples":samples,
            "terminalEncoderPaddingSamples":padding,"decodedSamples":samples+padding,
            "alignedPcmCorrelation":corr}


def build(section, spec, work):
    archive=work/f"{section}.zip"
    if not archive.exists():
        part=archive.with_suffix(".part")
        subprocess.run(["curl","--fail","--location","--proto","=https","--retry","5",
                        "--connect-timeout","30","--max-time","3600","--max-filesize",str(spec["bytes"]),
                        "-H","If-Match: "+spec["etag"],"--output",str(part),spec["url"]],check=True)
        part.replace(archive)
    verify_archive(archive,spec)
    archive_hash=sha(archive)
    dest=work/section
    dest.mkdir(parents=True,exist_ok=True)
    records,chapters=[],[]
    # Preserve exact validated source ZIP member bytes; extract only one per worker.
    # An unexpected corruption/transient failure aborts publication rather than
    # claiming coverage or fabricating a recording.
    def one(member):
        name=member["name"]; ident=identity(name)
        out=dest/f"{AUDIO_EDITION}_{ident['book']:02}_{ident['chapter']:03}.mp3"
        with tempfile.TemporaryDirectory(prefix="bpm-source-",dir=work) as tmp:
            src=Path(tmp)/name
            with zipfile.ZipFile(archive) as z:
                raw=z.read(name)  # verifies member CRC32
            require(len(raw)==member["bytes"],"source member length changed")
            src.write_bytes(raw)
            rec=convert(src,out)
        audio={k:v for k,v in rec.items() if k!="name"}
        audio.update({"url":f"https://github.com/{REPO}/releases/download/{tag(section)}/{out.name}",
                      "sourceName":name,"sourceCrc32":member["crc32"]})
        return rec,{**ident,"audio":audio,"timing":None}
    ordered=sorted(spec["entries"],key=lambda r:(identity(r["name"])["book"],identity(r["name"])["chapter"]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,os.cpu_count() or 2)) as pool:
        for i,(rec,chapter) in enumerate(pool.map(one,ordered),1):
            records.append(rec);chapters.append(chapter)
            if i%50==0 or i==len(ordered): print(section,"validated",i,flush=True)
    require(len(chapters)==len(records)==COUNTS[section],"incomplete recorded chapter coverage")
    manifest={"schemaVersion":1,"edition":EDITION,"language":"pt-BR","part":section,
              "narration":{"mode":"recorded","kind":"publisher-chapter-recording","quality":"not-human-reviewed",
                           "audioEdition":AUDIO_EDITION,"sourceUrl":PRODUCER,"license":"Public Domain",
                           "licenseUrl":PRODUCER,"sourceArchive":spec["url"],"sourceArchiveBytes":spec["bytes"],
                           "sourceArchiveETag":spec["etag"],"sourceSha256":archive_hash,"sourceIndexSha256":INDEX_SHA,
                           "sourceArchiveDate":"2026-11-07","textEditionDate":"2026-10-08",
                           "encoding":ENCODING,"alignment":"chapter-only; exact wording and verse timings not verified",
                           "speaker":"not identified by publisher","availableChapterCount":len(records),
                           "totalChapterCount":COUNTS[section],"coverage":"complete","unavailableFallback":"device-tts"},
              "chapters":chapters}
    records.append(put(dest,"chapters.json",json_bytes(manifest)))
    require(set(p.name for p in dest.iterdir())=={r["name"] for r in records},"unexpected output")
    print(section,"manifest",records[-1],flush=True)
    return records


def draft(section):
    marker=f"Managed by tools/scripture_bpm_audio.py; edition {AUDIO_EDITION}; schema 1."
    found=[r for r in pages(BASE+"/releases") if r["tag_name"]==tag(section)]
    require(len(found)<=1,"duplicate release tag")
    if found:
        require(marker in (found[0].get("body") or ""),"unrelated release")
        return found[0]
    part="Old Testament" if section=="ot" else "New Testament"
    return api("POST",BASE+"/releases",{"tag_name":tag(section),"target_commitish":os.environ["GITHUB_SHA"],
               "name":f"Bíblia Portuguesa Mundial — {part} (chapter audio v1)",
               "body":f"{COUNTS[section]} Portuguese public-domain chapter recordings; {ENCODING}, lossy transcoding. "
                      f"Original source and audio permission: {PRODUCER}\n"
                      "Publisher archives dated November 7 2026; separate October 8 draft text. "
                      "Chapter-level correspondence only. No verified spoken-text identity or verse timings.\n\n"+marker,
               "draft":True,"prerelease":False})



# A lost HTTP response may mean GitHub already accepted an asset. Retry the
# whole existing reconciler, never the ambiguous POST itself.
UPLOAD_PASSES = 4
TRANSPORT_ERRORS = (ConnectionError, TimeoutError, http.client.RemoteDisconnected,
                    http.client.IncompleteRead, ssl.SSLEOFError)


def retryable_transport(error):
    # HTTPError is a URLError subclass; an HTTP status or TLS certificate
    # failure is not an ambiguous transport interruption.
    return (isinstance(error, TRANSPORT_ERRORS)
            or (isinstance(error, urllib.error.URLError)
                and not isinstance(error, urllib.error.HTTPError)
                and isinstance(error.reason, TRANSPORT_ERRORS)))


def upload_reconciled(section, release, records, work):
    release_id = release["id"]
    marker = f"Managed by tools/scripture_bpm_audio.py; edition {AUDIO_EDITION}; schema 1."
    current = release
    for attempt in range(UPLOAD_PASSES):
        try:
            if attempt:
                # The draft may have become public while that response was
                # missing. Recheck the same ID/tag, rather than creating a
                # replacement release or using stale draft permissions.
                current = api("GET", BASE+f"/releases/{release_id}")
                require(current.get("id") == release_id
                        and current.get("tag_name") == tag(section)
                        and marker in (current.get("body") or "")
                        and current.get("upload_url") == release["upload_url"]
                        and isinstance(current.get("draft"), bool),
                        "release identity changed during upload recovery")
            upload_all(section, current, records, work)
            return current
        except (ConnectionError, TimeoutError, http.client.IncompleteRead,
                ssl.SSLEOFError, urllib.error.URLError) as error:
            if not retryable_transport(error) or attempt + 1 == UPLOAD_PASSES:
                raise
            delay = 2 ** (attempt + 1)
            # Do not log request URLs or response data; upload URLs may include
            # sensitive transient state. The original reconciler relists all
            # assets and only accepts exact uploaded digests/lengths.
            print(section, "upload transport interrupted:", type(error).__name__,
                  f"reconciling draft again in {delay}s", flush=True)
            time.sleep(delay)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--publish",action="store_true")
    args=parser.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    index=load_index()
    results={s:build(s,index[s],args.work) for s in SECTIONS}
    if not args.publish:return
    require(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")=="refs/heads/main",
            "publication only from intended main")
    releases={s:draft(s) for s in SECTIONS}
    for section in SECTIONS:releases[section]=upload_reconciled(section,releases[section],results[section],args.work)
    for section,release in releases.items():
        if release["draft"]:
            result=api("PATCH",BASE+f"/releases/{release['id']}",{"draft":False,"make_latest":"false"})
            require(result.get("draft") is False and result.get("tag_name")==tag(section),"publication not confirmed")
        print("Verified published release",tag(section),flush=True)


if __name__=="__main__":main()
