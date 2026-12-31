# Bib Sen An Haitian Creole — separately licensed chapter recordings

Text edition `hat-bsa2023-20261229`; separate recording release edition `hat-bsa2023-audio20261229`. Neither the existing text assets nor their manifests are modified by this workflow. The new recording manifest identifies the exact text edition and its published OT/NT manifest checksums; audio-only chapter records have measured duration and `timing: null`. It must not be interpreted as verified verse alignment.

## Source and rights

[Open.Bible's Haitian Creole Bible audio product](https://open.bible/bibles/haitian-creole-bible) revision 1 dated April 27, 2024 explicitly offers OT and NT MP3 recordings, copyright © ℗ 2017–2024 Ron Smith, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [YouVersion independently identifies the same phonogram rights](https://www.bible.com/audio-bible/3821/EST.2.BSA). The [exact eBible recording archive](https://ebible.org/hatbsa/mp3/hatbsa_mp3.zip) identifies Bib Sen An, the 2023 Haitian Creole text translation, © 2017–2023 Ron Smith, contributor Felix Nixon, source revision 2026-12-29 and separate text license CC BY-SA4 in its `copr.htm`. The phonogram grant applies to the OT/NT MP3 product; the underlying text license alone would not grant recording permission. The actual archive and its revision are pinned; narrator identity is not specified. No music is added or generated, the original recording is transcoded, and the derivative is distributed under CC BY-SA4 with original rights and conversion disclosure. No endorsement implied.

| Evidence | Pin |
| --- | --- |
| Source archive size | 1,601,172,485 bytes |
| Source archive SHA-256 | `12f1cbb86b1d3ffda163a007256b0738e73e4f5b135e9c875409de66fe8fc9cd` |
| Source ETag | `"6b335061-5f6ff405"` |
| Source last modified | 2026-12-29 06:17:05 UTC |
| Central directory + EOCD SHA-256 | `d97813da5d21b2b904ebaf34697fa988bfa5b69954cc301f284a24d5a9b1185d` |
| Original copr.htm SHA-256 | `0c36b90041df7c84b402b8ee2be6404a168490a653cd8da644c466960e4ce7c1` |
| Exact canonical inventory SHA-256 | `4ae0ec4c6e32dd60730bd18e84bea56c1df9b8ace471a6cf93ff58032a6ffed8` |

The actual ZIP central directory has 1,194 entries: 1,189 MP3s and five ancillary items. The archive is verified against its exact length/hash, directory hash, all 1,189 source filenames, compressed and uncompressed sizes, CRC32s, local header offsets, and original copyright member hash. No ancillary scripts or other files are executed or published. No selective extraction of musical accompaniments is performed.

Three publisher filename defects have exact reviewed canonical mapping:

- 1 Chronicles 20: `13020I_KWO_20.mp3` missing separator; CRC32 `89ee2d43`, 664,464 bytes; original SHA `a803cff0d9e8935e63da775b07b34eedf95d4bb40bb9f2cb96fb54522a348ed2`.
- Esther 2: `17001_EST_2.mp3` stale numeric prefix; CRC32 `a075c31b`, 1,931,328 bytes; original SHA `7f0cac09afe3cebaa1b7378f49fa3c51308238b09c47abb5510e7063711283fb`.
- Micah 7: `33006_MIC_7.mp3` stale numeric prefix; CRC32 `a1ae536f`, 1,433,736 bytes; original SHA `3ce0458ef1b5e844ab46a9646103feafa1fa97d5a97986648cb9b33df4d49b99`.

Independent sample recognition (see [text and audio research](haitian-bsa2023-text.md)) identifies spoken chapter title and approximate first/last portions for all three and Genesis1/Revelation22. The Haitian-specific offline ASR retrieves all three anomaly chapters #1 among the 1,189 text chapters without reference prompts or transcript filtering. Its substantial word errors and other sample limitations preclude claiming verbatim correspondence or authentic verse timing. Chapter-only audio is the intended delivery. Local Haitian Creole TTS remains a fallback when a recording is unavailable.

## Pipeline

- Retrieve only the exact pinned archive, using the source ETag as a conditional request and refusing changed size/hash.
- Verify every source member identity and archive copyright notice. Extract only MP3 bytes for a single chapter into each temporary directory; read via ZIP's CRC validation, never extract arbitrary paths or execute metadata.
- Reuse the repository's tested BPM gapless conversion: 24 kbps CBR mono MP3 at 22.05 kHz. Validate positive duration, exact decoded sample count including disclosed terminal encoder padding, non-silent correlated decoded PCM, source and output cryptographic digests; fail closed for corruption or ambiguity. Per-chapter manifest stores exact original source name, CRC, bytes, SHA, compressed size/hash, measured duration, original and output sample counts and correlation.
- Release only on explicit manual workflow dispatch with publication selected, or a separately committed exact publication trigger file, and only from this repository's main. The path-scoped push workflow listens only to `.github/release-triggers/hat-bsa2023-audio20261229.json`, not candidate code, audio index, docs, or any app-store workflow. Do not include the trigger file in the candidate code merge. The separate trigger must be committed only after both immutable public text manifests are independently verified. Exact trigger bytes bind schemaVersion 1, action publish, the recording and text edition IDs, original archive SHA and both text manifest SHAs. Validate those public text assets before build and again before creating either OT/NT draft. Separate OT (929 chapters + manifest) and NT (260 chapters + manifest) releases respect the GitHub 1,000-asset cap. Existing public releases cannot be overwritten; upload reconciling requires strict exact digest, size, state, and managed release identity. Both draft inventories must pass before publishing either.
- No verse or word timestamps are generated; `timing` is null. Decoder and checksum verification do not establish spoken wording authenticity beyond reviewed evidence.

## Full local preflight results (no publication)

All 1,189 source chapters decoded and converted successfully, 929 OT and 260 NT, using FFmpeg 7.1.6/LAME and the proven 22.05 kHz mono 24 kbps CBR conversion. An independent second pass verified every original source MP3 CRC/bytes/SHA directly from ZIP, every output MP3 byte size/SHA/profile/duration, all 1,189 unique chapter identities, exact measured output sample counts and absence of timing. All five earlier independent sample encodes, including the three filename exceptions, were byte-identical to their full-build outputs.

- Uncompressed original MP3 members: 1,842,410,290 bytes; output MP3 chapters: 1,166,923,520 bytes (36.663% smaller; ZIP itself is 1,601,172,485 bytes).
- Output total measured duration: 108.006906 hours. Decoded aligned PCM correlation min/mean/max 0.969921 / 0.994636 / 0.997643. 87 chapters needed a bounded zero terminal tail; maximum 46 samples (2.09 ms); no speech was trimmed.
- Local OT manifest: 590,530 bytes, SHA-256 `b589fb43b8b84690d9a0966d3387cc91c16ab34e2fa7d9a9e17bbe0c92173ee6`.
- Local NT manifest: 166,939 bytes, SHA-256 `662aba3b27eae38acbc725f796e186ac8303908069a5d86e7cfd6d6ac3e967c2`.
- Full test suite: 133 tests passed, including 9 new recording-source, filename, provenance, fail-closed archive/release and actual encoding tests.
- These are local preflight hashes, not public release claims. The CI runner's FFmpeg build may differ from the locally installed Debian FFmpeg, so the manifest records the observed encoder runtime version and codec-library versions; actual public manifests and every asset must be independently verified against the CI-produced inventory before application exposure. Existing public releases are immutable and partial drafts with different bytes fail closed. No recorded verse/word timing is generated.
