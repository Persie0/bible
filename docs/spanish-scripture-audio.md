# Reina-Valera 1909 chapter audio (optional separate release)

PublicDomainAudioBibles.com [states that its Spanish recording](https://www.publicdomainaudiobibles.com/RVA1909.html) was generated with a licensed TTS engine, released into the public domain in 2017, and expressly permits ministry or commercial use without restriction. This applies to this recording, not unrelated recordings or other Bible editions. The producer's [legal disclaimer](https://www.publicdomainaudiobibles.com/Legal.html) is retained: the producer's public-domain belief concerns the United States and is not a legal ruling or jurisdiction-specific assurance. The explicit commercial-use permission is supplied by the recording's producer, but no independent jurisdiction-specific legal review of that grant was conducted. The source is male synthetic speech; it is not a modern natural neural voice or a human audiobook. The declared 1909 edition/chapter labels match Spanish text release identities, but exact words and verse boundaries have not been independently transcribed and aligned. No verse or word timestamps are supplied, and the app must not claim synchronized highlighting.

The producer ZIPs' actual central directories were retrieved by HTTPS range requests and pinned by exact size, ordered filename inventory, uncompressed size and CRC32 for all 1,189 files. Each build downloads the entire ZIPs, checks this inventory, reads all members with ZIP CRC checks, compresses them to the same 24 kbps mono 22.05 kHz CBR MP3 format as English, validates each codec and duration, decodes each output, and records the source/output hashes. The sampled source Genesis 1 file was verified against its central-directory CRC and converted/decode-validated: source 1,394,736 bytes at 40 kbps, 16kHz mono, 278.46s; output 835,700 bytes at 24 kbps, 22.05kHz mono, 278.491s. Resampling and lossy conversion save storage; they do not improve fidelity. Voice quality was not independently audited by native speakers.

Separate release tags keep the immutable text v1 pins and release asset caps intact:

- `scripture-spa-rv1909-audio-ot-v1` (929 MP3s + manifest)
- `scripture-spa-rv1909-audio-nt-v1` (260 MP3s + manifest)

The `publish-scripture-audio.yml` workflow runs on a main push to the dedicated audio workflow or pinned audio index. It shares the Spanish text publisher concurrency group, avoiding concurrent uploads. It has the same draft exact-asset verification and no-overwrite rules as English. Manual dispatch validates without publication by default; select Publish to publish both verified drafts. Local preparation with FFmpeg:

```sh
python3 tools/scripture_audio.py --work work/spanish-audio
```

The audio manifests are schemaVersion 1, edition string spa-rv1909, language es, part, narration metadata including actual archive hash/license/encoding and a list of chapter descriptors. Each chapter repeats the book, bookId, chapter identity from text v1 and supplies an audio URL, exact SHA256/bytes, positive durationMs, source SHA256/bytes; timing is null. A reader must verify independent audio manifest pins and source metadata, map by chapter identity, and choose device TTS when unavailable or when the user prefers local speech. The point-in-time text release remains valid independent of this audio workflow.
