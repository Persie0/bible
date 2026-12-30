#!/usr/bin/env python3
"""Verify and convert the public-domain CrossWire TagAngBiblia 1.2 module.

Use the upstream SWORD 1.9.0 command-line API for raw and rendered extraction;
no native SWORD dependency is included in the app.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from scripture_text import ROOT, REPO, SECTIONS, COUNTS, SOURCE_IDS, CHAPTER_COUNTS
from scripture_text import require, sha, json_bytes, tag, put, parse_vpl, build, publish

EDITION="tgl-angbiblia1905-v1-2"
MODULE="TagAngBiblia"
BASE_NAME="modules/texts/ztext/tagangbiblia/"
MEMBERS={BASE_NAME+s+"."+ext for s in ("ot","nt") for ext in ("bzs","bzv","bzz")} | {"mods.d/tagangbiblia.conf"}
SOURCE_URL="https://www.crosswire.org/ftpmirror/pub/sword/packages/rawzip/TagAngBiblia.zip"
LICENSE_URL="https://www.crosswire.org/sword/copyright/ModInfoCopyright.jsp?modName=TagAngBiblia"
NAMES=("Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|I Samuel|II Samuel|"
       "I Kings|II Kings|I Chronicles|II Chronicles|Ezra|Nehemiah|Esther|Job|Psalms|Proverbs|"
       "Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|"
       "Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|"
       "Mark|Luke|John|Acts|Romans|I Corinthians|II Corinthians|Galatians|Ephesians|Philippians|"
       "Colossians|I Thessalonians|II Thessalonians|I Timothy|II Timothy|Titus|Philemon|Hebrews|"
       "James|I Peter|II Peter|I John|II John|III John|Jude|Revelation of John").split("|")
BOOKS=dict(zip(NAMES,SOURCE_IDS))
REFERENCE=re.compile(r"(.+) ([1-9][0-9]*):([1-9][0-9]*) (.*)")


def load_spec(edition=EDITION):
    require(edition==EDITION,"unreviewed SWORD edition")
    spec=json.loads((ROOT/"editions"/f"{edition}.json").read_text())
    require(spec["id"]==edition and spec["language"]=="tl-PH" and spec["license"]=="Public Domain"
            and spec["sourceModule"]==MODULE and spec["sourceModuleVersion"]=="1.2"
            and spec["sourceFormat"]=="crosswire-sword-ztext" and spec["sourceUrl"]==SOURCE_URL
            and spec["licenseUrl"]==LICENSE_URL,"unexpected module provenance")
    require(spec["sourceArchiveBytes"]==1489402 and len(spec["sourceMembers"])==len(MEMBERS)
            and {r["name"] for r in spec["sourceMembers"]}==MEMBERS,"unreviewed module inventory")
    for record in spec["sourceMembers"]:
        require(0<record["bytes"]<10_000_000 and re.fullmatch(r"[a-f0-9]{64}",record["sha256"]),
                "invalid module member pin")
    return spec


def unpack(archive,spec,directory):
    require(archive.stat().st_size==spec["sourceArchiveBytes"],"source ZIP length changed")
    raw=archive.read_bytes()
    require(sha(raw)==spec["sourceArchiveSha256"],"source ZIP changed")
    with zipfile.ZipFile(archive) as source:
        infos=source.infolist()
        require(len(infos)==len(MEMBERS) and {i.filename for i in infos}==MEMBERS,
                "unexpected/duplicate module members")
        for record in spec["sourceMembers"]:
            i=source.getinfo(record["name"])
            require(not i.is_dir() and not i.flag_bits&1 and i.file_size==record["bytes"],"wrong module member")
            data=source.read(i)
            require(sha(data)==record["sha256"],"module member changed")
            dest=directory/record["name"]
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
    conf=(directory/"mods.d/tagangbiblia.conf").read_text(encoding="utf-8")
    require(conf.startswith("[TagAngBiblia]\n") and all(s in conf.splitlines() for s in
            ("DistributionLicense=Public Domain","Encoding=UTF-8","Version=1.2","ModDrv=zText",
             "BlockType=BOOK","CompressType=ZIP","Lang=tl","TextSource=Typed from the Ang Biblia Tagalog by Richard & Dolores Long.")),
            "unexpected module configuration")


def tool_export(command, directory, record):
    env=os.environ.copy()
    env.update({"SWORD_PATH":str(directory.resolve()),"HOME":str(directory.resolve()),"LC_ALL":"C","LANG":"C"})
    result=subprocess.run(command,cwd=directory,env=env,capture_output=True,check=True,timeout=120)
    require(not result.stderr and len(result.stdout)==record["bytes"] and sha(result.stdout)==record["sha256"],
            "SWORD extraction differs from the verified official output")
    return result.stdout


def canonicalize(raw_imp, rendered_vpl, spec):
    """Match both upstream exports exactly, dropping only proven blank heading framing."""
    require(raw_imp.endswith(b"\n\n") and rendered_vpl.endswith(b"\n") and
            b"\r" not in raw_imp and b"\r" not in rendered_vpl and b"\0" not in raw_imp and b"\0" not in rendered_vpl,
            "unsupported export framing")
    lines=raw_imp.decode("utf-8").removesuffix("\n\n").split("\n")
    require(len(lines)%2==0,"multiline/invalid native entry")
    records=list(zip(lines[::2],lines[1::2]))
    rows=[]
    source_rows=[]
    expected_imp=[("$$$[ Module Heading ]",""),("$$$[ Testament 1 Heading ]","")]
    previous_book=None
    previous_chapter=None
    for line in rendered_vpl.decode("utf-8").removesuffix("\n").split("\n"):
        m=REFERENCE.fullmatch(line)
        require(m is not None,"invalid rendered source row")
        name,chapter,verse,text=m.groups()
        require(name in BOOKS and text and text.strip()==text and "<" not in text and ">" not in text
                and all(ord(c)>=32 and ord(c)!=127 for c in text),"unsupported text/markup")
        if name!=previous_book:
            if name=="Matthew":expected_imp.append(("$$$[ Testament 2 Heading ]",""))
            expected_imp.append(("$$$"+name+" 0:0",""))
            previous_book=name
            previous_chapter=None
        if chapter!=previous_chapter:
            expected_imp.append(("$$$"+f"{name} {chapter}:0",""))
            previous_chapter=chapter
        expected_imp.append(("$$$"+f"{name} {chapter}:{verse}",text))
        rows.append(f"{BOOKS[name]} {chapter}:{verse} {text}")
        source_rows.append([BOOKS[name],int(chapter),int(verse),text])
    require(records==expected_imp and len(records)-len(rows)==spec["sourceHeadingCount"],
            "native and rendered rows or blank heading inventory differ")
    canonical=("\n".join(rows)+"\n").encode("utf-8")
    require(len(canonical)==spec["sourceBytes"] and sha(canonical)==spec["sourceSha256"]
            and sha(json.dumps(source_rows,ensure_ascii=False,separators=(",",":")).encode())==spec["sourceRowSha256"],
            "derived source or row identity differs")
    chapters=parse_vpl(canonical,spec)
    require(len(chapters)==sum(CHAPTER_COUNTS),"incomplete canonical source")
    return canonical


def convert(archive,work,spec,imp_tool="mod2imp",vpl_tool="mod2vpl"):
    with tempfile.TemporaryDirectory(prefix="sword-") as temp:
        directory=Path(temp)/"module"
        unpack(archive,spec,directory)
        imp=tool_export([imp_tool,MODULE],directory,spec["officialRawExport"])
        vpl=tool_export([vpl_tool,MODULE,"1"],directory,spec["officialRenderedExport"])
        source=canonicalize(imp,vpl,spec)
        # Reuse the unchanged shared immutable chapter writer via an explicitly
        # internal, deterministic VPL ZIP. Its hash is distinct from the original
        # publisher archive and never represented as publisher provenance.
        derived=Path(temp)/"verified-derived.zip"
        entry=zipfile.ZipInfo(spec["sourceMember"],date_time=(1980,1,1,0,0,0))
        with zipfile.ZipFile(derived,"w",compression=zipfile.ZIP_STORED) as out:
            out.writestr(entry,source)
        internal_spec={**spec,"sourceArchiveSha256":sha(derived.read_bytes())}
        return build(internal_spec,derived,work)

def bundle(edition, work, output):
    spec = load_spec(edition)
    registry = {k: spec[k] for k in ("id", "language", "name", "license")}
    registry["manifests"] = []
    output.mkdir(parents=True, exist_ok=True)
    for section in SECTIONS:
        assets = work/section
        manifest_raw = (assets/"chapters.json").read_bytes()
        manifest = json.loads(manifest_raw)
        require(manifest["edition"]["id"] == edition and manifest["part"] == section,
                "unexpected manifest identity")
        require(manifest["edition"]["language"] == spec["language"] and
                len(manifest["chapters"]) == COUNTS[section], "wrong testament coverage")
        if "manifestSha256" in spec:
            require(sha(manifest_raw) == spec["manifestSha256"][section], "unreviewed manifest")
        url = f"https://github.com/{REPO}/releases/download/{tag(spec,section)}/"
        dictionary = {"chapters.json":manifest_raw.decode("utf-8")}
        for chapter in manifest["chapters"]:
            text = chapter["text"]
            name = text["url"].removeprefix(url)
            require(name == f"{edition}_{chapter['book']:02}_{chapter['chapter']:03}.json"
                    and text["url"] == url+name and name not in dictionary,
                    "unexpected chapter URL or duplicate")
            raw = (assets/name).read_bytes()
            require(len(raw) == text["bytes"] and sha(raw) == text["sha256"], "chapter changed")
            dictionary[name] = raw.decode("utf-8")
        require(set(p.name for p in assets.iterdir()) == set(dictionary), "extra or missing assets")
        packed = json.dumps(dictionary,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode("utf-8")
        compressed = gzip.compress(packed,mtime=0)
        require(gzip.decompress(compressed) == packed, "bundle failed round trip")
        name = f"{edition}-{section}.json.gz"
        record = put(output,name,compressed)
        registry["manifests"].append({"part":section,"url":url+"chapters.json",
                                      "sha256":sha(manifest_raw),"bytes":len(manifest_raw),
                                      "bundle":{"path":"scripture/"+name,"sha256":record["sha256"],"bytes":record["bytes"]}})
    put(output,f"{edition}-registry.json",json_bytes(registry))
    return registry


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--bundle",type=Path)
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--mod2imp",default="mod2imp")
    parser.add_argument("--mod2vpl",default="mod2vpl")
    args=parser.parse_args()
    spec=load_spec()
    args.work.mkdir(parents=True,exist_ok=True)
    archive=args.archive or args.work/"source.zip"
    if args.archive is None and not archive.exists():
        part=archive.with_suffix(".part")
        subprocess.run(["curl","--fail","--location","--proto","=https","--retry","4",
                        "--connect-timeout","20","--max-time","180","--max-filesize","10000000",
                        "--output",str(part),spec["sourceUrl"]],check=True)
        part.replace(archive)
    results=convert(archive,args.work,spec,args.mod2imp,args.mod2vpl)
    if args.bundle:print(json.dumps(bundle(EDITION,args.work,args.bundle),ensure_ascii=False))
    if args.publish:publish(spec,args.work,results)
