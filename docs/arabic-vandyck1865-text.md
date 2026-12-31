# Verified Arabic Van Dyck historic text edition

The [eBible publisher source](https://ebible.org/arb-vd/copyright.htm) explicitly identifies Standard Arabic, the historic Arabic Van Dyck translation, Public Domain, translated by the Syrian Mission, contributor American Bible Society. The [Digital Bible Society historical catalogue](https://arc.dbs.org/data/scripture/ARBVDV/) independently identifies the historical 1865 edition (not the Bible Society of Egypt's copyright-reserved 1999 New Van Dyck revision) and Public Domain text. [DBS reader](https://bibles.dbs.org/ARBVDV/app-json-study/index.html) describes the translation begun by Eli Smith and completed under Cornelius Van Alen Van Dyck. Do not mix in the CC BY-SA STEPBible modern electronic edition or 1999 revision. A separate [CC0 BibleAquifer source](https://github.com/BibleAquifer/ArabicVanDyckBible) exists, but do not assume alternate source text is byte-identical.

Edition ID `arb-vandyck1865-20261222`, name `الكتاب المقدس باللغة العربية، فان دايك`, Standard Arabic locale `ar`, Islamic app's Arabic source unrelated. Right-to-left rendering requirements: Arabic text isolated from LTR numbers/controls, punctuation and Arabic diacritics retained exactly, RTL layout and line wrapping, complete native/offline reader coverage, Arabic-only compatible local narration with clear availability and no cloud voice. Language and Bible text source independent of the Quran app.

| Source file | Bytes | SHA-256 |
| --- | ---: | --- |
| [arb-vd_vpl.zip](https://ebible.org/Scriptures/arb-vd_vpl.zip) | 5269201 | `2572abfd1c9c226e2a4aba34e226ca8ef0420ed2bda43e494f2e97b0329dd304` |
| arb-vd_vpl.txt | 7741224 | `d4c5f88685286f43d1bbd406883adda836d7ca2a69febe5af7b0d3c2d5841e93` |
| arb-vd_vpl.xml | 8363368 | `1d4891b3768636c3c449bb4abfef4c3e7090c8e996e8a15aa2493c436f562c34` |
| arb-vd_about.htm | 1513 | `37791b956f1160b48a395359624f53d39969041bc157da6bd948a0e7c970abb4` |
| copyright.htm | 2037 | `caa789ffe6d67b8a080050d3fa1feffd347b4bb05e6b54cc242be78e4e2be1c3` |
| [arb-vd_usfx.zip](https://ebible.org/Scriptures/arb-vd_usfx.zip) | 1841038 | `ea169a60916a6637cde523c74357920a97d8ed71e444a0c072169615cb6329ff` |
| arb-vd_usfx.xml | 8777568 | `b52b13aaee64c135ba7e27ec86c7377c7067f85dffa2ca22950187c9ab050a21` |

Publisher source dated 2026-12-22, archive generated 2026-12-25. Exactly 66 books, 1,189 expected chapter identities, 31,104 unique consecutive nonempty verse records, no blank slots, malformed source text, NUL or replacement characters. All TXT strings match XML after removing only XML framing whitespace; all independent USFX canonical book and verse marker identities exact. Ordered compact UTF-8 array `[USFM book,chapter,verse,text]` SHA-256 `4948f0c0c0e10b627e5d1e4c25e3ee53aebdb4e389aca3e514b84b8d3a43081c`; 3 John 1 has 15 source verses, Revelation 12 has 17. Preserve all original Arabic combining marks and typography unchanged. No range or omission exceptions needed. The source TXT contains 1,872,904 Arabic-letter bidi-class AL characters and 1,566,958 combining nonspacing marks (Unicode category Mn), with no directional override/isolation controls; exact Unicode preserved, no normalization, no manufactured bidi characters.

Actual historical Arabic-speaking Christian community is substantial; exact global Christian-language rank unverified and not inferred from Arabic speakers generally. No independently licensed matching human audio/timings verified: the DBS portal links to recordings and audio providers, but the historic public domain text does not confer recording reuse permission. Local Arabic TTS remains the honest fallback. Do not infer Arabic Bible text license from Quran sources or substitute different Bible translations.
