# Kiswahili Neno 2015 — Biblica open edition

Swahili is the tenth provisional audience priority in the [audience ledger](language-audience-and-licensing.md). Mandarin was considered first this round: the explicitly public-domain World Chinese Bible draft was found incomplete in Mark 4 (ends at verse 34 and then Mark 5:1; the 35–41 storm narrative is absent). The exact late-1980s New Punctuation Chinese Union Version has conflicting rights records, and original CrossWire e-texts cite FHL, which licenses its independently edited digital text under GFDL. No Mandarin corpus is mislabeled as complete/public domain or reconstructed. Kiswahili is a verified complete alternative, distinct from other languages and regional editions.

## Publisher license and attribution

**Biblica® Toleo Wazi Neno: Bibilia Takatifu™ (Open Kiswahili Contemporary Version, Neno 2015). Copyright © 1984, 1989, 2009, 2015 Biblica, Inc.** Translation by Biblica, Inc. The original work by Biblica, Inc. is available for free at [www.biblica.com](https://www.biblica.com/) and [open.bible](https://open.bible/). The [edition copyright page](https://ebible.org/swhonen/copyright.htm), [official edition listing](https://ebible.org/details.php?id=swhonen) and embedded issuer notice in the exact publisher archive expressly offer this particular Open edition under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), allowing format conversion and commercial/noncommercial redistribution with attribution, indication of changes and same-license contributions. This is not a public-domain edition. Older standard copyrighted Neno books and recordings are not presumed open simply because their translation year is 2015.

We preserve source verse text, punctuation and numbering, convert only the publisher's canon-only VPL framing to JSON and gzip, and license the redistributed data and format conversion under CC BY-SA 4.0. All standalone chapter assets, testament manifests and release descriptions carry the copyright, source, attribution, license deed and explicit format-change notice. No pictures, audio or trademark rights are granted. No endorsement implied. Unencrypted Scripture data remain freely accessible through releases (family gates protect normal in-app use, not access to the licensed data).

## Exact source and scope

- Official [VPL ZIP](https://ebible.org/Scriptures/swhonen_vpl.zip), 4,381,783 bytes, SHA-256 `c6cc86ff48f7dcc4f8ceb7d340763472062f17c7af8b6d0c9ec9abf7e60cba81`. `swhonen_vpl.txt`, 4,255,305 bytes, SHA-256 `7db71ee242846d09b0c1e85df9fa3f86416351a0e32dd425d8c731ebabd2338e`. The embedded `swhonen_about.htm` copyright/permission notice, 2,639 bytes, SHA-256 `da29d3fa27c3c8c79104b155a22e051e1134de204b68680e96afac2d6cfeac8d`, specifies 2015 text, 2025-05-21 source notice; archive generated 2026-12-25. Original title spelling “Bibilia” retained as publisher label; no new revision.
- The supplied archive contains Bible text only, not notes, introductions, noncanonical headings or paragraph formatting. Preserve its exact VPL text strings and verse numbering. Independently parsed matching XML member `swhonen_vpl.xml`, SHA-256 `2241b8c19c604120a0865aae6da7805a50d53fec11607b1c98b40d95e392dd72`: all 31,103 verse IDs agree. 39 text strings differ only in square brackets/whitespace presentation (confirmed by diagnostic comparison; the canonical VPL strings are not normalized). We keep the original VPL brackets and spacing, not the differently formatted XML.
- Canon: 66 books, 1,189 chapters (929 OT + 260 NT), 31,103 distinct numbered source verse rows, zero blank verses. 3 John 1 has 15 source verses instead of BSB's 14; 1,188 other chapter verse counts match BSB. Preserve the source numbering and do not substitute BSB verse IDs. Compact exact source row array `[VPL book, chapter integer, verse integer, content]`, SHA-256 `19d6896880a48c79362be53b85c420d5c75dc943cf67d7bf69efe2d9302a8aa9`. Full reverse reconstruction from produced assets matched all source rows exactly.

## Audio

Text rights do not establish recording rights or edition alignment. [Biblica's Kenya Open Kiswahili Contemporary Version audio listing](https://www.open.bible/bibles/swahili-biblica-audio-bible) describes CC BY-SA OT and NT audio, but the currently accessible product page does not establish exact matching source text of this 2015 VPL edition, source recording inventory or timing. [Tanzanian TAZI audio edition](https://open.bible/bibles/biblica-open-kiswahili-contemporary-scriptures-audio-edition) is a distinct 2018/2024 text; do not pair it with Kenya Neno 2015. No audio downloaded or republished, no timing invented. Reader fallback is compatible installed local Kiswahili (`sw-KE`, `sw-TZ`, explicit `sw`) voice only; physical device availability/quality and recording correspondence remain unverified.

## Reproducible outputs

| Part | Manifest bytes | Manifest SHA-256 | Offline gzip dictionary bytes | Offline gzip SHA-256 |
| --- | ---: | --- | ---: | --- |
| OT | 280270 | `a506574538bdc05906097dd21c863f7c24ead1cc26a952a478cdc8c6d4edd781` | 1102674 | `0346c3cedb86f1b5592af24b3c4ae470494fc48d94eaf33b8a87c30c9caa1c6f` |
| NT | 79244 | `e5c2555240367677c63d817cf6aa030d304f1ccb7a566a360c3dd8bb35123f98` | 366987 | `a51aa68dd0032e3b7576041f22bdd5a84dca3eee60e4350b91bcd14f7eb8db12` |

Two complete builds produced identical files, manifests, offline gzip dictionaries and registry. All eight prior editions rebuilt from pinned original sources, matching all 9,512 prior chapter objects, 16 manifests and dictionaries byte-for-byte; Tagalog was additionally re-extracted by the verified SWORD 1.9.0 utilities. All 72 Python tests passed, including strict ShareAlike notice in every standalone chapter/manifest and release description. Release tags: `scripture-swh-neno2015-20250521-text-ot-v1` and `scripture-swh-neno2015-20250521-text-nt-v1`. The scoped workflow reuses the robust immutable publisher. Existing editions and workflows remain unchanged. Full publication remains pending.

```sh
python3 tools/scripture_text.py --edition swh-neno2015-20250521 --work build/swahili
python3 tools/scripture_offline_bundle.py --edition swh-neno2015-20250521 --work build/swahili --output build/swahili-bundle
python3 -m unittest discover -s tools -v
```
