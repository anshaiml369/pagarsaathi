# Legal citations: corpus, index and checks

PagarSaathi can name the section of law behind an answer, with a link to the official text. This page says where the text comes from, how a section is found and what stops an invented one. It is information, not legal advice.

## Which law applies today

| Act | Status | Sections here |
|---|---|---|
| Code on Wages 2019 | **In force** since 21 November 2025 | 69 (all) |
| Occupational Safety, Health and Working Conditions Code 2020 | **In force** since 21 November 2025 | 27 (hours and overtime, contract and migrant labour, repeal) |
| Minimum Wages Act 1948 | Repealed by the Code on Wages 2019, section 69 | 37 |
| Payment of Wages Act 1936 | Repealed by the Code on Wages 2019, section 69 | 32 |
| Contract Labour (Regulation and Abolition) Act 1970 | Repealed by the OSH Code 2020, section 143 | 35 |

**Total: 200 sections.** The three older acts are kept because wages earned before 21 November 2025 may fall under them. They are never cited to a worker as today's law: `retrieve()` leaves them out unless `include_repealed=True`. The OSH Code sections were added because they replaced the 1970 act.

## Source

- **India Code**, the Government of India's site for acts: https://indiacode.gov.in. `scripts/build_legal_corpus.py` downloads five PDFs and cuts them at their own section headings. Read on 4 December 2026.
- Each entry: `act, section, title, text, source_url, status` and, for a repealed act, `replaced_by`. The link opens the PDF at the page where the section starts.
- The two Codes are the central copies from the Ministry of Labour. For the older acts India Code's central copies of the 1936 and 1970 acts are poor scans, so the clean-text copies uploaded there by a state are used. They include some state amendments.
- **If any section on an act's contents page is not found, the build stops.** That check caught one section that had been merged into the one before it. The text of the two Codes was also compared with a second, independent copy (GSMS-B/indian-legal-knowledge-base-json on GitHub).
- **Not used:** the Kaggle set "Indian Labour & Corporate Law (JSON)". Several of its sections start in the middle of a sentence, it has no source links, and its "Payment of Wages 1937" file holds procedural rules, not the act.

## Index

TF-IDF with scikit-learn (pinned in `requirements.txt`): words and word pairs, with the section heading counted three times. It is offline and free, builds in about a second and answers in under a millisecond.

- Built in the background when the app starts and saved to `rag_index.pkl` (not in git). It is reused while the corpus, the indexing code and the scikit-learn version are the same, and rebuilt when any of them changes.
- **Why not BGE-m3 and Chroma:** the model is a download of about 2 GB for 200 short texts, on a small server. With many more acts, or judgments, embeddings would be worth it.
- **The limit of TF-IDF:** it matches words, and the acts are in English. So a Hindi, Marathi, Gujarati or Hinglish question is searched with English legal words for its subject (`SIGNALS` in `rag.py`): unpaid wages, overtime, cuts and advances, minimum wage, complaint, proof. A question outside those subjects gets no citation.

## From a question to a citation

1. `conversation.attach_citations` runs before the reply. A message with a wage-dispute signal gets its top 3 sections on the frame; any other message gets none.
2. A question about the law is answered by Python, not the LLM. `rag.SAYS` holds one plain sentence per section in four languages, written from the section's text, for sections 5, 14, 18, 45 and 59 of the Code on Wages. It is said only if that section was retrieved.
3. `rag.check` reads every finished reply, whoever wrote it. A sentence that names an act or a section is removed unless it names exactly one act and one section and that pair was retrieved. If nothing is left, the India Labourline answer is said instead. The LLM is not asked to try again: removing the sentence is certain and costs nothing.
4. `/turn` and `/voice` return `citations: [{act, section, title, source_url, score, cited}]`. `cited` is true only for the one the reply names. The page draws a chip for that one and nothing for the others.
5. A result with money still owed also gets a chip: section 17, the time limit for paying wages.

The link is on the chip, not in the sentence, because the sentence is spoken aloud.

## Limits

- The plain sentences were written for this project and have **not been reviewed by a lawyer**. The Marathi and Gujarati ones have not been reviewed by a native speaker.
- They are short, so exceptions are left out. For example, section 14 applies where a minimum wage has been fixed for the work, and section 45 allows a later claim for a good reason.
- State rules, notified minimum wage rates and court judgments are not in the corpus. The app never states a minimum wage amount.
- The check covers named acts and sections. It cannot judge a claim about the law that names neither.
