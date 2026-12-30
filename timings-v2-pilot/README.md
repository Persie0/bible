# BSB word-timing v2 pilot (not a release)

Four chapters independently aligned to the **exact published Barry Hays MP3s**. This branch is a pilot only. Main, all existing release tags, and audio files are unchanged.

## Results (2026-12-30)

| Chapter | Canonical verses | Canonical words | V1 ordered exact matches in the correct verse | V2 corroborated timings | Held |
|---|---:|---:|---:|---:|---:|
| [Genesis 1](pilot/BSB_01_Gen_001_H_words_v2.json) | 31 | 749 | 681 | 726 (96.9%) | 23 |
| [Psalm 119](pilot/BSB_19_Psa_119_H_words_v2.json) | 176 | 2,294 | 1,208 | 2,172 (94.7%) | 122 |
| [Matthew 25](pilot/BSB_40_Mat_025_H_words_v2.json) | 46 | 987 | 46 | 960 (97.3%) | 27 |
| [John 1](pilot/BSB_43_Jhn_001_H_words_v2.json) | 51 | 939 | 730 | 890 (94.8%) | 49 |
| **Total** | **304** | **4,969** | **2,665 (53.6%)** | **4,748 (95.6%)** | **221** |

- **100% canonical text coverage**: all 4,969 normalized word tokens, all 304 verse IDs and exact verse text from the current publisher third printing. Coverage counts use Unicode word tokens, split punctuation/dashes, normalize apostrophes for matching. No inferred verse renumbering.
- V1 comparison uses the actual released files, verified against their original manifests. Same-verse maximum ordered exact token matches (LCS) are distinct from chapter-wide matches (3,032/4,969 = 61.0%). This intentionally emphasizes the serious wrong-verse-key problem in Matthew 25 (V1 22 verse IDs, V2 46). Comparisons measure textual coverage, not audio timing error.
- 4,920 CTC exact contextual candidates; 4,888 canonical words matched by the separately decoded Whisper transcript in chapter-wide LCS; 4,759 exact time-gated second-model matches. 4,748 pass final consensus, including 22 corroborated forced-gap words.
- 194 CTC-only, 26 review, 1 unresolved. Null trusted times, never fabricated to achieve 100%.
- 2,164.791 seconds (36.08 minutes) of verified exact decoded MP3 audio. Every released MP3 SHA-256 and V1 JSON SHA-256 matched the committed manifests.
- [Machine-readable report](pilot/pilot-report.json): counts, file digests, exact model versions and timing-disagreement quantiles. The four JSON files total about 1.58 MB with diagnostic fields; a production compact projection can omit candidates.
- **18 real verse-window re-transcriptions** ([sample results](pilot/sample-qa.json)): 319/327 literal ordered reference tokens matched the unprompted clip recognizer. Numeric spelling variants (e.g. “5” vs “five”) and misrecognized names affect this measure; e.g. Psalm 119:1 “Blessed” was decoded “Lest”; John 1:45 “Nathanael” was decoded “Nathaniel”. These are same-second-model clip crosschecks, **not human listening or manually annotated boundary ground truth**. No exact word-boundary accuracy claim.
- CTC emission start is often late compared with Whisper. Genesis 1 is the calibration chapter: median absolute raw start disagreement 142.5 ms, after conservative 120 ms preroll/clamping 62.5 ms. On the other three held-out chapters the respective medians are 162.5–172.5 ms and 82.5–85 ms. Median end disagreement 62.5–82.5 ms across chapters. This is cross-model agreement on accepted words, biased by the acceptance gate, not true error relative to a human reference.

## JSON contract

Each chapter file has `schema_version: 2`, `pilot: true`, `book`, `chapter`, `audio` (original release URL, digest, manifest duration), decoded audio seconds, provenance, `verse_text` (canonical full display text indexed by verse ID), and `verses` (verse ID to ordered word records, like V1). Each word has:

- `text`, `char_start`, `char_end` (Python Unicode code-point offsets into the canonical verse text), `index` (0-based chapter word ordinal).
- `status: "aligned"` and numeric `start`, `end` only when both models/thresholds support timing.
- `status: "ctc_only"`, `"review"` or `"unresolved"`: `start: null`, `end: null`. Display the word from `verse_text`; do not highlight it automatically using its diagnostic candidates.
- `score`: geometric mean of CTC per-character peak emission posterior; not a calibrated probability of correct timing, not comparable to V1 scores.
- `ctc_candidate` and `whisper_candidate` are optional diagnostic evidence; they are not final usable timings.
- Times are seconds relative to exact gapless-decoded MP3 start; accepted times are monotone, positive width and bounded by decoded duration. A client must handle null times and avoid conflating archive duration with decoded gapless duration.

## Method and sources

Reference: publisher BSB text [bereanbible.com/bsb.txt](https://bereanbible.com/bsb.txt), SHA-256 `2ac3af1de52d4e68261cba91d85c320b7eadc6560e830d99e591767b8ff5ca96` (current third printing, downloaded December 30, 2026). Publisher dedicates the text and Barry Hays narration to public domain ([audio](https://bereanbible.com/audio/), [terms](https://berean.bible/terms.htm)). Existing released MP3s are linked, not redistributed here. The exact four MP3 and V1 JSON asset manifests live in `inputs/`.

1. Independently decode released MP3 via FFmpeg to mono 16 kHz PCM. CTC uses 16-second contiguous center windows with two seconds extra context on each side, 320-sample stride, 400-sample receptive field. Logits are stitched without duplicate/drop frames.
2. [Meta wav2vec2-base-960h](https://huggingface.co/facebook/wav2vec2-base-960h) (Apache-2.0) original revision `22aad52d435eb6dbaf354bdad9b0da84ce7d6156`, [MixDirective ONNX int8 export](https://huggingface.co/MixDirective/wav2vec2-base-960h-onnx/tree/0d4c5dd9249432d9c415ee33d53cad7a28159690) at pinned revision with explicit Apache-2.0 license and exact digest. Greedy CTC transcript matched monotonically to canonical tokens; bounded gaps can use CTC Viterbi, including mandatory blank between repeated letters. No unrestricted whole-chapter forced assignment.
3. Independently decode same MP3 with [OpenAI Whisper base.en](https://github.com/openai/whisper) (MIT), [Systran CTranslate2 export](https://huggingface.co/Systran/faster-whisper-base.en/tree/3d3d5dee26484f91867d81cb899cfcf72b96be6c) at pinned revision, MIT, unprompted with no BSB reference. Monotone one-to-one exact-token time-gated maximum matching; reject large timing disagreements, low scores, unsupported individual sub-token times, and ambiguous/weak CTC candidates. Greedy candidates also need contextual matching; forced candidates require corroboration.
4. Calculate nonoverlapping conservative CTC pre-roll and retain raw candidates for review. Canonical words are never dropped. Reference-vs-V1 and cross-model validation follow actual verse IDs.

No model weights, original audio, source archive or user secrets included. Model downloads are local and pinned. Do not mix this pilot with V1 production consumers without explicit schema migration. No claim that every spoken word exactly matches the current text; edition and pronunciation differences can be genuine.

## Reproduce locally (Linux, CPU)

Python 3.12 and FFmpeg 7.1.6 were used. Requires curl, about 300 MB model files plus dependencies and cache, four CPU threads. Separate Python environments prevent runtime dependency conflicts.

```sh
cd timings-v2-pilot
python3 -m venv .venv-ctc
.venv-ctc/bin/pip install -r requirements-ctc.txt
python3 -m venv .venv-whisper
.venv-whisper/bin/pip install -r requirements-whisper.txt
python3 prepare_inputs.py
.venv-ctc/bin/python infer.py
.venv-ctc/bin/python pilot_align.py
.venv-whisper/bin/python independent.py
.venv-ctc/bin/python crosscheck.py
.venv-whisper/bin/python sample_qa.py
.venv-ctc/bin/python -m unittest -v test_pilot test_crosscheck
```

Preparation validates all downloads, refuses changed reference/model/release bytes instead of guessing. If the official text is revised, supply the exact SHA-pinned edition to `inputs/bsb.txt`. Delete only local generated `outputs/*.npz` and `outputs/*.whisper.json` to re-infer rather than reuse cached evidence. The two alignment stages were rerun and reproduced all pilot JSON digests exactly from their original cached logits and Whisper decode. Thirteen tests passed (including actual four-output canonical-verse, time-order and null-time invariants). Runtime details and final artifact digests are recorded in the machine-readable report.

**Before full v2 release:** sample independent human-aligned ground-truth timing, confirm playback behavior across app decoders and chapter headers, investigate held words (including names and omitted/edition variants), test larger diverse chapter set and reference identity, then only release separate versioned JSON assets after full chapter-level verification. This pilot is not authorization to overwrite or publish a full Bible.
