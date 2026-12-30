# English — Berean Standard Bible, third printing

This is the publisher's exact, complete English original Scripture text, not a reconstruction from the older Hays recordings or automatically aligned word lists. The [Berean Bible download page](https://berean.bible/downloads.htm) identifies the edition, and the [publisher's terms](https://berean.bible/terms.htm) permit commercial reuse. The downloaded text itself explicitly dedicates the text to the public domain.

- Source: [official TSV](https://bereanbible.com/bsb.txt), 4,331,393 bytes, SHA-256 `2ac3af1de52d4e68261cba91d85c320b7eadc6560e830d99e591767b8ff5ca96`.
- Edition ID: `eng-bsb`, language `en`, 66 books, 1,189 chapters, 31,102 numbered verse records. The official text's 16 empty placeholders remain empty and must not be narrated or filled from another edition.
- Text format: schema 1 from [multilingual Scripture](multilingual-scripture.md); canonical USFM book IDs and numeric mapping, exact verse wording preserved after TSV reference separators, punctuation unchanged.

## Release files

- `scripture-eng-bsb-text-ot-v1`: 929 chapters + manifest.
- `scripture-eng-bsb-text-nt-v1`: 260 chapters + manifest.

| Manifest | Bytes | SHA-256 |
| --- | ---: | --- |
| OT | 253465 | `56804a2143e53efba75abe7a118e40bb7e3307f51c8e7ae3694c631901d442c7` |
| NT | 71214 | `190f02256d3185a77db1610d770629924cd692010d993c2d4c7d683de8d7fca1` |

`publish-bsb-text.yml` is scoped to the new English edition, not the existing Spanish or English audio and timing workflows. It runs on relevant main pushes or manual dispatch; manual validation defaults to no publication. Both drafts undergo exact remote asset inventory, length and SHA-256 verification before either is published. Existing nonmatching releases must never be overwritten. Local preparation:

```sh
python3 -m unittest discover -s tools -v
python3 tools/scripture_text.py --edition eng-bsb --work work/eng-bsb
```

The app may bundle the exact generated chapter files and manifests in two deterministic gzip dictionaries (filename → original UTF-8 bytes represented as a JSON string), using zero gzip modification time. The app verifies the compressed bundle hash and each chapter's independent release asset hash before use.

## Existing English recording and timing assets

Do not regenerate, overwrite, or relabel the existing published Barry Hays audio and BSB automatic word alignment. Existing [OT audio](https://github.com/Persie0/bible/releases/tag/bsb-audio-ot-v1) and [NT audio](https://github.com/Persie0/bible/releases/tag/bsb-audio-nt-v1) originate at [AudioTreasure](https://www.audiotreasure.com/content/BSB/index.htm) and were specifically dedicated to CC0 by the [publisher](https://bereanbible.com/audio/). Their audio manifests record chapter URLs, hashes and duration; MP3s are 24 kbps mono 22.05 kHz. Existing [OT timings](https://github.com/Persie0/bible/releases/tag/bsb-timings-ot-v1) and [NT timings](https://github.com/Persie0/bible/releases/tag/bsb-timings-nt-v1) come from [BSB-publishing/bsb-align](https://github.com/BSB-publishing/bsb-align), upstream commit `bdb859afc427b215b78e12ee4a7798c32b7b91e0` with MIT notice retained.

Those existing timings are automatically estimated against their specific audio reference, not exact verse timings for today's third-printing TSV. An independent ordered-token comparison of the existing alignment data with the new reference showed only 72.43% current-reference token coverage and 516 reference verse IDs absent. This does not measure a human listener's assessment of the complete recorded narration. Consequently the new text manifests set `audio:null`, `timing:null` and device TTS fallback, rather than representing an unverified text/audio pairing as synchronous. The existing recording may be offered separately as chapter-level historical narration after validating its own manifests, with no exact highlighting claim. The text remains exact and available without the audio.
