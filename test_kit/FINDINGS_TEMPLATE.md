# Dictation in Indian languages: [N] sentences, normal and low voice

*Two pages at most. Every number comes from `test_kit/REPORT.md` for the CSV named below. Fill each [bracket] from that report or from the collection notes; delete any line you can't fill rather than estimate it.*

## 1. What was measured, and how

- **Sentences:** [N] attempts by [N] speakers, [dates], [places: home / street / bus], with spoken consent. No names, numbers or audio kept.
- **Languages:** [list, e.g. Hinglish, Hindi, Marathi, Gujarati], [N] sentences each.
- **Volume:** each sentence twice, at normal volume and in a low voice.
- **Dictation:** [app and version] on [device and OS], [network].
- **Measure:** word error rate, computed by `test_kit/measure.py` with [engine from the report]. Both texts lower-cased, NFC-normalised, punctuation removed.
- **Data:** `[file name].csv`, [N] rows; [N] rows excluded because nothing was typed.

## 2. Word error rate by language and volume

| Language | Normal: WER (rows) | Low: WER (rows) | Low vs normal |
|---|---|---|---|
| [language] | [x.x%] ([n]) | [x.x%] ([n]) | [+x% or "no errors at normal"] |
| [language] | [x.x%] ([n]) | [x.x%] ([n]) | [ ] |

**Headline (copied from the report):** [the headline line].

## 3. The ten worst failures

| # | Language | Volume | What was meant | What was typed | Error type (number / name / script / dropped word / other) |
|---|---|---|---|---|---|
| 1 | [ ] | [ ] | [ ] | [ ] | [ ] |
| … | | | | | |
| 10 | [ ] | [ ] | [ ] | [ ] | [ ] |

**Patterns:** [one line each, only for patterns seen in at least [N] rows, e.g. "numbers dropped in low voice: [n] of [N] rows"].

## 4. Three fixes proposed

1. **[Fix]:** [what it changes]. Addresses rows [#, #]. How to test it: [the same sentences, re-measured].
2. **[Fix]:** [ ] Addresses rows [ ]. Test: [ ].
3. **[Fix]:** [ ] Addresses rows [ ]. Test: [ ].

None of these has been built or tested yet unless a line here says so, with its result.

## 5. What this means for Flow in India

[One paragraph. Name only the languages and the volume modes measured above. Say how many speakers and sentences the numbers rest on. Say which differences are large enough to act on and which are within the noise of [N] sentences. Do not generalise to languages, devices or places that were not tested, and do not say anything about Wispr's own measurements, which this test did not see.]
