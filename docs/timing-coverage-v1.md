# Word timing v1: text coverage audit (2026-12-30)

**The timing release is not a complete Bible transcript.** All 1,189 chapter audio assets and chapter timing files are present, and waveform timebase alignment was originally verified for each chapter. That does not validate the coverage or accuracy of the precomputed upstream word arrays.

## Reference and scope

- Official publisher [BSB downloads](https://berean.bible/downloads.htm), current third printing, [public domain text](https://berean.bible/terms.htm). Exact downloaded [TSV text](https://bereanbible.com/bsb.txt), SHA-256 `2ac3af1de52d4e68261cba91d85c320b7eadc6560e830d99e591767b8ff5ca96`, 66 books, 31,102 verse IDs.
- Original [BSB-publishing/bsb-align](https://github.com/BSB-publishing/bsb-align/tree/bdb859afc427b215b78e12ee4a7798c32b7b91e0/output) pinned commit `bdb859afc427b215b78e12ee4a7798c32b7b91e0`, 1,189 chapter word arrays. The [v1 transform](https://github.com/Persie0/bible/blob/1bb3065cd1ade437d2b6755d23c4052e36028918/tools/timings.py) shifts/clamps audio times, copies each word/verse identity unchanged, and does not fill missing transcript words.
- This is a comparison of the exact source arrays to the current text edition, not an independent download of all 1,189 release assets or a manual audio transcription. The actual published [Genesis 1 asset](https://github.com/Persie0/bible/releases/download/bsb-timings-ot-v1/BSB_01_Gen_001_H_words.json) was independently downloaded and matched GitHub's SHA-256 `ac9101abb710f3063206fa4dde67e7b0b8b13c995bfdf3ee6bdc69ac66b31619`. Its verses 3, 6 and 8 have truncated text relative to the official reference, confirming that the upstream omissions carry into v1.

## Results

| Metric | Count |
| --- | ---: |
| Chapter arrays present | 1,189 |
| Official reference verse IDs | 31,102 |
| Timing source verse IDs | 30,586 |
| Official verse IDs absent from timing source | 516 |
| Official normalized word tokens | 728,357 |
| Timing source normalized word tokens | 553,340 |
| Maximum ordered exact token matches within each verse | 527,551 (72.43% of official reference) |
| Official normalized tokens unmatched in timing source | 200,806 (27.57%) |
| Timing source tokens unmatched in official reference | 25,789 |
| Exactly equal normalized verse sequences | 16,032 |
| Official verses with differing timing sequences | 14,554 |
| Chapters with official tokens unmatched | 1,173 |

These are text-comparison counts, not a measured audio error rate. The reference is current third printing; differences may include edition changes, punctuation/tokenization and verse numbering. A matched token may still have the wrong time. A mismatch does not prove that the narrator omitted a word.

Three sample chapters:

| Chapter | Official tokens | Timing source tokens | Ordered matches |
| --- | ---: | ---: | ---: |
| Genesis 1 | 749 | 681 | 681 |
| Psalm 119 | 2,294 | 1,210 | 1,208 |
| John 1 | 939 | 736 | 730 |

[Machine-readable chapter counts](timing-coverage-v1.json) use exact book/chapter IDs and report official and timing word counts, matches, unmatched counts and missing verse IDs. They are diagnostic metadata, not an alternate word timing set.

## Method and safe app integration

Parse the publisher's tab-separated verse text and exact upstream word arrays. For each identical USFM book code, chapter and verse number, normalize text using NFKC, Unicode casefold, normalize curly apostrophes, remove apostrophes within words, and split punctuation and dashes. Count the longest common subsequence of normalized tokens within that verse, without permitting cross-verse matches. Empty/missing verses and unmatched tokens are counted separately. LCS gives a maximum number of ordered matches, not a unique word mapping where repeated words occur.

For a Bible reader, render the complete pinned official BSB verse independently from the timing JSON. Match timing records to that edition's text at verse level. When a token is missing, ambiguous or suspect, keep the full display text and skip the unreliable highlight (or show verse-level/no highlight). Do not reconstruct scripture by joining timing strings or simply highlight the next display token after a missing word. Confidence scores and unusually long intervals are separate checks; high scores alone do not ensure correct boundaries.

The underlying compressed MP3s and v1 timing files remain unchanged. A future corrected timing version should align against a verified narration edition and use a commercially compatible alignment method plus manual listening QA before publication.
