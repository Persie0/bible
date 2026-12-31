# Yoruba Open Yoruba Contemporary Bible (2017) — CC BY-SA 4.0

## Edition, rights and source distinction

The issuer's [Open.Bible text page](https://www.open.bible/bibles/yoruba-biblica-text-bible), [edition metadata](https://ebible.org/details.php?id=yor) and [full bilingual publisher notice](https://ebible.org/yor/copyright.htm) dated 2025-06-25 identify *Biblica® ní oore ọ̀fẹ́ láti lo Bíbélì Mímọ́ ní Èdè Yorùbá Òde-Òní™* / *Biblica® Open Yoruba Contemporary Bible™* (2017), copyright © 2009, 2017 by Biblica, Inc. The issuer expressly grants [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) permitting redistribution subject to original source/copyright attribution, clear disclosure of format changes and the same license. The required attribution and original Yoruba and English copyright wording are retained in each standalone chapter, manifest and release. Publisher mark identifies the original source only. No added image, logo, audio, endorsement or other trademark rights are granted. Keep redistributed text/source annotations independently available under CC BY-SA without DRM restrictions.

**This is the publisher's 66-book Protestant canon VPL text with original verse identities, plus the 16 specific original publisher annotations on omitted numbered verses.** The publisher VPL intentionally excludes its headings, formatting and footnotes. We preserve only the selected USFX source annotations about the 16 absent numbered verses because they explain the original verse numbering; this is not a full collection of all publisher footnotes. No omitted main-text verse is inserted, translated, replaced, renumbered, or synthesized. Selected notes remain clearly separate original source annotations, not canonical verse text, not additional narrated verses.

## Exact publisher source and evidence

- [Official VPL ZIP](https://ebible.org/Scriptures/yor_vpl.zip) 4,754,123 bytes SHA-256 `6d932652682f72ee843e92a7d865124e9792cfa463ef52e7f4dcb5e725bf185f`; generated 2026-12-25 from source files dated 2025-06-25. `yor_vpl.txt` 5,619,607 bytes SHA-256 `1b1392a2eb8db604dd73f222e3b9e50937c3f9b38fa221a442c08bb6034d5dff`; `yor_about.htm` 6,857 bytes SHA-256 `f1c15cd3801e78cdafb987b53a8d91dd6b837d7342d2ae92273989092ff7030a`; separately retrieved full copyright.htm 7,426 bytes SHA-256 `ce95949f73e9db3795290ad810ec9e505f1d29fecb3c5c45ffc1c95c547c5409`.
- `yor_vpl.xml` 6,241,413 bytes SHA-256 `60295776c127ff4219058735feb2cf6842b570ed665e1df7fe7fe77cce1b3274`; all 31,087 ordered identities after existing standard aliases and all 31,087 texts exactly match the VPL TXT (only XML framing whitespace trimmed). No Unicode normalization within verse text.
- [Official USFX ZIP](https://ebible.org/Scriptures/yor_usfx.zip), 1,734,795 bytes SHA-256 `2dcc98530380e078981fe3ec2e33dc97b2af5eee7ddaba13c045b46535470970`; exact `yor_usfx.xml` 7,532,047 bytes SHA-256 `33b02359b7fe968317869da52b2cf2075dc37927bd6097556b5d7827eb5791b5`. Independent USFX all 66 book IDs and 31,087 individual main verse markers exactly match the VPL identity order. The selected `f` elements attached to the preceding verses each contain a concrete `fr` source reference and an `fv` numbered reference to the omitted verse. The publisher notes explicitly describe other manuscript readings; no missing text is inferred.
- All 1,189 expected chapter identities, 31,087 unique nonempty source rows, no NUL or Unicode replacement character. The sole departures from consecutive internal numbering are the following exact 16 source-attested IDs (15 chapters). 3 John 1 has 15 source verses instead of 14 in BSB. All other chapter verse counts match BSB. The publisher's 31,087 main-text row count is not a claim of identical contents to BSB or any other edition.
- Ordered compact UTF-8 array `[USFM book, chapter, verse, text]`, JSON without trailing newline, SHA-256 `f70b43df39155f3bbd714dddfaeb710c685dd1b4c9573c069a3aab9eedcda734`. Selected note records compact array `[USFM book, chapter, afterVerse, omittedVerse, text]`, JSON without trailing newline, SHA-256 `209cd010480be8f4cc00b3a8588cfa37055519c0e32d3aa671cbced85bdf2e0f`. Note `text` is the complete original USFX element textual stream in order, preserving line breaks, punctuation, and whitespace; XML markup is not reproduced. Each chapter JSON is authenticated by its exact manifest hash/size.

## Reviewed omission and source-note inventory

Each affected chapter alone has an additional `sourceNotes` array of `{afterVerse, omittedVerse, text}` objects in original order. The canonical `verses` array retains exactly the matching publisher numbered text rows. Display notes distinctly and never read them by TTS or count them as the missing main-text verse. For example, Mark 9 has two distinct source notes, after verse 43 and verse 45; the main-text sequence is 1–43, 45, 47–50. The Acts 24:6 note also references verse 8; preserve that complete original note without inserting or replacing canonical verse 8.

| Chapter | After verse | Absent source ID | Note text bytes | Note text SHA-256 |
| --- | ---: | ---: | ---: | --- |
| MAT 17 | 20 | 21 | 188 | `d9c602fb7c115654f08f4fe29741a3539d1b7661819c0d8bcefc73f739c0ab4c` |
| MAT 18 | 10 | 11 | 162 | `f4a313dd31261f48532b0c43ae410d809d0de8c774a826865162a23b36710804` |
| MAT 23 | 13 | 14 | 332 | `6cd787934e9f59b46138b672e7767431d50db1504072611be1227a51c055100b` |
| MRK 7 | 15 | 16 | 161 | `4ed449baf867ca6d7082ab228aa234e9aa797719bf124ee33f6761496ac2021c` |
| MRK 9 | 43 | 44 | 171 | `529562c8e280c440cd0ef537b9b7d27031eda703d90732f6488395e36a163a69` |
| MRK 9 | 45 | 46 | 171 | `edd7275ca5d706f70eb4ee072ad4710e66cbc77352d1427fad99e392fe78a771` |
| MRK 11 | 25 | 26 | 248 | `c5badf550063c1af07042b5ea4c59af395d9fd04889ce04e82ec743030705164` |
| MRK 15 | 27 | 28 | 220 | `a0d237fbc41ada839377e38aeeec17c619b58fbbed04be9779c108ef9e2224c7` |
| LUK 17 | 35 | 36 | 203 | `c6d271fa4e8aa2a4fa4c6610c8be7db6ceb875b9721d73d72c7ac640c716fc25` |
| LUK 23 | 16 | 17 | 296 | `e320762f394f980cdba3a347486026603673e559fccc0bd41f183457b8d1f2a2` |
| JHN 5 | 3 | 4 | 448 | `a484858b23f130721dfc1d9c363d611edfc4be85dea16ed7663f8e52f0a94776` |
| ACT 8 | 36 | 37 | 284 | `6806ac1533b93c92f5d9c271f6f8cb059545ff0ed2fbbb94baaf0ebe6e1531da` |
| ACT 15 | 33 | 34 | 126 | `315abbabfa99f3189724eb5676f6579e642a615d1353fc44065b6655e17b7887` |
| ACT 24 | 6 | 7 | 332 | `9fe28bdf028083ad151cf62b411ba247cbce79cdde7161c6e43fa6784c520327` |
| ACT 28 | 28 | 29 | 209 | `271bbd5aeeb1674bf734720c8f17741bfc04342b299fc419784caa52aa9dc8c0` |
| ROM 16 | 23 | 24 | 199 | `92c19095921f49e965504e1db9c5c3a55b773439dc83096aa06a731f897ae548` |

## Build, immutable release and verification

- The validator permits only this exact publisher-pinned Yoruba edition's omission inventory and exact chapter sequences/ends, retaining Cebuano's existing separate strict exception and all ordinary consecutive-numbering checks. The workflow downloads and independently verifies both VPL and USFX archive hashes, exact member hashes/lengths and complete source markers before creating any chapter. It rejects changed/missing/duplicate notes, wrong source note reference or content, wrong chapter IDs, empty rows and other unexpected numbering. It does not construct an artificial blank verse. The notes are kept outside the main `verses` array.
- Five new regression tests were red against previous code and green after implementation; all **110 Python tests** pass (105 previous preserved). They cover exact license/edition/source pins, omission identities and chapter endpoints, unchanged typography, exact note source-marker/reference/content/ordering evidence, missing or tampered archive and standalone chapter/manifest/gzip/release identity. Two local builds plus a network-source CLI rebuild matched all chapter files, manifest hashes and bundle/registry; all fifteen prior editions regenerated byte-identical chapter JSON, manifests, gzip dictionaries and registry. The managed-draft transport protections remain unchanged. Actual remote publication and app playback/integration are independent verification steps.
- The scoped workflow only publishes this reviewed edition, and retains exact remote asset inventory/length/digest validation and existing immutable release policy. No other edition workflow is triggered.

| Testament | Release | Files | Manifest size and SHA-256 | Gzip size and SHA-256 |
| --- | --- | ---: | --- | --- |
| OT | scripture-yor-oycb2017-20250625-text-ot-v1 | 930 | 280692 bytes, `2af97b98eea13bb6febe9180a9059709916c27435b34f273868f14035c9d1063` | 1194781 bytes, `7073a09ce0d582feb53459bb640d429a4dea5da2fc8cde2ee7f2b44a9de901a7` |
| NT | scripture-yor-oycb2017-20250625-text-nt-v1 | 261 | 79647 bytes, `c4af6489c9ac050c40de243c2e24ce8d6c40e22880aa43521ef5406925673ec1` | 400812 bytes, `1e791f4cddb0a9031f968b4af3dfd8ba70e60cb72500f2efe4027ae17a79887b` |

Offline registry SHA-256 `57c23194e7913c8c73e4f77bee407929727971570ad3f558a125a7e308137ec1`. Build: `python3 tools/scripture_text.py --edition yor-oycb2017-20250625 --work build/yoruba`; for verified local sources use `--archive yor_vpl.zip --notes-archive yor_usfx.zip`. Bundle: `python3 tools/scripture_offline_bundle.py --edition yor-oycb2017-20250625 --work build/yoruba --output build/yoruba-bundles`.

## Narration

No independently cleared complete matching Yoruba recording, timestamps or spoken-text validation was established. No audio download or publication. Every chapter manifest has `audio: null` and `timing: null`. Optional local device TTS should use only an available matching Yoruba `yo-NG` or `yo` voice, clearly labeling synthetic narration. Never silently substitute unrelated language or send data to a remote voice; do not narrate publisher notes as verse text. No timing or physical-device voice-quality claim.
