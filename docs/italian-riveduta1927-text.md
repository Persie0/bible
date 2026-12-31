# Italian Riveduta Bibbia 1927 — eBible.org edition

Italian is the eighth language in the provisional [audience priority ledger](language-audience-and-licensing.md), not a precise global demographic ranking. The [eBible contributor record](https://ebible.org/details.php?id=ita1927), [publisher copyright page](https://ebible.org/ita1927/copyright.htm), and [copyright catalogue](https://ebible.org/Scriptures/copyright.php) explicitly identify this Italian edition as public domain and credit the Bible Society in Italy. The Society's [historic account](https://societabiblica.org/wp-content/uploads/2024/05/La-Parola-n.-2-anno-2024.pdf#page=9) describes the 1924 Riveduta revision of the Diodati by a committee coordinated by Giovanni Luzzi, published by the British and Foreign Bible Society; the [Digital Bible Society](https://luna.dbs.org/bibles/ITAR27/html_chapterized/about.html) identifies the 1927 edition of that historical revision. This is the actual Riveduta 1927 corpus, not the later Nuova Riveduta, separate Luzzi 12-volume translation, Catholic CEI, or modern Italian Freedom Bible draft. The eBible details page and archive notice retain a legacy reference to Diodati 1885 distinct from the labeled Riveduta edition. The publisher marks its catalogue as US public-domain knowledge; the historical edition and historical contributor evidence are provided as additional provenance, not individualized legal advice.

## Exact source and scope

- Official [VPL ZIP](https://ebible.org/Scriptures/ita1927_vpl.zip), 4,664,573 bytes, SHA-256 `85e1ee1413fffb68b9d0d6e04d7bd79373a283a86eb10344f58a10769c4f7fec`. `ita1927_vpl.txt`, 4,476,379 bytes, SHA-256 `50a63dca8b8164c13812fec073ff2dd50ebdd07e589d7ebf6e2db89a2f82fc80`. Copyright/source version notice dated 2019-12-17; archive member generation date 2026-12-25. Original publication 1927, not a newer translation.
- The supplied archive contains Bible text only, not notes, introductions, noncanonical headings or paragraph formatting. Preserve its exact VPL text strings and verse numbering. Read its matching XML member `ita1927_vpl.xml`, SHA-256 `4eac8055ef88863eb6497da3825dfb44f2f898cf07228b4bfe993207c36b35a8`, separately: all 31,102 references/text strings agree with the VPL after removing the XML export's single framing space. No manuscript notes or other books are fabricated.
- Canon: 66 books, 1,189 chapters (929 OT + 260 NT), 31,102 distinct numbered source verse rows, zero blank verses. Each of the 1,189 chapter verse counts agrees with BSB source numbering; no text is copied from BSB. Compact exact source row array `[VPL book, chapter integer, verse integer, content]`, SHA-256 `453ad51508b0bd9ea1efbdaf340daf5ab6bd735ed2f3accae462e562ab03ea30`. Full reverse reconstruction from produced assets matched all source rows exactly.

## Audio

Text rights do not establish recording rights. Talking Bibles International's [Italian recording listing](https://listen.talkingbibles.org/en/language/ita) gives only the 27-book NT and includes an explicit ℗ Talking Bibles International sound recording claim despite the PD text label. [Audiobiblia source metadata](https://it.audiobiblia.net/antico-testamento/cantico-dei-cantici) describes its Riveduta recordings as unmarked audio rights and an unidentified narrator. An online listening link or an aggregator's public-domain claim is not sufficient provenance for a commercial redistributed recording. No matching rights-cleared complete recording found; no recording downloaded or republished, no timing invented. The reader offers optional compatible installed local Italian voice (`it-IT`), never remote or a substituted English voice. Physical device voice quality/availability remains unverified.

## Reproducible outputs

| Part | Manifest bytes | Manifest SHA-256 | Offline gzip dictionary bytes | Offline gzip SHA-256 |
| --- | ---: | --- | ---: | --- |
| OT | 286961 | `11f68f16a65433a3099dc2992f6c46ea021da7fcb96fedc03c3aceaa81f00db8` | 1152380 | `49ce7702e478548c4361a6af0703fc184f44c6258279090da35c462e033a6fd3` |
| NT | 80616 | `39235f072002a7fc178674d500636f84621a7aec5162b4f8b002e79a22035a0c` | 366759 | `0e0639cf96345ebaba350dcd134dd94ab51639c70443612dd22bd1fc2ecbe3c5` |

Two complete builds produced identical files, manifests, offline gzip dictionaries and registry. All seven prior editions rebuilt from pinned original sources, matching all 8,323 prior chapter objects, 14 manifests and dictionaries byte-for-byte; Tagalog was additionally re-extracted by the verified SWORD 1.9.0 utilities. All 52 Python tests passed. Release tags: `scripture-ita-riveduta1927-20191217-text-ot-v1` and `scripture-ita-riveduta1927-20191217-text-nt-v1`. The scoped workflow reuses the existing immutable publisher and does not change any shared code or former release workflows. Full publication remains pending.

```sh
python3 tools/scripture_text.py --edition ita-riveduta1927-20191217 --work build/italian
python3 tools/scripture_offline_bundle.py --edition ita-riveduta1927-20191217 --work build/italian --output build/italian-bundle
python3 -m unittest discover -s tools -v
```
