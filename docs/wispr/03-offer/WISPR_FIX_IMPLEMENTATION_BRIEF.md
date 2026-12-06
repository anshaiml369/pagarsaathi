# Wispr fix implementation brief

> **Do not run this in the chat that wrote it.** This brief is for the founder to paste into a fresh Claude Code chat after the finale, one cycle at a time. Nothing below has been built.

## 1. Scope

One fix per build cycle, in this order. Each cycle is its own prompt, ends with its own report block, and starts only after the previous report is read. No cycle touches PagarSaathi's product code (`app.py`, `conversation.py`, `wage_math.py`, `derive.py`, `ladder.py`, `rag.py`, `agent*.py`, `templates/`, `static/`) unless that cycle says the fix is PagarSaathi's. Work in a new folder, `voice_kit/`, at the repo root.

### Cycle 1: the Indian voice test kit (paste this first)

> Build `voice_kit/test_kit.py` and nothing else.
> - **Input:** `voice_kit/sentences.csv` with columns `sentence_id, language (hinglish | mr-en | gu-en | hi-numbers), speaker (anonymous id), volume (normal | low), reference (what the person meant), flow_output (what Flow typed)`. The founder fills it by hand from dictations on an Android phone with Wispr Flow. No audio is stored.
> - **Measure:** word error rate per language × volume with `jiwer`, after normalising case, punctuation and digits (written-out numbers in both forms). Tag each error: wrong number, wrong name, wrong script, dropped word, other.
> - **Output:** `voice_kit/report.md`: a table of WER by language and volume with the sentence count per cell, the 10 worst sentences with reference and output side by side, and the low-vs-normal difference per language.
> - **Tests:** `voice_kit/test_test_kit.py` with three hand-computed CSV rows whose WER is known.
> - **Done when:** the report runs on the real CSV and the founder can say "low-voice dictation is X% worse in Marathi–English than at normal volume", where X is a number from the report.

### Cycle 2: low-voice mode (only if Cycle 1 shows a low-volume gap)

> A capture setting for whispered or murmured speech in a browser recorder: input gain, noise suppression on or off, and a minimum-speech threshold, as one parameter set. Test it on ten low-volume sentences from Cycle 1, recorded through the browser and transcribed by Sarvam Saaras (PagarSaathi's existing speech-to-text). Report WER with the setting off and on for the same ten sentences. If the difference is within noise, say so and stop.

### Cycle 3: offline queue

> A browser prototype: when the network drops, keep the recorded audio in IndexedDB, show "will send when connected", and send it in order when the network returns. Test by switching the network off in the browser's developer tools: five clips recorded offline arrive once each, in order, after reconnecting, with no duplicates. If it's added to PagarSaathi's microphone button, that cycle must say so explicitly and run PagarSaathi's full test suite.

## 2. Constraints

- No Wispr API or code access is assumed. Flow is used only as an app on the phone.
- No training or fine-tuning. Sentences are evaluation data.
- No accuracy claim the cycle's own test did not measure.
- Every cycle ends with a number (a WER, a difference, a count), not an opinion.
- Real people's sentences: consent first, no names, no phone numbers, no audio kept.

## 3. Report block (fill one per cycle)

```
---
CYCLE: [1 test kit | 2 low-voice | 3 offline queue]
BUILT: [files]
TEST: [what was run, on how many items]
RESULT: [the number, e.g. WER mr-en normal 0.18 vs low 0.31 (n=25 each)]
DID NOT TEST: [what this cycle could not cover]
PAGARSAATHI CODE TOUCHED: yes/no (if yes, test suite result)
NEXT CYCLE GO/NO-GO: [go | stop, with the reason from RESULT]
---
```

## 4. Note

This brief is written for the founder to paste, not for this chat to execute.
