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
