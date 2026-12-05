# Collecting the sentences

The kit measures where dictation goes wrong in Indian languages, at normal and at low volume. It needs real sentences from real people, written down exactly.

## Before any row: consent

Read this to each speaker and record their answer in `notes` as `consent: yes`. If they don't say yes, record nothing.

> "Hum ek test kar rahe hain ki phone ki likhne wali awaaz Indian bhashaon mein kitni sahi hai. Aap 25 chhote vaakya bolenge. Aapka naam, number ya awaaz hum nahi rakhenge, sirf likha hua text. Theek hai?"
> ("We're testing how well phone dictation writes Indian languages. You'll say 25 short sentences. We won't keep your name, number or voice, only the text. Is that all right?")

## How many

- **25 sentences per language** you test. The first round is Hinglish (`en-mix`), Hindi (`hi`), Marathi (`mr`) and Gujarati (`gu`): 100 sentences. The kit also accepts `bn`, `kn`, `pa`, `ta`, `te`.
- **Each sentence twice:** once at normal volume (`mode = normal`), once in a low voice, as on a bus (`mode = low`).
- **One row per attempt.** A sentence said twice is two rows. If an attempt is repeated, that's another row; don't overwrite.

## What to write

| Column | Write |
|---|---|
| `row_id` | A running number, e.g. `mr-07-low` |
| `language` | One of `hi, en-mix, mr, gu, bn, kn, pa, ta, te` |
| `intended_text` | What the speaker meant, **exactly as they say it**, in the script they would write it in. Ask them if unsure. Don't tidy, translate or paraphrase. Numbers as digits if they say digits, as words if they say words. |
| `mode` | `normal` or `low` |
| `actual_text` | Exactly what the dictation typed, copied, mistakes included. Leave empty if nothing came out. |
| `notes` | `consent: yes`, the device and app (e.g. "Android, Wispr Flow"), the place type (home, street, bus), anything odd |

No names, phone numbers, or audio in the file.

## Which sentences

Everyday work talk with numbers and names in it, the way people really speak: "Thekedar ne 3000 advance diya tha", "मी पाच दिवस काम केलं", "Ramesh bhai ne Monday ko paise dene bola". Mix in some sentences with only numbers, and some with a person's or a place's name. Each speaker should say their own sentences, not read from a list.

## Then

```
python3 test_kit/measure.py your_file.csv
```

This writes `test_kit/REPORT.md`. Nothing goes over the network.
