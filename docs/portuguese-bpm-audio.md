# Portuguese BPM chapter recordings (November 2026)

[PublicDomainAudioBibles.com](https://www.publicdomainaudiobibles.com/PORBSL.html) identifies the translation as modern Brazilian Portuguese Bíblia Portuguesa Mundial (2026) and explicitly places both text and its recordings in the public domain, allowing unrestricted use/distribution. This is separate from the [October 8 2026 draft text](https://ebible.org/details.php?id=porbrbsl). The audio archives' HTTP modification metadata identifies November 7 2026; this is not proof of the spoken text revision. The publisher page does not identify a reader or synthesis system. All six sampled MP3 metadata headers identify AudioTreasure.com, Bíblia Portuguesa Mundial, speech, 2026, and unrestricted public domain; no claim of human or synthetic narrator. No verse alignment, transcription, or matching of spoken words to the text is claimed.

## Pinned acquisition and output

- [Old Testament archive](https://www.publicdomainaudiobibles.com/content/mp3/PORBSL/Antigo_Testamento_porbsl.zip): 1,260,297,880 bytes, reviewed HTTP ETag `4b1e9e98-65fb7e374cb00`, modified 7 Nov 2026 23:14:20 GMT. 929 MP3 entries.
- [New Testament archive](https://www.publicdomainaudiobibles.com/content/mp3/PORBSL/Novo_Testamento_porbsl.zip): 379,999,469 bytes, reviewed ETag `16a654ed-65fb7d9ccde80`, modified same date 23:11:38 GMT. 260 MP3 entries.
- Independently acquired ZIP central directories using validated HTTP 206 ranges, matching exact range lengths, totals, and ETags; all 1,189 names, uncompressed sizes, compressed sizes, CRC32, local header offsets, methods and archive order are recorded in `editions/por-bpm-20261107-audio-index.json` SHA256 `5ee0921c98b85e15a5040b60bc8f065883ee96452f02b249cf6694c00fb4bd12`. Full archive SHA256 and every decoded source member SHA256 will be recorded at build time (not claimed from sampled HTTP ranges). The 66 canonical books are represented; extra books are not included. Publisher numbering 002–040 maps to 1–39 and 070–096 maps to 40–66, independently confirmed against canonical chapter counts; Psalm filenames use three digits and Ephesians abbreviation has a trailing space. Original ZIP order is not canonical (last chapter appears first); build sorts identities.
- Release tags `scripture-por-bpm-20261107-audio-ot-v1` and `scripture-por-bpm-20261107-audio-nt-v1`; expected 930 and 261 assets, respectively, including manifests. Original source MP3s/ZIPs are never republished. MP3 encoding is lossy 24 kbps CBR, 22.05 kHz mono. Full strict source decode, exact gapless decoded source sample count with explicit bounded zero-tail transport padding when required, source/output sample-aligned PCM correlation >= 0.80, and format validation. Source samples were 48 kbps 24 kHz mono; this is compression, not sound enhancement or an intelligibility listening test.
- Each chapter record has original filename, CRC32, source/output SHA256, source/output byte count, source/decoded sample counts, transport encoder tail padding, PCM correlation, duration, and URL; timing is null. Unknown source corruption or failed validation aborts publication rather than fabricating a recording; retain text and use compatible device TTS or no audio until a reviewed source issue can be repaired. Unrelated or changed published assets are never overwritten.

## Initial local verification (six actual original source recordings)

| Chapter source | Source bytes | Source SHA256 | Output bytes | Source decoded samples | Aligned PCM correlation |
| --- | ---: | --- | ---: | ---: | ---: |
| `porbrbsl_019_JÓ_28.mp3` | 1114653 | `bd8e13f4e8668919ef0d386dbfc513a1a1675ea344b4b1ca406dd5689e649efd` | 556669 | 4088600 | 0.988788 |
| `porbrbsl_040_MAL_03.mp3` | 1317407 | `736cacdce406680489cef79b01e20b7de8f9d43663b593ba852f65c0ee53f260` | 657998 | 4833713 | 0.986159 |
| `porbrbsl_040_MAL_04.mp3` | 393647 | `508d7fd53c9b1408244c37020e636d65d7cf5e37210a09ae5f2346dec3fe2d9c` | 196179 | 1438895 | 0.986001 |
| `porbrbsl_075_ROM_13.mp3` | 904415 | `b890834447c3a2c248dc7cc59345a9dd764f31e4479add23047faa069b9f5d0a` | 451500 | 3315968 | 0.986656 |
| `porbrbsl_096_APO_21.mp3` | 1653215 | `1626b217a3c3057ac561ca0e280b585ef5c9896cbe658d1876d0315d4fd214be` | 825939 | 6067808 | 0.987257 |
| `porbrbsl_096_APO_22.mp3` | 1278527 | `a6602caca21551867a49667e7bd121072d69bae0a45335abaf773ace9e1a2199` | 638563 | 4690829 | 0.986526 |

All six fixtures were retrieved by validated member CRC and source byte count; exact decoded sample counts reproduced after compression without terminal padding. Five focused local unit tests passed (canonical archive inventory, invalid identities, mutated CRC, transport padding and real FFmpeg encoding). Full archive build, all chapter conversion, and draft publication remain to be verified by the scoped Actions run; no published coverage or manifest hashes claimed before that.

Local validation (downloads both official archives, approximately 1.64 GB, requires additional working storage):

```sh
python3 -m unittest discover -s tools -v
python3 tools/scripture_bpm_audio.py --work work/bpm-audio
```

### Resuming interrupted release uploads

A transport disconnect can occur after GitHub has accepted a file but before its acknowledgement reaches the runner. The Portuguese-only publisher now retries the existing full integrity reconciler at most four passes (2, 4 and 8 seconds of backoff). Before each repeated pass it re-reads the same release ID, tag, management marker, upload URL and current draft flag. The reconciler relists the complete asset collection, skips exact already-uploaded SHA-256/size matches, uploads only absent assets and may remove only the existing empty error/starter entries in a draft. It rejects changed releases, non-empty mismatched assets and published mismatches; it never blindly resends an ambiguous POST. Nontransport errors and integrity/authorization failures are not retried by this wrapper. A verified already-public release remains read-only. Source conversion, archive/member checks, digests and licensing remain unchanged, and the shared upload helper and other editions are not modified.
