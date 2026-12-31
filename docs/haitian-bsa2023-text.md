# Haitian Creole — Bib Sen An, 2023 update

Edition `hat-bsa2023-20261229` (`ht-HT`, Haitian Creole, not French) is pinned to the publisher's 2026-12-29 digital source of Bib Sen An. [eBible source metadata](https://ebible.org/details.php?id=hatbsa) and [full copyright notice](https://ebible.org/hatbsa/copyright.htm): copyright © 2017–2023 Ron Smith, translated by Ron Smith, contributor Felix Nixon. The publisher grants [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) including redistribution in any format, original attribution, disclosure of changes and ShareAlike. Our text-only JSON/gzip format conversion retains the exact publisher VPL words, punctuation and verse numbering. All redistributed text assets are under CC BY-SA 4.0; no endorsement, image or audio license is inferred from this text grant.

The [UK government 2024 Haiti language factfile](https://assets.publishing.service.gov.uk/media/65f31bf09d99de001d03df19/Haiti_toponymic_factfile.pdf) identifies Haitian Creole as the principal national language and gives a 2021 national population of 11.5 million. [PAHO country profile](https://www.paho.org/sites/default/files/2020-09/MentalHealth-profile-2020%20Haiti_Country_Report.pdf) likewise identifies Creole as the more commonly spoken official language. These sources establish a substantial potential audience, not its exact Christian-language intersection or worldwide rank.

## Pinned primary source

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| [hatbsa_vpl.zip](https://ebible.org/Scriptures/hatbsa_vpl.zip) | 4267450 | `6a48e9fbb7e6c6302c60cb35cc5e0ad06f3031c56a5cccc42659f3b63037b621` |
| hatbsa_vpl.txt | 4202330 | `c423f2e43fd8a159135a6b1f43756f202ba6ed6a74eba304dc7f5cbf57d9f4b7` |
| hatbsa_vpl.xml | 4824455 | `f84852eb835a8b74bf6c0ea0021fe1b5fbb7e8ce5be908c933bb1d8aab62e3fe` |
| hatbsa_about.htm | 2543 | `50cdb83c6674ca366fa16bcb3d911d3afb956f6cc70157ff4a4b41c1a7874c98` |
| copyright.htm | 2833 | `d1920e39ca02bb332875c01601b6e8596a6764c12812e0a5718b2685f0e25ea2` |
| [hatbsa_usfx.zip](https://ebible.org/Scriptures/hatbsa_usfx.zip) | 1922932 | `0824c7e4d060344982912e2115b65c6b1213936029451abdac8816d428ada18a` |
| hatbsa_usfx.xml | 7536415 | `623dcdac77501d8bc921ba25a16a2d3d6d252b2cb887449597243cfb591ac68d` |

Both source archives and embedded notices are pinned, source revision 2026-12-29 (ZIP member timestamps reflect timezone representation). The text coverage is the 66-book Protestant canon, all 1,189 chapter IDs and 31,103 consecutive unique nonempty verse records, with no gaps, duplicates, blank records, replacement characters, or artificial verses. All 31,103 TXT strings exactly match XML after removing only XML framing whitespace, and all 31,103 ordered USFX verse-marker IDs match. The USFX includes one additional unnumbered INT introduction; the publisher's canon-only VPL does not include that publication front matter and it is not a Bible chapter or verse. 3 John 1 has 15 source verses, not 14. Exact compact UTF-8 row inventory SHA-256 `e912416162aa8ad9f3a5f0d3f15d826354ea262e82c0cfab73cb4c47a4c1517c` over `[USFM book,chapter,verse,text]` records. Source spelling, accents and punctuation are not normalized.

## Separate audio research; text first

[Open.Bible's Haitian Creole audio product](https://open.bible/bibles/haitian-creole-bible), revision 1 dated April 27, 2024, identifies the same translator and separately grants the phonogram copyright © ℗ 2017–2024 Ron Smith under CC BY-SA 4.0 for OT and NT MP3s. [eBible audio listing](https://ebible.org/hatbsa/mp3/) also identifies Bib Sen An and the CC BY-SA text notice. The actual [audio ZIP](https://ebible.org/hatbsa/mp3/hatbsa_mp3.zip) is 1,601,172,485 bytes (last modified 2026-12-29). A bounded HTTP range read of the official ZIP central directory revealed 1,194 entries: 1,189 MP3s and five ancillary metadata/style files. No whole audio ZIP downloaded; inventory verified using the first two book digits and final chapter suffix. Three source filenames have defects: `13020I_KWO_20.mp3` omits an underscore; `17001_EST_2.mp3` and `33006_MIC_7.mp3` have stale numeric prefixes. These have candidate identities 1 Chronicles 20, Esther 2 and Micah 7, respectively. All chapter labels reconcile at the inventory level; actual spoken contents must be independently checked before use.

The ZIP's included copyright member `copr.htm` identifies this exact Bib Sen An 2023 translation, copyright © 2017–2023 Ron Smith, source revision 2026-12-29 and CC BY-SA4 text license; its uncompressed SHA-256 is `0c36b90041df7c84b402b8ee2be6404a168490a653cd8da644c466960e4ce7c1`. Recordings have their separate 2017–2024 phonogram notice above. The version and chapter-label evidence is strong, but the date of the spoken source and full verbatim audio alignment are not independently established.

Five chapter recordings were individually downloaded, matched the ZIP directory CRC32 and uncompressed bytes, and decoded without FFmpeg errors (MP3, 24 kHz mono). They are not yet published or advertised as verified readings:

| Source name | Duration s | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| 01001_JEN_1.mp3 | 365.664 | 1724880 | `3cf8b75f4fc1370d68041e89e91aec36bfd129b7f6c4f9b98403219d9dbaa593` |
| 13020I_KWO_20.mp3 | 137.496 | 664464 | `a803cff0d9e8935e63da775b07b34eedf95d4bb40bb9f2cb96fb54522a348ed2` |
| 17001_EST_2.mp3 | 392.040 | 1931328 | `7f0cac09afe3cebaa1b7378f49fa3c51308238b09c47abb5510e7063711283fb` |
| 33006_MIC_7.mp3 | 307.728 | 1433736 | `3ce0458ef1b5e844ab46a9646103feafa1fa97d5a97986648cb9b33df4d49b99` |
| 66022_REV_22.mp3 | 269.688 | 1118304 | `0bf62c1ab2dc76291b3d320050e785a2a1eae05b3ef0302b69a7e6f19cfb8e84` |

No audio or timing is included in the text release. Compatible local Haitian Creole device TTS is the fallback, never French or remote service. A distinct recording release requires explicit recording attribution, verified content/revision and chapter mapping, full decode and compression checks, and authentic timing source or alignment. Never fabricate verse timestamps.

## Local sample verification

The ZIP central directory plus EOCD (102,814 bytes, bounded range read) has SHA-256 `d97813da5d21b2b904ebaf34697fa988bfa5b69954cc301f284a24d5a9b1185d`. Canonical mapping verified 1,189 unique chapter IDs and consistent distinct book labels using the book prefix and chapter suffix, strict three-filename exception list above. The corresponding canonical inventory JSON (original names, canonical IDs, source CRC32/size, compressed size and offsets) SHA-256 `4ae0ec4c6e32dd60730bd18e84bea56c1df9b8ace471a6cf93ff58032a6ffed8`. Original filename CRC32/size for exceptions: 1 Chronicles20 `89ee2d43`/664464, Esther2 `a075c31b`/1931328, Micah7 `a1ae536f`/1433736.

Independent offline Whisper base Haitian ASR (not prompted with Scripture text) recognized each of the five chapter titles and corresponding first/last portions, including all three filename defects. It produces substantial French-influenced spelling and recognition errors, so this is not evidence that every spoken word or individual verse boundary matches this source revision. A second [MIT Haitian-specific Whisper small model](https://huggingface.co/YassineKader/faster-whisper-small-haitian) independently ranked the original three filename exceptions and Genesis 1 first among all 1,189 corpus chapters, and Revelation 22 seventh (degraded by repetitive hallucination); after a reference-independent repeated-token segment filter, all five expected chapters ranked first (cosine 0.944–0.977). Normalized transcript/source word edit ratios 0.285–0.497 still preclude exact alignment. This does not establish that later revision wording is spoken verbatim. Full verbatim alignment and authentic verse timings remain unverified.

Five local compression previews use the repository's tested BPM approach, 24 kbps CBR MP3, 22.05 kHz mono. All five two-run encodes byte-identical; source 6,872,712 bytes to 4,418,791 bytes (35.7% smaller), aligned decoded PCM correlation 0.984882–0.995699; original speech sample counts exact after disclosure of 34 terminal encoder-padding samples only for Micah 7 (1.54ms). Compression previews are not published. Distinct recording publication can preserve chapter-only audio, measured chapter duration and CC BY-SA4 phonogram attribution; verse/word timing must stay null unless real alignment is verified.
