# Labour-law questions: the curated answers

`legal_corpus_qa.json` holds **25 worker questions**, each answered by **one section** of the Code on Wages 2019 or the
Occupational Safety, Health and Working Conditions Code 2020. They are found by `rag.retrieve(query, kinds="legal_qa")`
in the same TF-IDF index as the law and the resources (`rag.py`). No model is fitted; the file is a lookup table.

## Where the answers come from

- **Hand-curated, not Kaggle.** The Kaggle Indian legal Q&A dataset needs a signed-in account to download, and its
  answers are not tied to a section we hold. Each answer here restates only the section it cites, read from
  `legal_corpus.json` (India Code PDFs).
- **Every `source_url` is the India Code link of that section in `legal_corpus.json`.** `tests/test_legal_handler.py`
  checks that each entry's act, section and link match the law corpus, and that no answer names an act or a section in
  its own text (the section is named once, in the citation the reply adds, so the citation check keeps it).
- **Languages:** each answer is in English, Hindi (Devanagari) and Hindi (Roman). In Marathi, Gujarati, Bengali, Kannada,
  Punjabi, Tamil and Telugu the reply names the section and India Labourline 1800-833-9020 instead of an English answer.
- **Hindi script:** the entries are searched by Roman (Hinglish) keywords. A question typed in Devanagari ("मेडिकल लीव
  पर नौकरी जा सकती है?") is first turned word by word into those keywords (`router.DEV_WORDS`, about 140 words), so it
  finds the same answer as the Roman question.
- **Not covered, on purpose:** dismissal or termination during illness, and PF or ESI in general. The Industrial
  Relations Code and the Code on Social Security are not in the law corpus, so the answers say what is not covered and
  give India Labourline rather than guess.

## How a question reaches an answer

`router.classify(text)` reads the first line of a conversation, before any wage number is given:

- **wage** (the default when unsure): anything with a number, a wage word, a wage-dispute subject the existing checked
  answers cover (overtime, a cut, unpaid wages, a complaint, proof), a sick family member, or a yes or no.
- **legal:** a labour-law question that is not about the sum (medical leave, "can I lose my job", "can I get an
  advance in an emergency?", the minimum wage, PF, rights, the law). The reply is the best curated answer, its section
  in brackets, then "This is not about your wage case. Shall we talk about the money?".
- **offtopic:** arithmetic (worked out by a small parser over `+ - * /`, no `eval`), who we are, or a polite no, then
  "Shall we talk about the money?".

"haan" / "yes" after either reply opens the wage flow at its first question. "nahi" / "no" gets a thank-you and the
offer to save the question as a note under "My cases" for a week. Neither path calls the LLM.

## The 25 entries

| # | Question | Section |
|---|---|---|
| 1 | Do I get paid leave if I fall sick or need medical leave? | OSH Code 2020 §32 |
| 2 | Can I lose my job if I take a month of medical leave? | OSH Code 2020 §32 |
| 3 | Can I get an advance in an emergency? | Code on Wages 2019 §23 |
| 4 | Can my employer cut a loan from my wages? | Code on Wages 2019 §24 |
| 5 | What is the minimum wage? Can I be paid less? | Code on Wages 2019 §5 |
| 6 | What is the minimum wage in Maharashtra? Who fixes it? | Code on Wages 2019 §6 |
| 7 | Can women be paid less than men for the same work? | Code on Wages 2019 §3 |
| 8 | What is the overtime rate? | OSH Code 2020 §27 |
| 9 | Can my employer force me to work overtime? | OSH Code 2020 §27 |
| 10 | How many hours a day can I be made to work? | OSH Code 2020 §25 |
| 11 | Do I get a weekly day off? | OSH Code 2020 §26 |
| 12 | What can my employer cut from my wages? | Code on Wages 2019 §18 |
| 13 | Can my employer fine me? | Code on Wages 2019 §19 |
| 14 | Can they cut pay for days I was absent? | Code on Wages 2019 §20 |
| 15 | Can wages be paid in cash? | Code on Wages 2019 §15 |
| 16 | By when must my wages be paid? | Code on Wages 2019 §17 |
| 17 | I was removed or I quit. When do I get my last wages? | Code on Wages 2019 §17 |
| 18 | Where do I complain about unpaid wages? | Code on Wages 2019 §45 |
| 19 | How long do I have to file a claim? | Code on Wages 2019 §45 |
| 20 | Who has to prove that I was paid? | Code on Wages 2019 §59 |
| 21 | The contractor did not pay. Can the company pay me? | OSH Code 2020 §55 |
| 22 | Can the contractor take a commission from my pay? | OSH Code 2020 §49 |
| 23 | I am a migrant worker. Do I get PF and ESI? | OSH Code 2020 §60 |
| 24 | Do migrant workers get travel money to go home? | OSH Code 2020 §61 |
| 25 | Am I paid for working on my day of rest? | Code on Wages 2019 §13 |
