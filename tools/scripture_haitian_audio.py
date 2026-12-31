#!/usr/bin/env python3
"""Licensed Haitian Bib Sen An chapter recordings, separate from immutable text."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from scripture_text import ROOT, REPO, SECTIONS, COUNTS, SOURCE_IDS, USFM_IDS, CHAPTER_COUNTS
from scripture_text import require, json_bytes, put
from scripture_bpm_audio import convert, ENCODING
from publish import api, pages, upload_reconciled, refresh_managed_release, BASE, sha

EDITION = "hat-bsa2023-20261229"
AUDIO_EDITION = "hat-bsa2023-audio20261229"
SOURCE_URL = "https://ebible.org/hatbsa/mp3/hatbsa_mp3.zip"
SOURCE_BYTES = 1601172485
SOURCE_ETAG = '"6b335061-5f6ff405"'
SOURCE_SHA = "12f1cbb86b1d3ffda163a007256b0738e73e4f5b135e9c875409de66fe8fc9cd"
SOURCE_NOTICE = "https://ebible.org/hatbsa/copyright.htm"
RECORDING_LICENSE_URL = "https://open.bible/bibles/haitian-creole-bible"
RECORDING_LICENSE_DEED = "https://creativecommons.org/licenses/by-sa/4.0/"
RECORDING_COPYRIGHT = "Copyright © ℗ 2017–2024 Ron Smith"
ATTRIBUTION = "Bib Sen An Haitian Creole Bible, recording copyright held by Ron Smith; original text translated by Ron Smith, contributor Felix Nixon. Original recording and copyright notice at " + RECORDING_LICENSE_URL
FORMAT_NOTICE = ("Chapter recordings redistributed under CC BY-SA 4.0, transcoded lossy to 24 kbps CBR "
                 "mono 22.05 kHz MP3; three reviewed source filename defects mapped to canonical chapter IDs. "
                 "No spoken wording intentionally changed. No endorsement implied. Chapter-level audio only; "
                 "exact spoken text revision, verbatim correspondence and verse/word timing not verified.")
INDEX_SHA = "4ae0ec4c6e32dd60730bd18e84bea56c1df9b8ace471a6cf93ff58032a6ffed8"
NOTICE_SHA = "0c36b90041df7c84b402b8ee2be6404a168490a653cd8da644c466960e4ce7c1"
CENTRAL_SHA = "d97813da5d21b2b904ebaf34697fa988bfa5b69954cc301f284a24d5a9b1185d"
TEXT_MANIFESTS = {"ot":"6cd776aa95391725d0b85dcfe315b5fd4344ff3cc0a2f72dff7c22e5e0fefd25",
                  "nt":"44d8bdf070ef8268cf3a7bd918447aaa143dc4a8f8268e77083db10ddfa5b07f"}
ANCILLARY = {"copr.htm","dejavuserif.css","index.php","keys.asc","prophero.css"}
PREFIXES = ['JEN','EGZ','LEV','NON','DET','JOS','JDG','RTH','I_SAM','II_SAM','I_WA','II_WA',
            'I_KWO','II_KWO','ESD','NÉH','EST','JOB','SOM','PWO','ECC','KAN','ÉS','JÉR',
            'LAM','EZK','DAN','OSÉ','JOL','AMO','ABD','JON','MIC','NAM','HAB','SOP','AGG',
            'ZAC','MAL','MT','MC','LUC','JN','TRV','WMN','I_KOR','II_KOR','GAL','EFZ','FIL',
            'KOL','I_TSL','II_TSL','I_TIM','II_TIM','TIT','PHM','EBR','JAC','I_PIR','II_PIR',
            'I_JN','II_JN','III_JN','JUD','REV']
EXCEPTIONS = {(13,20):"13020I_KWO_20.mp3",(17,2):"17001_EST_2.mp3",(33,7):"33006_MIC_7.mp3"}
MARKER = f"Managed by tools/scripture_haitian_audio.py; edition {AUDIO_EDITION}; schema 1."
TRIGGER_PATH = Path(".github/release-triggers/hat-bsa2023-audio20261229.json")


def expected_trigger():
    return {"schemaVersion":1,"action":"publish","audioEdition":AUDIO_EDITION,"textEdition":EDITION,
            "sourceArchiveSha256":SOURCE_SHA,"textManifestSha256":TEXT_MANIFESTS.copy()}


def validate_publish_event(trigger):
    event=os.environ.get("GITHUB_EVENT_NAME")
    if event=="workflow_dispatch":
        require(trigger is None,"manual publication must not use a push trigger")
        return
    require(event=="push" and trigger is not None, "publication requires explicit dispatch or push trigger")
    expected=ROOT/TRIGGER_PATH
    require(trigger.resolve()==expected.resolve() and expected.is_file() and not expected.is_symlink(),
            "publication trigger path differs")
    expected_bytes=(json.dumps(expected_trigger(),indent=2)+"\n").encode("utf-8")
    require(expected.read_bytes()==expected_bytes,"publication trigger content differs")


def encoder_profile():
    # The Ubuntu runner's FFmpeg build may differ from the locally verified
    # Debian build. Preserve actual runtime provenance in each manifest; exact
    # asset identity still governs all public/draft reconciliation.
    result=subprocess.run(["ffmpeg","-version"],capture_output=True,text=True,check=True,timeout=10).stdout.splitlines()
    require(bool(result) and result[0].startswith("ffmpeg version "), "invalid encoder runtime metadata")
    return {"version":result[0].split(" Copyright",1)[0],
            "codecLibraries":[line.strip() for line in result if line.startswith(("libavcodec ","libavformat ","libavutil ","libswresample "))]}


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def tag(section):
    return f"scripture-{AUDIO_EDITION}-audio-{section}-v1"


def identity(name):
    m = re.fullmatch(r"([0-9]{2})([0-9]{3})_?([^/\\]+)_([1-9][0-9]*)\.mp3", name)
    require(m is not None, "invalid source filename")
    book, chapter = int(m[1]), int(m[4])
    require(1 <= book <= 66 and 1 <= chapter <= CHAPTER_COUNTS[book-1], "invalid canonical source identity")
    expected = EXCEPTIONS.get((book,chapter), f"{book:02}{chapter:03}_{PREFIXES[book-1]}_{chapter}.mp3")
    require(name == expected, "source filename or reviewed exception changed")
    return {"book":book, "bookId":USFM_IDS[SOURCE_IDS[book-1]], "chapter":chapter}


def load_index():
    raw = (ROOT / "editions" / f"{AUDIO_EDITION}-index.json").read_bytes()
    require(hash_bytes(raw)==INDEX_SHA,"unreviewed publisher audio inventory")
    records=json.loads(raw)
    expected=[(book,c) for book,last in enumerate(CHAPTER_COUNTS,1) for c in range(1,last+1)]
    require(len(records)==1189 and [(r["book"],r["chapter"]) for r in records]==expected,
            "source chapter inventory changed")
    names=set()
    for r in records:
        name=r["sourceName"]
        require(name not in names and identity(name)=={k:r[k] for k in ("book","bookId","chapter")},
                "source chapter name changed or duplicated")
        names.add(name)
        require(0<r["sourceBytes"]<20*1024*1024 and 0<r["zipCompressedBytes"]<SOURCE_BYTES
                and 0<=r["zipLocalHeaderOffset"]<SOURCE_BYTES and re.fullmatch(r"[a-f0-9]{8}",r["crc32"]),
                "invalid source member metadata")
    return records


def verify_inventory(path, records):
    with zipfile.ZipFile(path) as source:
        entries=source.infolist()
        actual={i.filename:i for i in entries}
        expected={r["sourceName"] for r in records}
        require(len(actual)==len(entries) and len(expected)==len(records)
                and set(actual)==expected|ANCILLARY and not expected&ANCILLARY,
                "source archive inventory changed")
        require(all(not i.is_dir() and not i.flag_bits & 1 and i.compress_type in (0,8)
                    for i in entries),"invalid or encrypted source archive member")
        for r in records:
            i=actual[r["sourceName"]]
            require((i.file_size,i.compress_size,f"{i.CRC:08x}",i.header_offset)==
                    (r["sourceBytes"],r["zipCompressedBytes"],r["crc32"],r["zipLocalHeaderOffset"]),
                    "source archive member inventory changed")
        require(hash_bytes(source.read("copr.htm"))==NOTICE_SHA, "publisher archive copyright notice changed")


def verify_archive(path, records):
    require(path.stat().st_size==SOURCE_BYTES and sha(path)==SOURCE_SHA,"unreviewed audio archive revision")
    with path.open("rb") as f:
        f.seek(-102814,os.SEEK_END)
        require(hash_bytes(f.read())==CENTRAL_SHA,"audio archive central directory changed")
    verify_inventory(path,records)


def fetch_archive(path):
    if path.exists():return
    part=path.with_suffix(".part")
    subprocess.run(["curl","--fail","--location","--proto","=https","--retry","5",
                    "--connect-timeout","30","--max-time","3600","--max-filesize",str(SOURCE_BYTES),
                    "-H","If-Match: "+SOURCE_ETAG,"--output",str(part),SOURCE_URL],check=True)
    require(part.stat().st_size==SOURCE_BYTES and sha(part)==SOURCE_SHA,"downloaded wrong source revision")
    part.replace(path)


def chapter_descriptor(section, member, rec):
    audio={k:v for k,v in rec.items() if k!="name"}
    audio.update({"url":f"https://github.com/{REPO}/releases/download/{tag(section)}/{rec['name']}",
                  "sourceName":member["sourceName"],"sourceCrc32":member["crc32"],
                  "textEdition":EDITION})
    return {**{k:member[k] for k in ("book","bookId","chapter")},"audio":audio,"timing":None}


def manifest(section, chapters):
    require(len(chapters)==COUNTS[section], "incomplete audio manifest")
    return {"schemaVersion":1,"edition":EDITION,"language":"ht-HT","part":section,
            "narration":{"mode":"recorded","kind":"publisher-chapter-recording","quality":"not-human-reviewed",
                         "audioEdition":AUDIO_EDITION,"sourceUrl":RECORDING_LICENSE_URL,
                         "license":"CC-BY-SA-4.0","licenseUrl":RECORDING_LICENSE_DEED,
                         "publisherLicenseUrl":RECORDING_LICENSE_URL,"copyright":RECORDING_COPYRIGHT,
                         "attribution":ATTRIBUTION,"formatNotice":FORMAT_NOTICE,
                         "sourceArchive":SOURCE_URL,"sourceArchiveBytes":SOURCE_BYTES,
                         "sourceArchiveETag":SOURCE_ETAG,"sourceSha256":SOURCE_SHA,
                         "sourceIndexSha256":INDEX_SHA,"sourceNoticeUrl":SOURCE_NOTICE,
                         "sourceNoticeSha256":NOTICE_SHA,"sourceArchiveDate":"2026-12-29",
                         "textEditionDate":"2026-12-29","textManifestSha256":TEXT_MANIFESTS[section],
                         "textManifestUrl":f"https://github.com/{REPO}/releases/download/scripture-{EDITION}-text-{section}-v1/chapters.json",
                         "encoding":ENCODING,"encoderRuntime":encoder_profile(),"alignment":"chapter-only; exact spoken wording and verse timings not verified",
                         "speaker":"not identified by publisher","availableChapterCount":len(chapters),
                         "totalChapterCount":COUNTS[section],"coverage":"complete","unavailableFallback":"device-tts"},
            "chapters":chapters}


def build_section(section, records, archive, work, workers):
    dest=work/section
    dest.mkdir(parents=True,exist_ok=True)
    members=[r for r in records if (r["book"]<=39)==(section=="ot")]
    require(len(members)==COUNTS[section],"wrong source testament coverage")
    def one(member):
        name=member["sourceName"]
        out=dest/f"{AUDIO_EDITION}_{member['book']:02}_{member['chapter']:03}.mp3"
        with tempfile.TemporaryDirectory(prefix="hat-source-",dir=work) as tmp:
            src=Path(tmp)/"source.mp3"
            with zipfile.ZipFile(archive) as z:
                raw=z.read(name)  # member CRC32 checked by ZIP reader
            require(len(raw)==member["sourceBytes"],"source chapter length changed")
            src.write_bytes(raw)
            rec=convert(src,out)
        require(rec["sourceBytes"]==member["sourceBytes"],"source metadata changed")
        return rec,chapter_descriptor(section,member,rec)
    records,chapters=[],[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for i,(rec,chapter) in enumerate(pool.map(one,members),1):
            records.append(rec);chapters.append(chapter)
            if i%50==0 or i==len(members):print(section,"validated",i,flush=True)
    require(len(chapters)==len(records)==COUNTS[section],"incomplete recorded chapter coverage")
    records.append(put(dest,"chapters.json",json_bytes(manifest(section,chapters))))
    require(len(records)<1000 and set(p.name for p in dest.iterdir())=={r["name"] for r in records},
            "unexpected output or release asset limit exceeded")
    print(section,"manifest",records[-1],flush=True)
    return records


def managed_release(section, inventory):
    found=[r for r in inventory if r["tag_name"]==tag(section)]
    require(len(found)<=1,"duplicate release tag")
    if found:
        require(MARKER in (found[0].get("body") or ""),"unrelated release")
        return found[0]


def draft(section, inventory):
    found=managed_release(section,inventory)
    if found is not None:return found
    part="Old Testament" if section=="ot" else "New Testament"
    return api("POST",BASE+"/releases",{"tag_name":tag(section),"target_commitish":os.environ["GITHUB_SHA"],
               "name":f"Bib Sen An — {part} (chapter audio v1)",
               "body":(f"{COUNTS[section]} Haitian Creole chapter recordings; {RECORDING_COPYRIGHT}; CC BY-SA 4.0.\n"
                       f"{RECORDING_LICENSE_DEED}\n{RECORDING_LICENSE_URL}\n{ATTRIBUTION}\n"
                       f"Original audio archive: {SOURCE_URL}\n{FORMAT_NOTICE}\n\n"+MARKER),
               "draft":True,"prerelease":False})


def require_publication_context():
    require(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")=="refs/heads/main",
            "publication only from intended main")


def verify_public_text(inventory):
    # Existing immutable text editions must be public, with the exact app-facing manifest.
    for section in SECTIONS:
        text_tag=f"scripture-{EDITION}-text-{section}-v1"
        text_releases=[r for r in inventory if r["tag_name"]==text_tag]
        require(len(text_releases)==1 and text_releases[0].get("draft") is False,"matching text release not public")
        assets=pages(BASE+f"/releases/{text_releases[0]['id']}/assets")
        manifests=[r for r in assets if r.get("name")=="chapters.json"]
        require(len(manifests)==1 and manifests[0].get("state")=="uploaded"
                and manifests[0].get("digest")=="sha256:"+TEXT_MANIFESTS[section],
                "matching immutable text manifest differs")


def publish(work, results):
    require_publication_context()
    inventory=pages(BASE+"/releases")
    verify_public_text(inventory)
    for section in SECTIONS:
        managed_release(section,inventory)
    releases={s:draft(s,inventory) for s in SECTIONS}
    for section in SECTIONS:
        releases[section]=upload_reconciled(section,releases[section],results[section],work,
                                            expected_tag=tag(section),marker=MARKER)
    for section,release in releases.items():
        release=refresh_managed_release(release,tag(section),MARKER)
        if release["draft"]:
            result=api("PATCH",BASE+f"/releases/{release['id']}",{"draft":False,"make_latest":"false"})
            require(result.get("id")==release["id"] and result.get("draft") is False
                    and result.get("tag_name")==tag(section),"publication not confirmed")
        print("Verified published release",tag(section),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--workers",type=int,default=min(4,os.cpu_count() or 2))
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--trigger",type=Path,help="Exact push publication trigger")
    args=parser.parse_args()
    require(1<=args.workers<=4,"worker bound")
    require(args.publish or args.trigger is None,"trigger requires explicit publication")
    if args.publish:
        require_publication_context()
        validate_publish_event(args.trigger)
        verify_public_text(pages(BASE+"/releases"))
    args.work.mkdir(parents=True,exist_ok=True)
    archive=args.archive or args.work/"source.zip"
    if args.archive is None:fetch_archive(archive)
    records=load_index()
    verify_archive(archive,records)
    results={s:build_section(s,records,archive,args.work,args.workers) for s in SECTIONS}
    if args.publish:publish(args.work,results)


if __name__=="__main__":main()
