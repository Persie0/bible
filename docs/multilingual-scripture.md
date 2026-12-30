# Licensed multilingual Scripture editions (schema 1)

## Spanish — Reina-Valera 1909

The complete Protestant 66-book edition from eBible.org, with 1,189 chapters and 31,102 numbered verse records. This is the historical 1909 Spanish translation, not a modern Reina-Valera revision. The publisher marks this edition **Public Domain** in [edition metadata](https://ebible.org/details.php?id=spaRV1909) and the [copyright statement](https://ebible.org/spaRV1909/copyright.htm).

The [official BibleWorks verse-per-line archive](https://ebible.org/Scriptures/spaRV1909_vpl.zip) includes the canon-only text, without introductions, editorial headings, footnotes, formatting or paragraph structure. The pinned member is `spaRV1909_vpl.txt`; its SHA-256 is `9d7aff52765d9e67b5d11ff667b6953319af39454ea32c53d6743401720594aa`. ZIP container metadata can change when eBible regenerates archives; only exactly matching member bytes are accepted. The 18 empty verse placeholders in the publisher's converted versification remain empty (do not speak them). No text is invented or removed to force a different edition's verse numbering. All 66 book IDs are normalized to standard USFM IDs; numeric book mapping is 1–66.

## Releases and reproducibility

Workflow `publish-scripture-text.yml` runs on main pushes to the initial Spanish edition specification or its dedicated workflow, and can also be dispatched manually. A main push publishes the reviewed Spanish text. For manual dispatch select the reviewed edition and leave Publish unchecked for validation; select Publish to stage drafts, verify their full asset inventory against local SHA-256 and byte lengths, and publish both only after both pass. No existing English assets are modified. Existing unrelated releases or nonmatching published assets fail closed. For local preparation:

```sh
python3 -m unittest discover -s tools -v
python3 tools/scripture_text.py --edition spa-rv1909 --work work/spanish
```

- OT tag: `scripture-spa-rv1909-text-ot-v1`, 929 chapters + manifest (930 total assets).
- NT tag: `scripture-spa-rv1909-text-nt-v1`, 260 chapters + manifest (261 total assets).

The app should enable an edition once both releases are confirmed public. Each `chapters.json` is deterministic; v1 files must never be replaced with changed content. Verified manifest pins:

| Manifest | Bytes | SHA-256 |
| --- | ---: | --- |
| OT | 259052 | `1c640a831a9bc3be85ac397ad422c30c6845c5fa8233406723aaedd7bd5979f5` |
| NT | 72785 | `c3459f272bda3415d74f84a57196d4b4bb9cd8f0e042ba2baa7d3fa87b1f64e7` |

## Manifest and chapter contract

Each release contains `chapters.json` with integer `schemaVersion:1`, `edition` metadata (id, BCP-47 language, name, license, sourceUrl, licenseUrl, sourceSha256), `part` (ot or nt), `narration` (mode device-tts, language es), and ordered `chapters`. Each chapter has integer book (1–66), standard USFM bookId, integer chapter and a text asset reference with exact HTTPS URL, byte length and lowercase SHA-256. Audio and timing are null for the text-only edition, not zero-duration audio or guessed timestamps.

The chapter file name is `spa-rv1909_01_001.json` for Genesis 1. A chapter JSON object carries schemaVersion, edition ID, language, book, bookId, chapter and ordered verses (integer verse and text string). Empty text is valid only where present in the pinned source. A reader must verify the manifest pin, asset checksum/length and chapter identity before use. Device speech should speak the selected language only, skip empty text and report unavailable voices truthfully. Future audio assets require their own verified immutable version and source/audio license, MP3 parameters, durationMs and SHA-256; timings must reference actual matching audio, never assume words map between translations or fabricate verse timestamps.

A new edition requires a documented redistributable source and a separately reviewed spec in editions/. This VPL parser intentionally rejects unexpected verses/reordering and supports the checked Protestant canon. Different canon/versification/format needs dedicated tests before extending the parser.
