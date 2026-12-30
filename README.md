# Berean Standard Bible audio

Compact, individually downloadable chapter recordings of the Berean Standard Bible, narrated by Barry Hays. Original narration from [AudioTreasure](https://www.audiotreasure.com/content/BSB/index.htm). The publisher [dedicates this specific audio to CC0 1.0](https://bereanbible.com/audio/); see the [terms](https://berean.bible/terms.htm) and [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Commercial reuse is permitted. No endorsement is implied. Chapter audio is transcoded, not rewritten.

## Release files

- [Old Testament](https://github.com/Persie0/bible/releases/tag/bsb-audio-ot-v1): 929 chapter MP3s
- [New Testament](https://github.com/Persie0/bible/releases/tag/bsb-audio-nt-v1): 260 chapter MP3s

Each release includes a `chapters.json` manifest with book number, chapter, file URL, source SHA-256, output SHA-256, length and duration. File names preserve the original source stem, e.g. `BSB_01_Gen_001_H.mp3`, `BSB_40_Mat_001_H.mp3`. Two releases keep each below GitHub's 1,000-asset cap. No ZIP of MP3s is needed.

Audio: MPEG Layer III, mono, 22.05 kHz, constant 24 kbps, optimized for spoken voice. The already-lossy original format is AAC stereo around 32 kbps; re-encoding is lossy, not a quality enhancement.

## Reproducible preparation

`source-index.json` records the size and exact chapter filenames, uncompressed sizes and CRC32 values obtained from the two official source ZIP central directories. The build downloads both archives, validates the indices and individual ZIP CRCs, converts with FFmpeg/LAME, validates codec/rate/channel count/duration and decodes each output to check for errors, then records cryptographic hashes. Source ZIPs and intermediate files are **not committed or released**. The workflow tests the script, uploads each MP3 and manifest individually to drafts, compares GitHub-reported SHA256 and lengths with the local manifest, and publishes only after both sets verify. Subsequent invocations will skip matching assets and refuse to overwrite unrelated or changed published files.

Local validation without publication:

```sh
python3 -m unittest discover -s tools -v
python3 tools/publish.py --work work
```

The 66-book Protestant Bible is represented; no additional deuterocanonical books or verse-level audio alignment is supplied.

## Word-level narration timings

AudioTreasure's M4A chapter pages and sampled original files supply audio, not embedded word timestamps. The separate [BSB-publishing/bsb-align](https://github.com/BSB-publishing/bsb-align) project contains automatic word alignment for all 1,189 chapters of the Hays narration. The exact upstream commit is `bdb859afc427b215b78e12ee4a7798c32b7b91e0`; its MIT notice is retained, and the original BSB text and Hays audio are CC0. We do not represent the automatic timing estimates as independently human-verified.

- [Old Testament word timing files](https://github.com/Persie0/bible/releases/tag/bsb-timings-ot-v1)
- [New Testament word timing files](https://github.com/Persie0/bible/releases/tag/bsb-timings-nt-v1)

Individual JSON files match the audio basename, e.g. `BSB_01_Gen_001_H_words.json` for `BSB_01_Gen_001_H.mp3`. Each has `book`, `chapter`, `verses` (verse number to ordered word records), `audio` (exact MP3 URL + SHA256), `reference` (upstream source, digest and waveform matching metrics), and `quality` (word count plus counts of low scores, very short/long intervals and boundary clipping). Each word has `text`, `start`, `end` in seconds from decoded audio start and the original `score` if provided. No separate word-level audio. JSON is compact UTF-8. These estimates can highlight approximate word/verse position, but low-confidence or unusual durations warrant caution. Playback libraries should respect MP3 gapless metadata. No exact timing claim for a word that wasn't spoken or an unmatched text variant.

**Important: the timing JSONs are not a complete scripture transcript.** A [text-coverage audit](docs/timing-coverage-v1.md) of all 1,189 pinned upstream chapter arrays found maximum ordered exact matches for about 72.43% of the current third-printing BSB reference tokens (516 reference verse IDs absent). Edition differences may contribute; this is not an audio error rate. Use the complete [official BSB text](https://berean.bible/downloads.htm) separately for display and highlight only reliably matched words. See the [chapter-level machine-readable diagnostics](docs/timing-coverage-v1.json).

The timing workflow checks every chapter against the exact published MP3 asset digest and the original Hays recording downloaded from the publisher. A consistent multi-window waveform offset transfers the timestamps to the compressed audio's decoded timebase; failing audio/duration/schema checks are excluded and explicitly listed by `timing-index.json`, not substituted with guessed times. The per-chapter release manifests record matching statistics, quality and file hashes. Source and intermediate audio are not released a second time.
