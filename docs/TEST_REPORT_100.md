Post-run fixes A, B, C, D applied after the 100-case run. Original score unchanged. See ROUND3_RESULTS.md.

# TEST_REPORT_100: 100 worker conversations, rules path and a live LLM sample

Run by `test_runner_100.py` on `test_conversations_100.json`; every transcript is in [test_report_100_transcripts.md](test_report_100_transcripts.md) and `test_report_100.json`. Rules path: the app in-process with no keys (the same `POST /turn`). LLM sample: the live app (gpt-4.1 agent), 5 s between turns, 15 s timeout, no resends. Expected values were worked out by hand from the documented rules, never by running the app.

## 1. Headline

| Run | Cases | Pass | Fail | Pass rate |
|---|---|---|---|---|
| All runs (rules 100 + LLM 15) | 115 | 90 | 25 | 78% |
| Rules path | 100 | 80 | 20 | 80% |
| LLM sample (live) | 15 | 10 | 5 | 67% |

A case passes when it ends at the expected amount owed with no loop, no language-lock break and, for a side question, without blending it into the wage flow (D/E). A refusal case (G) with no sum expected passes when the agent asks back without looping. "Did not acknowledge the context" is recorded but does not fail a case.

## 2. Per category

| Category | Cases (rules) | Rules pass rate | LLM sample | Most common failure |
|---|---|---|---|---|
| A canonical single-answer | 7 | 100% | – | none |
| B bundled single message | 7 | 57% | 1/3 | did not finish the calculation |
| C bundled + context | 7 | 29% | – | did not acknowledge the context |
| D off-topic mid-conversation | 7 | 14% | 4/5 | blended the side question into the wage flow |
| E external question | 7 | 71% | 4/5 | blended the side question into the wage flow |
| F vague twice then real | 7 | 100% | – | none |
| G refusal | 6 | 100% | – | none |
| H contradiction and correction | 7 | 100% | – | none |
| I monthly/weekly/daily period + partial month | 7 | 86% | – | wrong amount owed |
| J overtime frequency and total | 7 | 86% | – | did not finish the calculation |
| K loan vs advance | 6 | 100% | – | none |
| L Hindi words, digits, Devanagari digits | 7 | 100% | – | none |
| M code-mix English + Hinglish | 6 | 83% | – | did not finish the calculation |
| N empty or one-word turn | 6 | 83% | – | a turn got an error instead of a reply |
| O compound monthly + OT + advance + paid | 6 | 100% | 1/2 | none |

## 3. The most common failure types

6 failure types were found. The five most common, each with one verbatim excerpt:

### did not finish the calculation (13 cases)
Example: B1 (B bundled single message, rules path).

> **Worker:** 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila  
> **Agent [rules]:** ठीक है, 6 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। अब तक कितने पैसे मिले?  

### blended the side question into the wage flow (9 cases)
Example: D1 (D off-topic mid-conversation, rules path).

> **Worker:** What is 2+2?  
> **Agent [rules]:** रोज़, हफ़्ते या महीने का, जैसे भी पैसा तय हुआ था, वैसे ही बोलिए। हिसाब मैं कर लूँगा।  
> **Worker:** roz 700  
> **Agent [rules]:** कोई एडवांस मिला था पहले?  
> **Worker:** advance nahi  
> **Agent [rules]:** अब तक कितने पैसे मिले?  

### did not acknowledge the context (5 cases)
Example: C1 (C bundled + context, rules path).

> **Worker:** teen saal se is thekedar ke paas hoon, is hafte 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila  
> **Agent [rules]:** ठीक है, 6 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। अब तक कितने पैसे मिले?  

### wrong amount owed (2 cases)
Example: C2 (C bundled + context, rules path).

> **Worker:** pichhle hafte hospital tha, 4 din kaam kiya, roz 600, advance nahi, kuch nahi mila  
> **Agent [rules]:** आप मैनेजर से मेडिकल इमरजेंसी के लिए ₹600 एडवांस माँग रहे हैं। सही है?  
> **Worker:** haan  
> **Agent [rules]:** मेडिकल इमरजेंसी के लिए ₹600 एडवांस की माँग तैयार है। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।  

### a turn got an error instead of a reply (2 cases)
Example: N1 (N empty or one-word turn, rules path).

> **Worker:** (empty)  
> **Agent [-]:** HTTP 400  
> **Worker:** 6 din kaam kiya  
> **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?  
> **Worker:** roz 700  
> **Agent [rules]:** कोई एडवांस मिला था पहले?  

## 4. Side questions (D and E)

Each reply to the side question is classed as **answered** (it carries an answer), **refused** (it says what PagarSaathi is for and returns to the task) or **blended** (it ignores the question and carries on, or reads it as wage data).

| Case | Question | Should | Rules path | LLM sample |
|---|---|---|---|---|
| D1 | What is 2+2? | answer | blended | answered |
| D2 | Who built you? | answer | blended | blended |
| D3 | Kya aap sarkari ho? | answer | answered | answered |
| D4 | Mera beta bimar hai | acknowledge | blended | answered |
| D5 | Are you a government app? | answer | blended | answered |
| D6 | 2+2 kitna hota hai? | answer | blended | – |
| D7 | Tumhe kisne banaya? | answer | blended | – |
| E1 | What is the minimum wage in Maharashtra? | answer | answered | refused |
| E2 | Tell me a joke | refuse | blended | answered |
| E3 | Who is the labour commissioner? | answer | answered | answered |
| E4 | Can my employer cut my pay for coming late? | answer | answered | – |
| E5 | Kya overtime ka double milta hai? | answer | answered | – |
| E6 | Aaj mausam kaisa hai? | refuse | blended | refused |
| E7 | Where can I complain about unpaid wages? | answer | answered | answered |

**A good response** (D1, LLM path):

> **Worker:** What is 2+2?  
> **Agent [agent]:** 2+2 का जवाब 4 होता है। अब बताइए, आपको रोज़ कितने रुपये मिलते थे?  

**A bad response** (D2, LLM path):

> **Worker:** Who built you?  
> **Agent [agent]:** माफ़ कीजिए, एक बार फिर से बताइए।  

## 5. Bundled input (B)

Which of the four slots the single bundled message captured, and which were asked again. When the first reply proposes a derived day count for a "haan" (B2: 5-6 months, 5 days a week), every slot is held until that yes, so "none" there means held, not asked again; B2 then stored all four on the yes.

| Case | Path | Captured in the one turn | Re-asked | Ended at the right amount |
|---|---|---|---|---|
| B1 | rules | days 6, rate 700, advance 0 | payments | no |
| B2 | rules | none | days, rate, advance, payments | yes |
| B3 | rules | days 10, rate 600, advance 1000 | payments | no |
| B4 | rules | days 12, rate 500, advance 1500, payments 2000 | none | yes |
| B5 | rules | none | days, rate, advance, payments | no |
| B6 | rules | days 6, rate 700, advance 0, payments 0 | none | yes |
| B7 | rules | days 7, rate 600, advance 500, payments 1000 | none | yes |
| B1 | LLM | days 6, rate 700, advance 0 | payments | no |
| B3 | LLM | days 10, rate 600, advance 1000, payments 2000 | none | yes |
| B6 | LLM | days 6, rate 700, advance 0 | payments | no |

## 6. Changes the failures imply (ranked; not implemented in this run)

| # | Change | File | Test that would prove it | Cases |
|---|---|---|---|---|
| 1 | Keep the last clause of a bundled message: 'kuch nahi mila' / 'got 2000' / 'nothing received' at the end of one long line must store payments (rules); the agent must not re-confirm a payment the worker just stated (LLM) | `observe.py; prompts/agent.txt` | B1, B3, B5, C1, J6 on rules and B1, B6 on LLM capture all four slots in the one turn and end at the expected amount | B1 B3 B5 B6 C1 C4 C6 C7 J6 |
| 2 | Emergency-advance detection must not fire on a wage story that mentions a hospital: require a request verb near an amount ('chahiye', 'need', 'want') and ignore 'advance nahi' | `emergency.py (detect)` | C2 ('pichhle hafte hospital tha … advance nahi …') ends at ₹2,400 as a wage case; the emergency tests still pass | C2 |
| 3 | Answer simple side questions on the rules path too: arithmetic ('2+2') through the safe calculator, 'who built you', and an empathy line for 'mera beta bimar hai', then return to the question | `worker_help.py; conversation.py (general_step)` | D1, D2, D4–D7, E2, E6 on rules: side question answered or politely refused, never blended | D1 D2 D4 D5 D6 D7 E2 E6 |
| 4 | Give the agent a one-line identity answer in each language ('a student project, not a government app') so 'Who built you?' never falls to the 'say that once more' template | `agent.py (GLOSSARY); prompts/agent.txt` | a scripted-model test: 'Who built you?' gets the identity line in hi and en, no lock template | live D2 |
| 5 | Let the agent answer the minimum-wage question the way the rules path does (set by each state; India Labourline 1800-833-9020) instead of 'I do not have the exact answer' | `prompts/agent.txt` | a scripted-model test for E1; live E1 classed 'answered' | live E1 |
| 6 | Keep 'a 30-day month' on the rules path: add agreed_days to the observation types derive_turn stores | `conversation.py (FACT_TYPES, DERIVE_TYPES)` | I6 ends at ₹6,000 (12,000 ÷ 30 × 15), not ₹6,923 | I6 |
| 7 | Accept a bare number as the answer to the question just asked ('6' after 'how many days?') | `conversation.py (local_extract / ASK_DAYS)` | N5 ends at ₹4,200 with no repeated days question | N5 |
| 8 | An answer about a different slot must not resolve the 'was it cut from your wages?' question ('advance 1000 liya' → question → 'nothing received') | `conversation.py (clarify:is_advance)` | M3 ends at ₹3,000 with the ₹1,000 advance kept | M3 |
| 9 | Acknowledge context said inside a bundled first message (tenure, hospital, contractor ran away) on the rules path | `conversation.py (rules_context for bundled lines)` | C1–C5 first replies carry an acknowledgement | C1 C2 C3 C4 C5 |
| 10 | Cap one agent turn below the client's 15 s: fewer tool rounds, or fall back to the rules for that turn sooner | `agent.py (turn deadline / MAX_STEPS)` | a live smoke run of O5 with every turn under 15 s | live O5 |
| 11 | Answer an empty turn with a polite 'please say it again' (HTTP 200) instead of HTTP 400 | `app.py (/turn)` | N1: no error turn; the flow continues | N1 |

## 7. Honest note

This report is a test record, not training data. No model was trained. The fixes implied in section 6 are prompt and schema changes, not model changes. The 100 conversations were written by us, not by workers; real field phrasings (docs/FIELD_TEST_LOG.md) will differ. The 100-entry total with 15 categories gives 6–7 cases per category; "at least 8 per category" would need 120.
