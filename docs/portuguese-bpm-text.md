# Portuguese BPM public-domain draft — 2026-10-08

The app already bundles **Bíblia Portuguesa Mundial (rascunho 2026-10-08, 66 livros)**, edition ID `por-bpm-20261008`, pt-BR. This release precisely reproduces the app's existing chapter manifests without editing or modernizing any verse. Source: [eBible publisher edition and Public Domain notice](https://ebible.org/details.php?id=porbrbsl), [VPL ZIP](https://ebible.org/Scriptures/porbrbsl_vpl.zip). ZIP SHA-256 `d720b0d8b5815dfeed41f91dd77e6df3bb70c19edcfdd456baccd0ac2ef61125`; exact member `porbrbsl_vpl.txt`, 5,362,815 bytes, SHA-256 `d097ecaa8075b16c70ac382eb92f3ae1d8f34dd2424df3e88a09e4486bfc87b8`.

The source is 81 books / 1,402 chapters / 38,058 rows. The existing app supports the 66-book scope (1,189 chapters, 31,103 rows including five source blanks); 15 additional books, 213 chapters, 6,955 rows are explicitly disclosed in the generated metadata, not silently counted as included. Excluded verses follow their own publisher numbering. Strict contiguous verse validation is applied to the included text; the full pinned source order/counts, chapter sets, excluded-book row counts, source empty placeholders, archive/member SHA-256 and exact app manifest SHA-256 are checked. Romans 14:24–26 are present and Romans 16:26–27 absent relative to BSB; no renumbering or filling blanks.

## Exact compatibility verification

Actual official VPL ZIP and both existing app gzip bundles were retrieved and decoded. Full in-memory deterministic build (same serializer, chapter payloads and manifest as normal on-disk CLI; only output writer replaced for read-only executor) produced:
- OT 929 chapters, manifest 270,968 bytes, SHA-256 `85d3ec2fcf6bf275f05fa333b98fb13988bccc2d2cb343682eb4ef81b283cee4`
- NT 260 chapters, manifest 76,669 bytes, SHA-256 `8b2429c646eca8bee67ca484d3c09d14561c3b9e0b96662e65f55be9ae0e0e62`

Both match the app's existing manifest pins, including per-chapter hashes. Actual full Spanish and English source regressions reproduced their prior OT/NT manifest hashes unchanged. Two focused parser/scope tests passed in memory; full normal unit suite runs in the scoped Actions job before release. No prerecorded Portuguese audio or timings are included; device TTS fallback only. Publisher Portuguese audio has separate evidence and is not treated as text-aligned here.

Release tags `scripture-por-bpm-20261008-text-ot-v1` and `scripture-por-bpm-20261008-text-nt-v1` publish only after both drafts' assets are fully reconciled by exact digest/size checks. The workflow path filter and concurrency group are separate from Spanish and English.
