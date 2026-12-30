#!/usr/bin/env python3
"""Build a deterministic offline dictionary from exact verified Scripture release assets."""
import argparse
import gzip
import json
from pathlib import Path
from scripture_text import REPO, SECTIONS, COUNTS, require, sha, json_bytes, tag, load_spec, put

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
    parser.add_argument("--edition",required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(bundle(args.edition,args.work,args.output),ensure_ascii=False))
