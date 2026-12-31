# Verified Western Oromo 2022 Latin-script text edition — source and range verification

Source: [eBible edition metadata](https://ebible.org/details.php?id=gaz), [full issuer copyright notice](https://ebible.org/gaz/copyright.htm) dated 2025-05-02, [Digital Bible Society Latin-script catalogue](https://arc.dbs.org/data/scripture/GAZBIBL/index.html). Original *Kitaaba Qulqulluu, Biblica® Hiikkaa Ammayyaa Banamaa Haaraa, Loqoda Dhiʼaa*, Biblica® Open New Oromo Contemporary Version™, Western, copyright © 2022 by Biblica, Inc. Publisher expressly grants CC BY-SA 4.0, preserves source attribution and same license, change disclosure. This is Western/West Central Oromo in Latin script (source ISO 639-3 gaz), not Ethiopic script or other Oromo dialects. Edition ID `gaz-nocv2022-20250502`; language tag `om-Latn-ET` (Western Oromo exact edition label and installed compatible local Oromo voice, never remote/alternate dialect). Elected as one next high-relevance audience candidate, not confirmed global rank.

The Ethiopian Statistics Service [2007 national census](https://ess.gov.et/wp-content/uploads/2007/09/Population-and-Housing-Census-2007-National_Statistical.pdf), table 3.2 mother tongue and 3.3 religion, and [Oromia census publication](https://drs.ess.gov.et/server/api/core/bitstreams/74ab7229-eaf0-46e7-ac1f-5c889ea1d9f4/content) give separate historical language/religion evidence. Oromia has a substantial Christian population; no exact West Central Oromo/Christian cross-tabulation or current worldwide ranking inferred from ethnicity or region.

## Exact primary source pins


| Source file | Bytes | SHA-256 |
| --- | ---: | --- |
| [gaz_vpl.zip](https://ebible.org/Scriptures/gaz_vpl.zip) | 4522824 | `052547fda9bc2768a555809cdf29d179031e51aaea8c6aa17324f228cf0d5829` |
| gaz_vpl.txt | 4690378 | `08046617a2d6bccba3a372a5500cb7daea71f35ebabf0318daa705306cee47b1` |
| gaz_vpl.xml | 5312449 | `5af178b293863a8e136cded6e46843123cefbd3d5a2746053931bbbc2d766309` |
| gaz_about.htm | 7582 | `e0587f9f0b6394afb26bd0f30733070013cf88553a38479893d8e987b015083b` |
| copyright.htm | 8119 | `18df33891ec9ba956a23eddf5066cceff83cac61bee76a663cf1f9959e96d324` |
| [gaz_usfx.zip](https://ebible.org/Scriptures/gaz_usfx.zip) | 1692440 | `58dd57a94710dabbf309753b5f39ee503e7e96819bc41bb4953d100d8b4512b4` |
| gaz_usfx.xml | 6692223 | `ed2b05b3d5844893e5596f5ca914c5b0019ea3f672967ca6a05ccfa4e16edecf` |

Files dated 2025-05-02; generated VPL/USFX exports 2026-12-25. Exactly 66 books, all 1,189 expected chapter identities, 31,102 unique nonempty text rows; no NUL/replacement/whitespace anomalies. Ordered compact UTF-8 array `[USFM book,chapter,verse,text]` SHA-256 `d7b70ae6f7e6acd1e23d011fe20ff5e5092287ddc1a8d2ff6cf863a696c7435b`. This is a row inventory, not number of covered verse labels.

Only departures from BSB chapter row count: 3 John 1 has 15 (versus 14); Matthew 2 has 22 text records (versus 23) because **verse numbers 5–6 are one publisher-attested combined source record**. VPL TXT keys it as 5 and continues at 7. VPL XML explicitly marks the same single record with `b="MAT" c="2" v="5-6"`; independent USFX explicitly marks `<v id="5-6" bcv="MAT.2.5"/>`. This is the sole source range. All USFX marker keys exactly match VPL first-number IDs. The exact combined source text is 279 UTF-8 bytes, SHA-256 `1a75df136ff62859940d36037ab402ec4c71b05059f620e305ee66e989112aac`. Do not split, duplicate, invent or treat the second number as an omitted verse. Actual 31,102 text rows cover 31,103 numeric verse labels because of this one combined record.

All 36 TXT/XML text differences are solely publisher editorial bracket boundary formatting: 18 exact insertions of ` [` at the end of one TXT record and 18 closing `]` in later TXT records. Preserve the pinned TXT wording including these original bracket characters. Remaining 31,066 strings exactly match XML after removing only XML framing whitespace; the combined 5–6 text itself matches exactly.

Chapter data schema: for this exact edition alone, exact Matthew 2 row `{"verse":5,"verseEnd":6,"text":"<unchanged full pinned source row>"}`. Every other row of this edition and every previous edition stays unchanged. Exact permitted main record IDs for Matthew 2: 1,2,3,4,5,7,8,...,23. Verify independent XML and USFX exact range marker and all source identities before publication, pin combined text hash and reject any other range, second row for 6, missing combined row, changed endpoint or unapproved key. Do not reuse omission-note policy because there is no absent verse content and no synthetic note is appropriate.

App preflight must validate only fixed edition/book/chapter/range identity; display 5–6 visibly, read the combined text once, map both numbers to the same canonical row where needed, do not fabricate timing intervals, and continue reading at 7. Existing Yoruba source annotations, Cebuano omission, all prior text assets, manifests and bundles must remain byte-identical. No prerecorded audio or timing is included.

## Separate prospective audio

The [Open.Bible Davar audio catalogue](https://www.open.bible/bibles/oromo-biblica-audio-bible) cached listing identifies CC BY-SA and OT/NT MP3s plus timings. Current direct page reports Project Not Found. The [YouVersion separate Oromo recording copyright notice](https://www.bible.com/audio-bible/3725/GEN.1.NOCV) explicitly grants this recording CC BY-SA 4.0, phonogram ©/℗ 2023 Biblica, Inc. and Davar Partners International; names Western translation text copyright © 2009, 2020, 2022 Biblica. Edition is distributed in both Latin and Ethiopic scripts; the actual text on these platforms is not presumed byte-identical to this pinned 2025 VPL export. A secondary CC BY-SA distributor's advertised archive page returned HTTP 403, not bypassed. No actual source audio archive/timing file access or verse alignment has been verified, no recording downloaded. Preserve local Oromo TTS fallback only until actual authorized archive, exact matching text/revision, timings, compression quality and complete recording coverage verified. The recording rights source is promising for a distinct future workflow.
