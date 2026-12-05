# Indian voice test kit: report

> **SAMPLE DATA.** These rows were made up to test the script. The numbers below are not measurements of any dictation app and must not be quoted.

- **Input:** `sample.csv`, 8 rows
- **Scored:** 7 rows. **Excluded (empty `actual_text`):** 1
- **WER engine:** built-in word-level Levenshtein (jiwer is not installed)
- **WER:** word errors (substitutions + deletions + insertions) ÷ words intended, summed over the rows in each cell. Both texts are lower-cased, NFC-normalised and stripped of punctuation first.

## Headline

Sample only: Low-voice dictation is worse than normal volume in Hinglish / English: WER 66.7% at low volume against 0.0% at normal volume (no relative figure: normal volume had no errors).

## WER by language and volume

| Language | Normal: WER (rows) | Low: WER (rows) |
|---|---|---|
| Hindi (`hi`) | 0.0% (1) | 28.6% (1) |
| Hinglish / English (`en-mix`) | 0.0% (1) | 66.7% (1) |
| Marathi (`mr`) | 0.0% (1) | 14.3% (1) |
| Gujarati (`gu`) | 0.0% (1) | — (0) |

## The ten worst rows

| # | Row | Language | Volume | WER | Intended | Dictated |
|---|---|---|---|---|---|---|
| 1 | s4 | en-mix | low | 66.7% | thekedar ne 3000 advance diya tha | the cadre ne 300 advance diya |
| 2 | s2 | hi | low | 28.6% | इस हफ़्ते मैंने 6 दिन काम किया | इस हफ्ते मैंने दिन काम किया |
| 3 | s6 | mr | low | 14.3% | मी पाच दिवस काम केलं रोज सातशे | मी पाच दिवस काम केलं रोज |
| 4 | s1 | hi | normal | 0.0% | इस हफ़्ते मैंने 6 दिन काम किया | इस हफ़्ते मैंने 6 दिन काम किया |
| 5 | s3 | en-mix | normal | 0.0% | thekedar ne 3000 advance diya tha | thekedar ne 3000 advance diya tha |
| 6 | s5 | mr | normal | 0.0% | मी पाच दिवस काम केलं रोज सातशे | मी पाच दिवस काम केलं रोज सातशे |
| 7 | s7 | gu | normal | 0.0% | મને હજી સાતસો રૂપિયા મળ્યા નથી | મને હજી સાતસો રૂપિયા મળ્યા નથી |
