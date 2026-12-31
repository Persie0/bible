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
import xml.etree.ElementTree as ET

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
OROMO_EDITION = "gaz-nocv2022-20250502"
OROMO_MAT2_IDS = tuple(v for v in range(1, 24) if v != 6)

YORUBA_EDITION = "yor-oycb2017-20250625"
# Source USFM chapter endpoints and omitted IDs explicitly attested by
# original publisher annotations. No other edition may use this policy.
YORUBA_OMISSIONS = {
    ("MAT",17):(27,(21,)), ("MAT",18):(35,(11,)), ("MAT",23):(39,(14,)),
    ("MRK",7):(37,(16,)), ("MRK",9):(50,(44,46)), ("MRK",11):(33,(26,)), ("MRK",15):(47,(28,)),
    ("LUK",17):(37,(36,)), ("LUK",23):(56,(17,)), ("JHN",5):(47,(4,)),
    ("ACT",8):(40,(37,)), ("ACT",15):(41,(34,)), ("ACT",24):(27,(7,)), ("ACT",28):(31,(29,)),
    ("ROM",16):(27,(24,)),
}
YORUBA_CHAPTER_IDS = {
    key:tuple(v for v in range(1,end+1) if v not in gaps)
    for key,(end,gaps) in YORUBA_OMISSIONS.items()
}
YORUBA_MISSING_IDS = [
    f"{book} {chapter}:{verse}"
    for (book,chapter),(_,gaps) in YORUBA_OMISSIONS.items() for verse in gaps
]
SHAREALIKE_METADATA = ("copyright", "attribution", "licenseDeed", "formatNotice", "publisher")

def sharealike_metadata(spec):
    if spec.get("id") == "hat-bsa2023-20261229":
        require(spec.get('id') == 'hat-bsa2023-20261229' and
                spec.get('language') == 'ht-HT' and
                spec.get('name') == 'Bib Sen An' and
                spec.get('license') == 'CC-BY-SA-4.0' and
                spec.get('sourceUrl') == 'https://ebible.org/Scriptures/hatbsa_vpl.zip' and
                spec.get('licenseUrl') == 'https://ebible.org/details.php?id=hatbsa' and
                spec.get('sourceSha256') == 'c423f2e43fd8a159135a6b1f43756f202ba6ed6a74eba304dc7f5cbf57d9f4b7' and
                spec.get('sourceArchiveSha256') == '6a48e9fbb7e6c6302c60cb35cc5e0ad06f3031c56a5cccc42659f3b63037b621' and
                spec.get('sourceArchiveBytes') == 4267450 and
                spec.get('sourceMember') == 'hatbsa_vpl.txt' and
                spec.get('sourceBytes') == 4202330 and
                spec.get('publisher') == 'Ron Smith / eBible.org' and
                spec.get('expectedVerses') == 31103 and
                spec.get('blankVerses') == [] and
                spec.get('sourceRowSha256') == 'e912416162aa8ad9f3a5f0d3f15d826354ea262e82c0cfab73cb4c47a4c1517c' and
                spec.get('translator') == 'Ron Smith' and
                spec.get('contributor') == 'Felix Nixon' and
                spec.get('sourceXmlMember') == 'hatbsa_vpl.xml' and
                spec.get('sourceXmlSha256') == 'f84852eb835a8b74bf6c0ea0021fe1b5fbb7e8ce5be908c933bb1d8aab62e3fe' and
                spec.get('sourceNoticeMember') == 'hatbsa_about.htm' and
                spec.get('sourceNoticeSha256') == '50cdb83c6674ca366fa16bcb3d911d3afb956f6cc70157ff4a4b41c1a7874c98' and
                spec.get('licenseDeed') == 'https://creativecommons.org/licenses/by-sa/4.0/' and
                spec.get('copyright') == 'Copyright © 2017-2023 Ron Smith' and
                spec.get('attribution') == 'Bib Sen An (The Holy Bible in Haitian Creole, 2023 update); translated by Ron Smith, contributor Felix Nixon. Distributed by eBible.org.' and
                spec.get('formatNotice') == 'Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation or numbering changed. The unnumbered USFX introduction is not a canonical book or verse and is not included in the publisher canon-only VPL. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. No images or audio rights are granted. No endorsement implied.',
                "unreviewed Haitian Creole ShareAlike edition or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    if spec.get("id") == OROMO_EDITION:
        require(spec.get('id') == 'gaz-nocv2022-20250502' and
                spec.get('language') == 'om-Latn-ET' and
                spec.get('name') == 'Kitaaba Qulqulluu, Biblica® Hiikkaa Ammayyaa Banamaa Haaraa, Loqoda Dhiʼaa' and
                spec.get('license') == 'CC-BY-SA-4.0' and
                spec.get('sourceUrl') == 'https://ebible.org/Scriptures/gaz_vpl.zip' and
                spec.get('licenseUrl') == 'https://ebible.org/details.php?id=gaz' and
                spec.get('sourceSha256') == '08046617a2d6bccba3a372a5500cb7daea71f35ebabf0318daa705306cee47b1' and
                spec.get('sourceArchiveSha256') == '052547fda9bc2768a555809cdf29d179031e51aaea8c6aa17324f228cf0d5829' and
                spec.get('sourceArchiveBytes') == 4522824 and
                spec.get('sourceMember') == 'gaz_vpl.txt' and
                spec.get('sourceBytes') == 4690378 and
                spec.get('publisher') == 'Biblica, Inc. / eBible.org' and
                spec.get('expectedVerses') == 31102 and
                spec.get('blankVerses') == [] and
                spec.get('sourceRowSha256') == 'd7b70ae6f7e6acd1e23d011fe20ff5e5092287ddc1a8d2ff6cf863a696c7435b' and
                spec.get('translator') == 'Biblica, Inc.' and
                spec.get('contributor') == 'Biblica, Inc.' and
                spec.get('sourceXmlMember') == 'gaz_vpl.xml' and
                spec.get('sourceXmlSha256') == '5af178b293863a8e136cded6e46843123cefbd3d5a2746053931bbbc2d766309' and
                spec.get('sourceNoticeMember') == 'gaz_about.htm' and
                spec.get('sourceNoticeSha256') == 'e0587f9f0b6394afb26bd0f30733070013cf88553a38479893d8e987b015083b' and
                spec.get('licenseDeed') == 'https://creativecommons.org/licenses/by-sa/4.0/' and
                spec.get('copyright') == 'Copyright © 2022 by Biblica, Inc.' and
                spec.get('attribution') == 'Biblica® Hiikkaa Ammayyaa Banamaa Haaraa™, Loqoda Dhiʼaa (Biblica® Open New Oromo Contemporary Version™, Western); translation by Biblica, Inc. Mirgi seeraan eegama © 2022 Biblica, Inc. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible.' and
                spec.get('formatNotice') == 'Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation, editorial brackets or numbering changed. Matthew 2:5–6 is one original combined verse record, represented once with its ending number; range attested by official VPL XML and USFX. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. Publisher mark retained only in original-source identification; no images, audio or trademark rights are granted. No endorsement implied.' and
                spec.get('sourceRange') == {'bookId': 'MAT', 'chapter': 2, 'verse': 5, 'verseEnd': 6, 'textSha256': '1a75df136ff62859940d36037ab402ec4c71b05059f620e305ee66e989112aac'} and
                spec.get('sourceRangeUrl') == 'https://ebible.org/Scriptures/gaz_usfx.zip' and
                spec.get('sourceRangeArchiveBytes') == 1692440 and
                spec.get('sourceRangeArchiveSha256') == '58dd57a94710dabbf309753b5f39ee503e7e96819bc41bb4953d100d8b4512b4' and
                spec.get('sourceRangeMember') == 'gaz_usfx.xml' and
                spec.get('sourceRangeMemberBytes') == 6692223 and
                spec.get('sourceRangeMemberSha256') == 'ed2b05b3d5844893e5596f5ca914c5b0019ea3f672967ca6a05ccfa4e16edecf',
                "unreviewed Western Oromo ShareAlike edition or source range")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    if spec.get("id") == "nya-occl2016-20250520":
        require(spec.get("license") == "CC-BY-SA-4.0" and
                spec.get("language") == "ny-MW" and
                spec.get("name") == "Biblica® Tsekulani Mawu a Mulungu mu Chichewa Chalero" and
                spec.get("sourceUrl") == "https://ebible.org/Scriptures/nya_vpl.zip" and
                spec.get("licenseUrl") == "https://ebible.org/details.php?id=nya" and
                spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/" and
                spec.get("copyright") == "Copyright © 2002, 2016 by Biblica, Inc." and
                spec.get("publisher") == "Biblica, Inc. / eBible.org" and
                spec.get("attribution") == "Biblica® Tsekulani Mawu a Mulungu mu Chichewa Chalero™ (Biblica® Open Godʼs Word in Contemporary Chichewa™); translation by Biblica, Inc. Mwini © 2002, 2016 ndi Biblica, Inc. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible." and
                spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation, editorial brackets or numbering changed. All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. Publisher mark retained only in original-source identification; no images, audio or trademark rights are granted. No endorsement implied." and
                spec.get("contributor") == "Biblica, Inc." and
                spec.get("translator") == "Biblica, Inc." and
                spec.get("sourceSha256") == "181d43962458c39d2014349009f8c1b40803c81b84cddfe5097a9ec5f1805c1a" and
                spec.get("sourceArchiveSha256") == "e6e1a62acc26e1e726f5e8be4c969b90dd349c20dffe1471133e6e782c87e14f" and
                spec.get("sourceMember") == "nya_vpl.txt" and
                spec.get("sourceBytes") == 4512014 and
                spec.get("sourceArchiveBytes") == 4368921 and
                spec.get("expectedVerses") == 31104 and
                spec.get("blankVerses") == [] and
                spec.get("sourceNoticeSha256") == "69eb2849da4dc0afdbc196942467ef2f4b4aa9df776d866595431b84d544fdcf" and
                spec.get("sourceXmlSha256") == "e614821e73243ebcacf6bd4e045d846ad4e12e9190b0d01fb69ebbe490df4b44" and
                spec.get("sourceRowSha256") == "7aba431f07952730801cfc7caf8bc7705681958e2a24bcf9626e8884c9ef05c5",
                "unreviewed Chichewa ShareAlike edition or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
    if spec.get("id") == YORUBA_EDITION:
        require(spec.get("license") == "CC-BY-SA-4.0" and
                spec.get("language") == "yo-NG" and
                spec.get("name") == "Biblica® ní oore ọ̀fẹ́ láti lo Bíbélì Mímọ́ ní Èdè Yorùbá Òde-Òní" and
                spec.get("sourceUrl") == "https://ebible.org/Scriptures/yor_vpl.zip" and
                spec.get("licenseUrl") == "https://ebible.org/details.php?id=yor" and
                spec.get("licenseDeed") == "https://creativecommons.org/licenses/by-sa/4.0/" and
                spec.get("copyright") == "Copyright © 2009, 2017 by Biblica, Inc." and
                spec.get("publisher") == "Biblica, Inc. / eBible.org" and
                spec.get("attribution") == "Biblica® ní oore ọ̀fẹ́ láti lo Bíbélì Mímọ́ ní Èdè Yorùbá Òde-Òní™ (Biblica® Open Yoruba Contemporary Bible™); translation by Biblica, Inc. Ẹ̀tọ́ àdàkọ © 2009, 2017 Biblica, Inc. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible." and
                spec.get("formatNotice") == "Canon-only publisher VPL text converted to JSON and gzip; no verse wording, punctuation or numbering changed. Sixteen original publisher annotations on absent numbered verses are retained separately from canonical verse text, from the official USFX source (https://ebible.org/Scriptures/yor_usfx.zip). All redistributed text assets and their format conversion are offered under CC BY-SA 4.0. Publisher mark retained only in original-source identification; no images, audio or trademark rights are granted. No endorsement implied." and
                spec.get("contributor") == "Biblica, Inc." and
                spec.get("translator") == "Biblica, Inc." and
                spec.get("sourceSha256") == "1b1392a2eb8db604dd73f222e3b9e50937c3f9b38fa221a442c08bb6034d5dff" and
                spec.get("sourceArchiveSha256") == "6d932652682f72ee843e92a7d865124e9792cfa463ef52e7f4dcb5e725bf185f" and
                spec.get("sourceMember") == "yor_vpl.txt" and
                spec.get("sourceBytes") == 5619607 and
                spec.get("sourceArchiveBytes") == 4754123 and
                spec.get("expectedVerses") == 31087 and
                spec.get("blankVerses") == [] and
                spec.get("sourceNoticeSha256") == "f1c15cd3801e78cdafb987b53a8d91dd6b837d7342d2ae92273989092ff7030a" and
                spec.get("sourceXmlSha256") == "60295776c127ff4219058735feb2cf6842b570ed665e1df7fe7fe77cce1b3274" and
                spec.get("sourceNotesUrl") == "https://ebible.org/Scriptures/yor_usfx.zip" and
                spec.get("sourceNotesArchiveSha256") == "2dcc98530380e078981fe3ec2e33dc97b2af5eee7ddaba13c045b46535470970" and
                spec.get("sourceNotesArchiveBytes") == 1734795 and
                spec.get("sourceNotesMember") == "yor_usfx.xml" and
                spec.get("sourceNotesMemberSha256") == "33b02359b7fe968317869da52b2cf2075dc37927bd6097556b5d7827eb5791b5" and
                spec.get("sourceNotesMemberBytes") == 7532047 and
                spec.get("sourceNotesCount") == 16 and
                spec.get("sourceNotesSha256") == "209cd010480be8f4cc00b3a8588cfa37055519c0e32d3aa671cbced85bdf2e0f" and
                spec.get("sourceRowSha256") == "f70b43df39155f3bbd714dddfaeb710c685dd1b4c9573c069a3aab9eedcda734" and
                spec.get("missingVerseIds") == YORUBA_MISSING_IDS,
                "unreviewed Yoruba ShareAlike edition, source notes or copyright notice")
        return {key:spec[key] for key in SHAREALIKE_METADATA}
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


def arabic_metadata(spec):
    require(spec.get('id') == 'arb-vandyck1865-20261222' and
            spec.get('language') == 'ar' and
            spec.get('name') == 'الكتاب المقدس باللغة العربية، فان دايك' and
            spec.get('license') == 'Public Domain' and
            spec.get('sourceUrl') == 'https://ebible.org/Scriptures/arb-vd_vpl.zip' and
            spec.get('licenseUrl') == 'https://ebible.org/details.php?id=arb-vd' and
            spec.get('sourceSha256') == 'd4c5f88685286f43d1bbd406883adda836d7ca2a69febe5af7b0d3c2d5841e93' and
            spec.get('sourceArchiveSha256') == '2572abfd1c9c226e2a4aba34e226ca8ef0420ed2bda43e494f2e97b0329dd304' and
            spec.get('sourceArchiveBytes') == 5269201 and
            spec.get('sourceMember') == 'arb-vd_vpl.txt' and
            spec.get('sourceBytes') == 7741224 and
            spec.get('publisher') == 'eBible.org' and
            spec.get('expectedVerses') == 31104 and
            spec.get('blankVerses') == [] and
            spec.get('sourceRowSha256') == '4948f0c0c0e10b627e5d1e4c25e3ee53aebdb4e389aca3e514b84b8d3a43081c' and
            spec.get('translator') == 'Syrian Mission (Eli Smith and Cornelius Van Alen Van Dyck)' and
            spec.get('contributor') == 'American Bible Society' and
            spec.get('sourceXmlMember') == 'arb-vd_vpl.xml' and
            spec.get('sourceXmlSha256') == '1d4891b3768636c3c449bb4abfef4c3e7090c8e996e8a15aa2493c436f562c34' and
            spec.get('sourceNoticeMember') == 'arb-vd_about.htm' and
            spec.get('sourceNoticeSha256') == '37791b956f1160b48a395359624f53d39969041bc157da6bd948a0e7c970abb4' and
            spec.get('attribution') == 'Arabic Van Dyck translation of the Holy Bible (1865), translated by the Syrian Mission, contributor American Bible Society; distributed by eBible.org.' and
            spec.get('formatNotice') == 'Canon-only publisher VPL text converted to JSON and gzip; no verse wording, Arabic diacritics, punctuation or numbering changed. Historical Public Domain text only; no recording or image rights assumed.' and
            spec.get('sourcePublished') == '1865' and
            spec.get('sourceFileDate') == '2026-12-22' and
            spec.get('sourceNoticeDate') == '2026-12-22',
            "unreviewed Arabic Van Dyck Public Domain edition or source notice")
    return {key:spec[key] for key in ("attribution","formatNotice","publisher","translator","contributor","sourcePublished","sourceFileDate")}


def edition_metadata(spec):
    result = {key: spec[key] for key in ("id", "language", "name", "license",
                                        "sourceUrl", "licenseUrl", "sourceSha256")}
    if "canon" in spec:
        result["canon"] = spec["canon"]
    result.update(sharealike_metadata(spec))
    if spec.get("id") == "arb-vandyck1865-20261222":
        result.update(arabic_metadata(spec))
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
    if edition == "arb-vandyck1865-20261222":
        arabic_metadata(spec)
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
    """Only the publisher-pinned editions can declare reviewed omissions/ranges."""
    if spec.get("id") == OROMO_EDITION:
        require("missingVerseIds" not in spec and
                spec.get("sourceRange") == {"bookId":"MAT","chapter":2,"verse":5,"verseEnd":6,
                  "textSha256":"1a75df136ff62859940d36037ab402ec4c71b05059f620e305ee66e989112aac"},
                "unexpected Western Oromo source range")
    else:
        require("sourceRange" not in spec, "unreviewed source range")
    if spec.get("id") == CEBUANO_EDITION:
        require(spec.get("missingVerseIds") == ["MAT 23:14"],
                "unexpected Cebuano omitted verse inventory")
        return True
    if spec.get("id") == YORUBA_EDITION:
        require(spec.get("missingVerseIds") == YORUBA_MISSING_IDS,
                "unexpected Yoruba omitted verse inventory")
        return False
    require("missingVerseIds" not in spec, "unreviewed omitted verse inventory")
    return False


def parse_vpl(data, spec, canon=None):
    """Preserve the exact VPL text after its reference separator, including blank rows."""
    cebuano = _validate_vpl_omission(spec)
    yoruba = spec.get("id") == YORUBA_EDITION
    oromo = spec.get("id") == OROMO_EDITION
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
        if oromo and key == ("MAT", 2):
            index = len(chapters[key])
            require(index < len(OROMO_MAT2_IDS) and verse == OROMO_MAT2_IDS[index],
                    "Western Oromo Matthew 2 must preserve the publisher's combined 5–6 record")
        elif cebuano and key == ("MAT", 23):
            index = len(chapters[key])
            require(index < len(CEBUANO_MAT23_IDS) and verse == CEBUANO_MAT23_IDS[index],
                    "Cebuano Matthew 23 must preserve publisher verse numbering without verse 14")
        elif yoruba and (USFM_IDS[book], chapter) in YORUBA_CHAPTER_IDS:
            ids = YORUBA_CHAPTER_IDS[USFM_IDS[book], chapter]
            index = len(chapters[key])
            require(index < len(ids) and verse == ids[index],
                    f"Yoruba {key} must preserve publisher omission numbering")
        else:
            require(verse == len(chapters[key]) + 1, f"gap or duplicate verse in {key}")
        require(not content or content.strip() == content, f"unexpected surrounding whitespace {key}")
        if not content:
            blank.append(f"{book} {chapter}:{verse}")
        row = {"verse": verse, "text": content}
        if oromo and key == ("MAT", 2) and verse == 5:
            require(sha(content.encode()) == spec["sourceRange"]["textSha256"], "Western Oromo combined text differs")
            row["verseEnd"] = 6
        chapters[key].append(row)
        verses += 1
    require(list(chapters) == expected, "incomplete canon")
    if cebuano:
        require(tuple(row["verse"] for row in chapters.get(("MAT", 23), ())) == CEBUANO_MAT23_IDS,
                "incomplete Cebuano Matthew 23 source inventory")
    if yoruba:
        actual = {(USFM_IDS[b],c):tuple(row["verse"] for row in rows)
                  for (b,c),rows in chapters.items() if (USFM_IDS[b],c) in YORUBA_CHAPTER_IDS}
        require(actual == YORUBA_CHAPTER_IDS, "incomplete Yoruba omission chapter inventory")
    if oromo:
        validate_oromo_range_inventory(chapters)
    if oromo or spec.get("id") in ("hat-bsa2023-20261229", "arb-vandyck1865-20261222"):
        rows = [[USFM_IDS[b],c,row["verse"],row["text"]] for (b,c),values in chapters.items() for row in values]
        require(sha(json.dumps(rows,ensure_ascii=False,separators=(",",":")).encode()) == spec["sourceRowSha256"],
                "exact source row inventory differs")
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


def extract_yoruba_notes(raw, chapters, expected_sha):
    """Preserve exactly the publisher notes for reviewed omitted verse IDs.

    Read the original independent USFX verse-marker inventory and compare it
    to the VPL before accepting any note. Notes are not canonical verse rows.
    """
    root = ET.fromstring(raw)
    require(root.tag == "usfx", "unexpected Yoruba source note format")
    books = root.findall("book")
    require([book.get("id") for book in books] == list(USFM_IDS.values()),
            "unexpected Yoruba USFX book inventory")
    expected = [f"{USFM_IDS[b]}.{c}.{row['verse']}"
                for (b,c),rows in chapters.items() for row in rows]
    targets = {f"{b}.{c}.{v-1}":v
               for (b,c),(_,gaps) in YORUBA_OMISSIONS.items() for v in gaps}
    markers, records, seen = [], [], set()
    grouped = {}
    for book in books:
        current = None
        for element in book.iter():
            if element.tag == "v":
                current = element.get("bcv")
                markers.append(current)
            elif element.tag == "f" and current in targets:
                require(current not in seen, "duplicate Yoruba source annotation")
                b, c, after = current.split(".")
                omitted = targets[current]
                fr = ["".join(node.itertext()).strip() for node in element.findall("fr")]
                fv = ["".join(node.itertext()).strip() for node in element.findall("fv")]
                require(fr == [f"{c}:{after}"] and str(omitted) in fv,
                        "Yoruba source annotation reference mismatch")
                # XML parsing resolves entities and framing; preserve the
                # complete ordered textual stream unchanged, including all
                # original note words, punctuation, and line breaks.
                text = "".join(element.itertext())
                require(text.strip() and "\x00" not in text and "\ufffd" not in text,
                        "invalid Yoruba source annotation")
                c, after = int(c), int(after)
                records.append([b,c,after,omitted,text])
                grouped.setdefault((b,c),[]).append({
                    "afterVerse":after,"omittedVerse":omitted,"text":text})
                seen.add(current)
    require(markers == expected, "Yoruba USFX verse marker inventory differs")
    require(seen == set(targets) and len(records) == 16 and len(grouped) == 15,
            "incomplete Yoruba source annotation inventory")
    require(sha(json.dumps(records,ensure_ascii=False,separators=(",",":")).encode()) == expected_sha,
            "Yoruba source annotation content differs")
    return grouped


def read_yoruba_notes(archive, spec, chapters):
    require(archive is not None, "Yoruba requires the pinned publisher USFX archive")
    require(archive.stat().st_size == spec["sourceNotesArchiveBytes"]
            and sha(archive.read_bytes()) == spec["sourceNotesArchiveSha256"],
            "Yoruba source notes archive changed")
    with zipfile.ZipFile(archive) as source:
        members = [item for item in source.infolist() if item.filename == spec["sourceNotesMember"]]
        require(len(members) == 1 and members[0].file_size == spec["sourceNotesMemberBytes"],
                "Yoruba source notes member missing/changed")
        data = source.read(members[0])
    require(sha(data) == spec["sourceNotesMemberSha256"], "Yoruba source notes member changed")
    return extract_yoruba_notes(data, chapters, spec["sourceNotesSha256"])


def validate_oromo_range_inventory(chapters):
    records = chapters.get(("MAT", 2), [])
    require(tuple(row["verse"] for row in records) == OROMO_MAT2_IDS,
            "incomplete Western Oromo Matthew 2 inventory")
    ranges = [(b,c,row["verse"],row["verseEnd"]) for (b,c),rows in chapters.items()
              for row in rows if "verseEnd" in row]
    require(ranges == [("MAT",2,5,6)], "unexpected Western Oromo range inventory")


def oromo_markers(chapters):
    return [(USFM_IDS[b],c,f"{row['verse']}-{row['verseEnd']}" if "verseEnd" in row else str(row["verse"]))
            for (b,c),rows in chapters.items() for row in rows]


def validate_oromo_xml(raw, chapters):
    root = ET.fromstring(raw)
    actual = [(element.get("b"),int(element.get("c")),element.get("v")) for element in root]
    require(actual == oromo_markers(chapters), "Western Oromo VPL XML range/identity inventory differs")
    merged = [element for element in root if element.get("v") == "5-6"]
    require(len(merged) == 1 and "".join(merged[0].itertext()).strip() == chapters[("MAT",2)][4]["text"],
            "Western Oromo VPL XML combined text differs")


def validate_oromo_usfx(raw, chapters):
    root = ET.fromstring(raw)
    require(root.tag == "usfx", "unexpected Western Oromo USFX format")
    books = root.findall("book")
    require([book.get("id") for book in books] == list(USFM_IDS.values()),
            "unexpected Western Oromo USFX book inventory")
    actual = [(v.get("bcv"),v.get("id")) for book in books for v in book.iter("v")]
    expected = [(f"{b}.{c}.{v.split('-')[0]}",v) for b,c,v in oromo_markers(chapters)]
    require(actual == expected, "Western Oromo USFX marker/range inventory differs")


def verify_oromo_sources(archive, range_archive, spec, chapters):
    require(range_archive is not None, "Western Oromo requires the pinned independent USFX range archive")
    with zipfile.ZipFile(archive) as source:
        for member_key,hash_key in (("sourceXmlMember","sourceXmlSha256"),("sourceNoticeMember","sourceNoticeSha256")):
            members = [item for item in source.infolist() if item.filename == spec[member_key]]
            require(len(members) == 1, "Western Oromo VPL evidence missing or duplicated")
            raw = source.read(members[0])
            require(sha(raw) == spec[hash_key], "Western Oromo VPL evidence changed")
            if member_key == "sourceXmlMember":
                validate_oromo_xml(raw, chapters)
    require(range_archive.stat().st_size == spec["sourceRangeArchiveBytes"]
            and sha(range_archive.read_bytes()) == spec["sourceRangeArchiveSha256"],
            "Western Oromo USFX archive changed")
    with zipfile.ZipFile(range_archive) as source:
        members = [item for item in source.infolist() if item.filename == spec["sourceRangeMember"]]
        require(len(members) == 1 and members[0].file_size == spec["sourceRangeMemberBytes"],
                "Western Oromo USFX member missing/changed")
        raw = source.read(members[0])
    require(sha(raw) == spec["sourceRangeMemberSha256"], "Western Oromo USFX member changed")
    validate_oromo_usfx(raw, chapters)


def put(directory, name, data):
    path = directory / name
    path.write_bytes(data)
    return {"name": name, "bytes": len(data), "sha256": sha(data)}


def build(spec, archive, work, source_notes_archive=None, source_range_archive=None):
    data = read_pinned_source(archive, spec)
    parser = (parse_bsb if spec.get("sourceFormat") == "bsb-tsv"
              else parse_bpm_core if spec["id"] == "por-bpm-20261008" else parse_vpl)
    chapters = parser(data, spec)
    results = {}
    licensing = sharealike_metadata(spec)
    if spec["id"] == "arb-vandyck1865-20261222":
        licensing = arabic_metadata(spec)
    if spec["id"] == OROMO_EDITION:
        verify_oromo_sources(archive, source_range_archive, spec, chapters)
    else:
        require(source_range_archive is None, "unreviewed source range archive")
    if spec["id"] == YORUBA_EDITION:
        source_notes = read_yoruba_notes(source_notes_archive, spec, chapters)
    else:
        require(source_notes_archive is None, "unreviewed source notes archive")
        source_notes = {}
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
            notes = source_notes.get((identity["bookId"], chapter))
            if notes:
                payload["sourceNotes"] = notes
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
    if spec["id"] == "arb-vandyck1865-20261222":
        licensing = arabic_metadata(spec)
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
    parser.add_argument("--notes-archive", type=Path, help="Local exact publisher USFX archive (reviewed Yoruba edition only)")
    parser.add_argument("--range-archive", type=Path, help="Local exact publisher USFX archive (reviewed Western Oromo edition only)")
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
    notes_archive = args.notes_archive
    if spec["id"] == YORUBA_EDITION and notes_archive is None:
        notes_archive = args.work / "source-notes.zip"
        if not notes_archive.exists():
            part = notes_archive.with_suffix(".part")
            subprocess.run(["curl", "--fail", "--location", "--proto", "=https",
                            "--retry", "4", "--connect-timeout", "20", "--max-time", "180",
                            "--max-filesize", str(spec["sourceNotesArchiveBytes"]),
                            "--output", str(part), spec["sourceNotesUrl"]], check=True)
            part.replace(notes_archive)
    range_archive = args.range_archive
    if spec["id"] == OROMO_EDITION and range_archive is None:
        range_archive = args.work / "source-range.zip"
        if not range_archive.exists():
            part = range_archive.with_suffix(".part")
            subprocess.run(["curl", "--fail", "--location", "--proto", "=https",
                            "--retry", "4", "--connect-timeout", "20", "--max-time", "180",
                            "--max-filesize", str(spec["sourceRangeArchiveBytes"]),
                            "--output", str(part), spec["sourceRangeUrl"]], check=True)
            part.replace(range_archive)
    results = build(spec, archive, args.work, notes_archive, range_archive)
    if args.publish:
        publish(spec, args.work, results)


if __name__ == "__main__":
    main()
