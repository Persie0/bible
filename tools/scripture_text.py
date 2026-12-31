#!/usr/bin/env python3
"""Build a versioned chapter JSON edition from a pinned, licensed VPL source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPO = "Persie0/bible"
SOURCE_IDS = (
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB "
    "PSA PRO ECC SOL ISA JER LAM EZE DAN HOS JOE AMO OBA JON MIC NAH HAB ZEP HAG "
    "ZEC MAL MAT MAR LUK JOH ACT ROM 1CO 2CO GAL EPH PHI COL 1TH 2TH 1TI 2TI TIT "
    "PHM HEB JAM 1PE 2PE 1JO 2JO 3JO JUD REV"
).split()
USFM_IDS = dict(zip(SOURCE_IDS, (
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB "
    "PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG "
    "ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT "
    "PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV"
).split()))
CHAPTER_COUNTS = (50,40,27,36,34,24,21,4,31,24,22,25,29,36,10,13,10,42,150,31,
                  12,8,66,52,5,48,12,14,3,9,1,4,7,3,3,3,2,14,4,
                  28,16,24,21,28,16,16,13,6,6,4,4,5,3,6,4,3,1,13,
                  5,5,3,5,1,1,1,22)
COUNTS = {"ot": 929, "nt": 260}
SECTIONS = tuple(COUNTS)
ROW = re.compile(r"([A-Z0-9]{3}) ([1-9][0-9]*):([1-9][0-9]*) (.*)")
BSB_BOOKS = (
    "Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|1 Samuel|2 Samuel|"
    "1 Kings|2 Kings|1 Chronicles|2 Chronicles|Ezra|Nehemiah|Esther|Job|Psalm|Proverbs|"
    "Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|"
    "Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|"
    "Mark|Luke|John|Acts|Romans|1 Corinthians|2 Corinthians|Galatians|Ephesians|Philippians|"
    "Colossians|1 Thessalonians|2 Thessalonians|1 Timothy|2 Timothy|Titus|Philemon|Hebrews|"
    "James|1 Peter|2 Peter|1 John|2 John|3 John|Jude|Revelation"
).split("|")
BSB_IDS = dict(zip(BSB_BOOKS, SOURCE_IDS))
BSB_ROW = re.compile(r"(.+) ([1-9][0-9]*):([1-9][0-9]*)\t([^\t]*)")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def tag(spec, section):
    return f"scripture-{spec['id']}-text-{section}-v1"


# Reviewed, edition-specific ShareAlike notice. Include it in both the
# manifest and each standalone chapter, without altering verse text.
SHAREALIKE_EDITION = "swh-neno2015-20250521"
CEBUANO_EDITION = "ceb-ulb2019-20200608"
CEBUANO_MAT23_IDS = tuple(range(1, 14)) + tuple(range(15, 40))
SHAREALIKE_METADATA = ("copyright", "attribution", "licenseDeed", "formatNotice", "publisher")

def sharealike_metadata(spec):
    if spec.get("id") == "sna-ocb2017-20250521":
        require(spec.get("license") == "CC-BY-SA-4.0" and
                spec.get("language") == "sn-ZW" and
                spec.get("name") == "Biblica® Bhaibheri Dzvene Rakasununguka MuChiShona Chanhasi 2017" and
                spec.get("sourceUrl") == "https://ebible.org/Scriptures/sna_vpl.zip" and
                spec.get("licenseUrl") == "https://ebible.org/details.php?id=sna" and
                spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/" and
                spec.get("copyright") == "Copyright © 2005, 2018 by Biblica, Inc." and
                spec.get("publisher") == "Biblica, Inc. / eBible.org" and
                spec.get("attribution") == "Biblica® Bhaibheri Dzvene Rakasununguka MuChiShona Chanhasi™ (Biblica® Open Shona Contemporary Bible™); translation by Biblica, Inc. Kopakodzero © 2005, 2018 ne Biblica, Inc. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible." and
                spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation or numbering changed. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. Publisher mark retained only in original-source identification; no images, audio or trademark rights are granted. No endorsement implied." and
                spec.get("contributor") == "Biblica, Inc." and
                spec.get("translator") == "Biblica, Inc." and
                spec.get("sourceSha256") == "556efeb40005cf766e4d8c096a4670456575fb00b4989c1b6bff312c4f8a3fc9" and
                spec.get("sourceArchiveSha256") == "1c9260c3bbf735fb654c6b870f55ad0021c5a2d3d74676a1a2afa6904e684ddd" and
                spec.get("sourceMember") == "sna_vpl.txt" and
                spec.get("sourceBytes") == 4254487 and
                spec.get("sourceArchiveBytes") == 4273719 and
                spec.get("expectedVerses") == 31103 and
                spec.get("blankVerses") == [] and
                spec.get("sourceNoticeSha256") == "0de224827c6d11cd7c1cfbbcf571b9529d04fcee4fcb2a52631a60f94c3043d9" and
                spec.get("sourceXmlSha256") == "fe2cc7640325c155a26bff1e428c474f7263c290c9fbbb4a8c32107c8d11fa21",
                "unreviewed Shona ShareAlike edition or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    if spec.get("license") != "CC-BY-SA-4.0":
        return {}
    if spec.get("id") == CEBUANO_EDITION:
        require(spec.get("language") == "ceb-PH" and
                spec.get("name") == "Balaan nga Bibliya" and
                spec.get("sourceUrl") == "https://ebible.org/Scriptures/cebulb_vpl.zip" and
                spec.get("licenseUrl") == "https://ebible.org/details.php?id=cebulb" and
                spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/" and
                spec.get("copyright") == "Copyright © 2019 Door43 World Missions Community" and
                spec.get("publisher") == "Door43 World Missions Community / eBible.org" and
                spec.get("attribution") == "Balaan nga Bibliya (Unlocked Literal Bible in the Cebuano language of the Republic of the Philippines); translation by Door43 World Missions Community (https://door43.org/). Contributors: Aida Espelita, Aira Amaran, Alma Mae Llorca, Amelina Emboc, Analine Tanog, Bernaly Mansiwagan, Carwelene Amper, Chally Lou Lacaran, Charity Guinita, Dan Bongcalas, Darryl Lasquite, Divine Grace Leparto, Elsie Lacubay, Ernilyn Balindong, Gem Lalaan, Helen Thundas, Jerome Resomadero, Jeryl Tumundog, Johnny Ray Lumawan, Loreto Socias Jr., Luthero Pulao Jr., Lymae Belle Ednalgan, Marilyn Lay-um, Mark Kevin Atab, Marth Anthony Atab, Miracle Marcojos, Molly, Noel Dalumatao, Rico Barrios, Ricky Mansabid, Romeo Lumasay, Roselle Lay-um, Steven Lubosan, Jeffrey, Johanna, Junette, Benny, and Racquel. Distributed by eBible.org." and
                spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation, editorial brackets or numbering changed. Verse 14 is absent from this edition (Matthew 23). All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. No images, audio or trademark rights are granted. No endorsement implied." and
                spec.get("contributor") == "Aida Espelita, Aira Amaran, Alma Mae Llorca, Amelina Emboc, Analine Tanog, Bernaly Mansiwagan, Carwelene Amper, Chally Lou Lacaran, Charity Guinita, Dan Bongcalas, Darryl Lasquite, Divine Grace Leparto, Elsie Lacubay, Ernilyn Balindong, Gem Lalaan, Helen Thundas, Jerome Resomadero, Jeryl Tumundog, Johnny Ray Lumawan, Loreto Socias Jr., Luthero Pulao Jr., Lymae Belle Ednalgan, Marilyn Lay-um, Mark Kevin Atab, Marth Anthony Atab, Miracle Marcojos, Molly, Noel Dalumatao, Rico Barrios, Ricky Mansabid, Romeo Lumasay, Roselle Lay-um, Steven Lubosan, Jeffrey, Johanna, Junette, Benny, and Racquel",
                "unreviewed Cebuano ShareAlike edition or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    if spec.get("id") == "mal-satyavedapustakam2015-20250512":
        require(spec.get("language") == "ml-IN" and
                spec.get("name") == "മലയാളം സത്യവേദപുസ്തകം 1910 - പരിഷ്കരിച്ച പതിപ്പ്, സമകാലിക ലിപിയിൽ" and
                spec.get("sourceUrl") == "https://ebible.org/Scriptures/mal2015_vpl.zip" and
                spec.get("licenseUrl") == "https://ebible.org/details.php?id=mal2015" and
                spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/" and
                spec.get("copyright") == "Copyright © 2015 The Free Bible Foundation" and
                spec.get("publisher") == "The Free Bible Foundation / eBible.org" and
                spec.get("attribution") == "Malayalam Bible 1910 - Revised and in Contemporary Orthography (മലയാളം സത്യവേദപുസ്തകം 1910 - പരിഷ്കരിച്ച പതിപ്പ്, സമകാലിക ലിപിയിൽ); based on the 1910 Malayalam Bible, digitized, revised and published by volunteers of The Free Bible Foundation in contemporary orthography. Original contributor and publisher: The Free Bible Foundation (https://tfbf.in); distributed by eBible.org." and
                spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation, editorial brackets or numbering changed. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. No images, audio or trademark rights are granted. No endorsement implied.",
                "unreviewed Malayalam ShareAlike edition or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    if spec.get("id") == "ibo-ocb2020-20230412":
        require(spec.get("id") == "ibo-ocb2020-20230412" and
                spec.get("language") == "ig-NG" and
                spec.get("name") == "Biblica® Baịbụlụ Nsọ nʼIgbo Ndị Ugbu a nke dịrị onye ọbụla ịgụ" and
                spec.get("sourceUrl") == "https://ebible.org/Scriptures/ibo_vpl.zip" and
                spec.get("licenseUrl") == "https://ebible.org/details.php?id=ibo" and
                spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/" and
                spec.get("copyright") == "Copyright © 1980, 1988, 2019, 2020 Biblica, Inc." and
                spec.get("publisher") == "Biblica, Inc. / eBible.org" and
                spec.get("attribution") == "Biblica® Baịbụlụ Nsọ nʼIgbo Ndị Ugbu a nke dịrị onye ọbụla ịgụ (Biblica® Open Igbo Contemporary Bible™); translation by Biblica, Inc. Ndị Biblica, Inc. degharịrị ya nʼafọ © 1980, 1988, 2019, 2020. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible." and
                spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation or numbering changed. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. Publisher mark retained only in original-source identification; no images, audio or trademark rights are granted. No endorsement implied.",
                "unreviewed Igbo ShareAlike edition or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    require(spec.get("id") == SHAREALIKE_EDITION and spec.get("sourceUrl") == "https://ebible.org/Scriptures/swhonen_vpl.zip"
            and spec.get("licenseUrl") == "https://ebible.org/details.php?id=swhonen"
            and spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/"
            and spec.get("copyright") == "Copyright © 1984, 1989, 2009, 2015 Biblica, Inc."
            and spec.get("publisher") == "Biblica, Inc. / eBible.org"
            and spec.get("attribution") == "Biblica® Toleo Wazi Neno: Bibilia Takatifu™ (Open Kiswahili Contemporary Version, Neno 2015); translation by Biblica, Inc. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible."
            and spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation or numbering changed. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. No images, audio or trademark rights are granted. No endorsement implied.",
            "unreviewed ShareAlike edition or copyright notice")
    return {key:spec[key] for key in SHAREALIKE_METADATA}


def edition_metadata(spec):
    result = {key: spec[key] for key in ("id", "language", "name", "license",
                                        "sourceUrl", "licenseUrl", "sourceSha256")}
    if "canon" in spec:
        result["canon"] = spec["canon"]
    result.update(sharealike_metadata(spec))
    return result


def load_spec(edition):
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", edition), "invalid edition ID")
    spec = json.loads((ROOT / "editions" / f"{edition}.json").read_text())
    require(spec["id"] == edition, "edition ID mismatch")
    fmt = spec.get("sourceFormat", "ebible-vpl-zip")
    if fmt == "ebible-vpl-zip":
        require(spec["sourceUrl"].startswith("https://ebible.org/Scriptures/"), "unsupported source host")
        require(spec["licenseUrl"].startswith("https://ebible.org/details.php?id="), "missing primary license")
    elif fmt == "bsb-tsv":
        require(edition == "eng-bsb" and spec["sourceUrl"] == "https://bereanbible.com/bsb.txt",
                "unsupported BSB source")
        require(spec["licenseUrl"] == "https://berean.bible/terms.htm", "missing BSB primary license")
    else:
        raise ValueError(f"unsupported source format: {fmt}")
    require(spec["license"] in ("Public Domain", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0"), "license not allowlisted")
    sharealike_metadata(spec)
    _validate_vpl_omission(spec)
    if edition == CEBUANO_EDITION:
        require(spec["license"] == "CC-BY-SA-4.0"
                and spec["sourceSha256"] == "d60ffb97d0d5816d00396c62812ec469bf7d9880de41ed392c6d8a9254661509"
                and spec.get("sourceArchiveSha256") == "c346a2fbf00575879cde2a38cee60446623ce6c642d40f7166cd536e62759676"
                and spec["expectedVerses"] == 31103 and spec["blankVerses"] == [],
                "unreviewed Cebuano source or verse inventory")
    require(re.fullmatch(r"[0-9a-f]{64}", spec["sourceSha256"]), "invalid source hash")
    require(0 < spec["sourceBytes"] < 100_000_000, "invalid source size")
    return spec


def read_pinned_source(archive, spec):
    require(archive.stat().st_size <= 100_000_000, "oversized source")
    if spec.get("sourceFormat", "ebible-vpl-zip") == "bsb-tsv":
        require(archive.stat().st_size == spec["sourceBytes"], "source file size changed")
        data = archive.read_bytes()
    else:
        if "sourceArchiveSha256" in spec:
            require(sha(archive.read_bytes()) == spec["sourceArchiveSha256"], "source ZIP changed")
        with zipfile.ZipFile(archive) as source:
            members = [item for item in source.infolist() if item.filename == spec["sourceMember"]]
            require(len(members) == 1, "source member missing or duplicated")
            member = members[0]
            require(member.file_size == spec["sourceBytes"], "source member size changed")
            data = source.read(member)
    require(sha(data) == spec["sourceSha256"], "source content changed; review and version explicitly")
    return data


def _validate_vpl_omission(spec):
    """Only this publisher-pinned edition can declare the known absent verse."""
    if spec.get("id") == CEBUANO_EDITION:
        require(spec.get("missingVerseIds") == ["MAT 23:14"],
                "unexpected Cebuano omitted verse inventory")
        return True
    require("missingVerseIds" not in spec, "unreviewed omitted verse inventory")
    return False


def parse_vpl(data, spec, canon=None):
    """Preserve the exact VPL text after its reference separator, including blank rows."""
    cebuano = _validate_vpl_omission(spec)
    canon = canon or tuple(zip(SOURCE_IDS, CHAPTER_COUNTS))
    expected = [(book, chapter) for book, last in canon for chapter in range(1, last + 1)]
    chapters = {}
    blank = []
    previous = None
    verses = 0
    for line in data.decode("utf-8-sig").splitlines():
        match = ROW.fullmatch(line)
        require(match is not None, "malformed VPL line")
        book, chapter, verse, content = match.groups()
        chapter, verse = int(chapter), int(verse)
        key = book, chapter
        if key != previous:
            require(key not in chapters and len(chapters) < len(expected)
                    and expected[len(chapters)] == key, f"out-of-order/unexpected chapter {key}")
            chapters[key] = []
            previous = key
        if cebuano and key == ("MAT", 23):
            index = len(chapters[key])
            require(index < len(CEBUANO_MAT23_IDS) and verse == CEBUANO_MAT23_IDS[index],
                    "Cebuano Matthew 23 must preserve publisher verse numbering without verse 14")
        else:
            require(verse == len(chapters[key]) + 1, f"gap or duplicate verse in {key}")
        require(not content or content.strip() == content, f"unexpected surrounding whitespace {key}")
        if not content:
            blank.append(f"{book} {chapter}:{verse}")
        chapters[key].append({"verse": verse, "text": content})
        verses += 1
    require(list(chapters) == expected, "incomplete canon")
    if cebuano:
        require(tuple(row["verse"] for row in chapters.get(("MAT", 23), ())) == CEBUANO_MAT23_IDS,
                "incomplete Cebuano Matthew 23 source inventory")
    require(verses == spec["expectedVerses"], "verse count mismatch")
    require(blank == spec["blankVerses"], "unexpected empty verse")
    return chapters


def parse_bpm_core(data, spec):
    """Validate the entire pinned BPM edition, then select disclosed 66-book scope."""
    scope = spec["canon"]
    extras = scope["excludedBooks"]
    extra_ids = [entry["id"] for entry in extras]
    require(len(extra_ids) == len(set(extra_ids)) and not set(extra_ids).intersection(SOURCE_IDS),
            "invalid excluded book inventory")
    core = tuple(zip(SOURCE_IDS, CHAPTER_COUNTS))
    full_canon = (*core[:39], *((entry["id"], entry["chapters"]) for entry in extras), *core[39:])
    require(len(full_canon) == scope["sourceBookCount"] and scope["includedBooks"] == len(core)
            and sum(count for _, count in full_canon) == scope["sourceChapterCount"],
            "invalid canon scope")
    # Excluded books retain their publisher-specific reference conventions.
    # Validate their inventory and order without requiring a different versification.
    core_lines = []
    observed = {}
    seen_chapters = {}
    source_blanks = []
    previous = None
    for line in data.decode("utf-8-sig").splitlines():
        match = ROW.fullmatch(line)
        require(match is not None, "malformed VPL line")
        book, chapter, verse, content = match.groups()
        chapter, verse = int(chapter), int(verse)
        if book != previous:
            require(book not in observed, "non-contiguous source book")
            observed[book] = 0
            seen_chapters[book] = set()
            previous = book
        observed[book] += 1
        seen_chapters[book].add(chapter)
        if not content:
            source_blanks.append(f"{book} {chapter}:{verse}")
        if book in SOURCE_IDS:
            core_lines.append(line)
    require(list(observed) == [book for book, _ in full_canon]
            and all(seen_chapters[book] == set(range(1, count+1)) for book, count in full_canon)
            and sum(observed.values()) == scope["sourceVerseCount"]
            and source_blanks == spec["sourceBlankVerses"], "source inventory changed")
    for entry in extras:
        require(observed[entry["id"]] == entry["verses"], "excluded book row count changed")
    result = parse_vpl(("\n".join(core_lines) + "\n").encode("utf-8"), spec)
    require(sum(len(verses) for verses in result.values()) == spec["expectedVerses"],
            "canonical verse count mismatch")
    blanks = [f"{book} {chapter}:{row['verse']}" for (book, chapter), verses in result.items()
              for row in verses if not row["text"]]
    require(blanks == spec["blankVerses"], "unexpected canonical empty verse")
    return result


def parse_bsb(data, spec, canon=None):
    """Preserve the exact third-printing TSV text after the reference separator."""
    lines = data.decode("utf-8-sig").splitlines()
    require(len(lines) > 3 and lines[0].startswith("The Holy Bible, Berean Standard Bible, BSB ")
            and lines[1].startswith("This text of God's Word has been dedicated to the public domain.")
            and lines[2] == "Verse\tBerean Standard Bible", "unexpected BSB metadata/header")
    normalized = []
    for line in lines[3:]:
        match = BSB_ROW.fullmatch(line)
        require(match is not None, "malformed BSB TSV verse")
        book, chapter, verse, content = match.groups()
        require(book in BSB_IDS, f"unknown BSB book {book}")
        normalized.append(f"{BSB_IDS[book]} {chapter}:{verse} {content}")
    return parse_vpl(("\n".join(normalized) + "\n").encode("utf-8"), spec, canon=canon)


def put(directory, name, data):
    path = directory / name
    path.write_bytes(data)
    return {"name": name, "bytes": len(data), "sha256": sha(data)}


def build(spec, archive, work):
    data = read_pinned_source(archive, spec)
    parser = (parse_bsb if spec.get("sourceFormat") == "bsb-tsv"
              else parse_bpm_core if spec["id"] == "por-bpm-20261008" else parse_vpl)
    chapters = parser(data, spec)
    results = {}
    licensing = sharealike_metadata(spec)
    for section in SECTIONS:
        dest = work / section
        dest.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/{REPO}/releases/download/{tag(spec, section)}/"
        entries, records = [], []
        for (book, chapter), verses in chapters.items():
            number = SOURCE_IDS.index(book) + 1
            if (number <= 39) != (section == "ot"):
                continue
            identity = {"book": number, "bookId": USFM_IDS[book], "chapter": chapter}
            payload = {"schemaVersion": 1, "edition": spec["id"], "language": spec["language"],
                       **identity, "verses": verses}
            if licensing:
                payload["license"] = {**licensing, "id": spec["license"], "sourceUrl":spec["sourceUrl"], "licenseUrl":spec["licenseUrl"]}
            name = f"{spec['id']}_{number:02}_{chapter:03}.json"
            record = put(dest, name, json_bytes(payload))
            records.append(record)
            entries.append({**identity, "text": {"url": url + name, "sha256": record["sha256"],
                           "bytes": record["bytes"]}, "audio": None, "timing": None})
        require(len(entries) == COUNTS[section], "incorrect testament coverage")
        manifest = {"schemaVersion": 1, "edition": edition_metadata(spec), "part": section,
                    "narration": {"mode": "device-tts", "language": spec["language"]},
                    "chapters": entries}
        records.append(put(dest, "chapters.json", json_bytes(manifest)))
        if "manifestSha256" in spec:
            require(records[-1]["sha256"] == spec["manifestSha256"][section],
                    "manifest does not match app-pinned edition")
        require(len(records) < 1000, "release asset limit exceeded")
        require(set(p.name for p in dest.iterdir()) == {r["name"] for r in records}, "unexpected output")
        results[section] = records
        print(section, len(entries), "chapters; manifest", records[-1], flush=True)
    return results


def managed_release(spec, section, inventory):
    current_tag = tag(spec, section)
    marker = f"Managed by tools/scripture_text.py; edition {spec['id']}; schema 1."
    found = [r for r in inventory if r["tag_name"] == current_tag]
    require(len(found) <= 1, "duplicate release tag")
    if found:
        require(marker in (found[0].get("body") or ""), "unrelated release")
        return found[0]


def draft(spec, section, api, pages, base):
    current_tag = tag(spec, section)
    marker = f"Managed by tools/scripture_text.py; edition {spec['id']}; schema 1."
    found = managed_release(spec, section, pages(base + "/releases"))
    if found is not None:
        return found
    part = "Old Testament" if section == "ot" else "New Testament"
    licensing = sharealike_metadata(spec)
    notice = "\n".join(licensing.values()) + "\n" if licensing else ""
    return api("POST", base + "/releases", {
        "tag_name": current_tag, "target_commitish": os.environ["GITHUB_SHA"],
        "name": f"{spec['name']} — {part} (text v1)",
        "body": (f"{COUNTS[section]} chapters. {spec['license']}. Publisher: {spec['licenseUrl']}\n"
                 f"Source: {spec['sourceUrl']}\n" + notice +
                 "Canon-only verse text; publisher versification placeholders preserved. "
                 "No prerecorded audio or timing; device TTS fallback.\n\n" + marker),
        "draft": True, "prerelease": False})


def publish(spec, work, results):
    # Retry the exact managed draft reconciler after ambiguous transport failures.
    from publish import api, pages, upload_reconciled, refresh_managed_release, BASE
    require(os.environ.get("GITHUB_REPOSITORY") == REPO, "wrong target repository")
    require(os.environ.get("GITHUB_REF") == "refs/heads/main", "publication only from main")
    # Validate both exact target tags against one complete authenticated
    # inventory before any POST. A freshly created OT draft can otherwise
    # shift offset-based release pagination during the second lookup.
    inventory = pages(BASE + "/releases")
    for section in SECTIONS:
        managed_release(spec, section, inventory)
    releases = {s: draft(spec, s, api, lambda _: inventory, BASE) for s in SECTIONS}
    marker = f"Managed by tools/scripture_text.py; edition {spec['id']}; schema 1."
    for section in SECTIONS:
        releases[section] = upload_reconciled(section, releases[section], results[section], work,
                                               expected_tag=tag(spec, section), marker=marker)
    # Both draft inventories must pass before either is published. Recheck the
    # identity and current draft state; never patch an already-public release.
    for section, release in releases.items():
        release = refresh_managed_release(release, tag(spec, section), marker)
        if release["draft"]:
            published = api("PATCH", BASE + f"/releases/{release['id']}",
                            {"draft": False, "make_latest": "false"})
            require(published.get("id") == release["id"] and published.get("tag_name") == tag(spec, section)
                    and published.get("draft") is False, "publication not confirmed")
        print("Verified published release", tag(spec, section), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", default="spa-rv1909")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--archive", "--source", dest="archive", type=Path, help="Local exact source archive or TSV")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    spec = load_spec(args.edition)
    args.work.mkdir(parents=True, exist_ok=True)
    archive = args.archive or args.work / ("source.tsv" if spec.get("sourceFormat") == "bsb-tsv" else "source.zip")
    if args.archive is None and not archive.exists():
        part = archive.with_suffix(".part")
        subprocess.run(["curl", "--fail", "--location", "--proto", "=https",
                        "--retry", "4", "--connect-timeout", "20", "--max-time", "180",
                        "--max-filesize", "100000000", "--output", str(part), spec["sourceUrl"]], check=True)
        part.replace(archive)
    results = build(spec, archive, args.work)
    if args.publish:
        publish(spec, args.work, results)


if __name__ == "__main__":
    main()
