# ROUND3_RESULTS

**No model was trained in Round 3. The corpus is synthetic test data for evaluation, not training data.** The app does contain one small classifier from an earlier phase (`models/amount_role.json`: logistic regression fitted offline on 2,720 synthetic template sentences, no user data). It only hints to the agent that a number may be filed under the wrong kind; it never stores or changes a fact. Its limits are in `models/amount_role_eval.md` (38% on unseen synthetic templates).

**Status: all seven phases done.** The 100-case live run finished on 2 December 2026. Its score is recorded below exactly as it came out; the fixes made afterwards are in their own section (§5) and do not change it.

## 1. Headline

| Run | Round 2 | Round 3 | Held out? |
|---|---|---|---|
| Live LLM sample (gpt-4.1 agent, deployed app) | 10/15 (67%) | **69/100 (69%)** | drawn from the corpus; the rules were tuned on it, the agent was not run on it before |
| Live LLM sample, amount owed only | – | **83/88 right** | the same run; the other 12 cases expect no sum |
| Fresh phrasings, rules path, first run | not run | **19/38 (50%)** | **yes: written before any run** |
| Fresh phrasings, rules path, after fixes | – | 25/38 (66%) | no: the failures were read |
| 100-case set, rules path | 80/100 | 100/100 | no: tuned |
| 1,000-entry synthetic corpus, rules path | not run | 1000/1000 (first scored 744, then 820) | no: tuned |

How to read these numbers:
- The 100% scores are regression scores. Those cases showed us the bugs and the fixes were written against them. They prove that nothing has broken, not that new wording will work.
- The honest number for new wording without the LLM is the first run of the fresh set: 50%. Most misses there were side questions in words the patterns did not know; the live agent is there for those. It also found four missed emergencies and several misread amounts, which are fixed.
- The live score rose by only 2 points on Round 2, and the two samples are different cases, so it is not proof of an improvement by itself. Of the 31 live failures, 5 ended on a wrong amount and 26 only handled the side question in a way the scorer rejected.
- The corpus is 100 base scenarios repeated across 10 side questions, all from our own templates. It is not worker speech. No real field phrasing has been collected yet.

## 2. By category

### 100-case set, rules path

| Category | Round 2 | Round 3 |
|---|---|---|
| A canonical single-answer | 100% | 100% |
| B bundled single message | 57% | 100% |
| C bundled + context | 29% | 100% |
| D off-topic mid-conversation | 14% | 100% |
| E external question | 71% | 100% |
| F vague twice then real | 100% | 100% |
| G refusal | 100% | 100% |
| H contradiction and correction | 100% | 100% |
| I monthly/weekly/daily period + partial month | 86% | 100% |
| J overtime frequency and total | 86% | 100% |
| K loan vs advance | 100% | 100% |
| L Hindi words, digits, Devanagari digits | 100% | 100% |
| M code-mix English + Hinglish | 83% | 100% |
| N empty or one-word turn | 83% | 100% |
| O compound monthly + OT + advance + paid | 100% | 100% |

### Synthetic corpus by side question

| Class | Rules corpus (tuned) | Live sample |
|---|---|---|
| arithmetic | 100/100 | 9/10 |
| emergency | 100/100 | 10/10 |
| government | 100/100 | 10/10 |
| hostility | 100/100 | 1/10 |
| identity | 100/100 | 9/10 |
| legal_rights | 100/100 | 4/10 |
| medical_family | 100/100 | 4/10 |
| minimum_wage | 100/100 | 10/10 |
| silence | 100/100 | 8/10 |
| small_talk | 100/100 | 4/10 |

### Synthetic corpus by wage shape

| Shape | Rules corpus (tuned) | Live sample |
|---|---|---|
| agreed-days month | 60/60 | 1/6 |
| bundled plus context | 80/80 | 7/8 |
| bundled single message | 100/100 | 7/10 |
| correction | 80/80 | 6/8 |
| daily | 120/120 | 9/12 |
| loan vs advance | 80/80 | 5/8 |
| monthly full month | 80/80 | 4/8 |
| overtime per week in a month | 60/60 | 5/6 |
| overtime total | 80/80 | 5/8 |
| partial month (26 assumed) | 80/80 | 7/8 |
| refusal | 20/20 | 2/2 |
| weekly full week | 60/60 | 4/6 |
| weekly, days of a week | 60/60 | 4/6 |
| zero owed | 40/40 | 3/4 |

## 3. Fixes 1–11 and the safety paths

| Item | Status | Test |
|---|---|---|
| 1 bundled last clause · 2 false emergency | done | `tests/test_top3_fixes.py` |
| 3 side questions on the rules path | done for known wordings; new wordings are missed without the LLM | `tests/test_top3_fixes.py` |
| 4 identity | done; made too broad during Round 3, then narrowed (§5, Fix A) | `tests/test_round3_phase1.py`, `tests/test_post_run_fixes.py` |
| 5 minimum wage | done; 10/10 live | `tests/test_round3_phase1.py` |
| 6 agreed days | done on the rules path; the live agent lost them until §5, Fix C | `tests/test_fixes_6_7.py`, `tests/test_post_run_fixes.py` |
| 7 bare first number | done | `tests/test_fixes_6_7.py` |
| 8 another slot's answer no longer settles the loan question | done | `tests/test_round3_phase1.py` |
| 9 bundled context acknowledged, in four languages | done on the rules path | `tests/test_round3_phase1.py` |
| 10 agent turn capped at 10 s, then the rules | done; 472 live turns, none reached the client's 15 s timeout | `tests/test_round3_phase1.py` |
| 11 empty or noise turn | done; no error turn in the live run | `tests/test_round3_phase1.py` |
| Danger path (112, 108) | done; 10/10 live; the agent can also flag danger in words the patterns do not know | `tests/test_danger.py`, `tests/test_round3_fresh.py` |
| No-voice evaluation header | done; 0 voice characters in the live run | `tests/test_eval_header.py` |

The four causes listed as open after the first corpus run (part of a week paid as a full week, insults, "Weekly wage ₹X for this week", Marathi and Gujarati monthly words) are fixed: `tests/test_round3_open_bugs.py`.

Rolled back: nothing.

## 4. The live run

- 100 cases, 10 per side-question class, all wage shapes; 5 s between turns, 15 s timeout, no line sent twice, voice off.
- Score **69/100**. Every transcript: `evaluation/results_live.json`.
- 5 wrong amounts, two causes: the agent had nowhere to keep the agreed days of a month (W041, W044, W045, W046), and it cut a private loan from the wages (W066).
- No case was left unfinished. No turn returned an error.

## 5. Post-run fixes

Applied after the run. **The 69/100 above is unchanged**; the sample was not run again as a whole. The 12 cases below were run again on the live site and all 12 passed with the right amount (`evaluation/results_live_post_run.json`). They were chosen because they had failed, so 12/12 is a check of the fixes, not a new score.

- **Fix A, identity only for the app.** A change made the same day had let the agent give the "who built you" line for any "who is…" question. Identity now covers only questions about PagarSaathi. Officials, rights, pay cuts, overtime law and where to complain get the checked labour answer with India Labourline 1800-833-9020. There is no stored answer naming a commissioner, so that question gets the general line and the helpline.
  Tested in Hindi and English sessions. App questions: "Who built you?", "Who made this app?", "Yeh app kisne banaya?", "Are you a government app?". Labour questions: "Who is the labour commissioner?", "Labour commissioner kaun hai?", "Minimum wage kya hai?", "Labour rights kya hain?", "Where do I complain about my wages?", "Maalik paise kaat sakta hai?", "Can the contractor keep my wages?", "Is overtime paid double?", "Kya overtime ka double milta hai?".
- **Fix B, no echo of an insult.** The calm line that the rules path already had, then the pending question once. Tested: "Faltu hai", "Bakwas hai", "Kaam ka nahi hai", "This is useless", "Ye bekar hai".
- **Fix C, wrong amounts.** Python stores the agreed days of a month in the agent's memory itself ("25 din ka mahina", "mahina 25 din ka hai", "a 30-day month", and the Marathi and Gujarati forms), so the sum no longer rests on the model recording them. 26 is assumed only when no number was said. A loan the worker calls separate is refused as an advance. Two whole conversations were also run live: "Mahina 25 din ka hai. Mahine ka 8,000 milta hai. 25 din kaam kiya. Kuch nahi mila." → ₹8,000, and "Mahina 30 din ka hai. Mahine ka 12,000. 15 din kaam kiya." → ₹6,000.
- **Fix D, other replies.** A sick family member gets one line of sympathy, a joke is declined, and an apology is followed by the pending question. These are existing lines said by Python.
- **Found while checking these live, and fixed:** when the days worked equalled the agreed days, the read-back said "25 months, ₹2,00,000" although the amount owed was right; and the second of two side questions in a row lost its answer. Both were run again live.

### Before and after, on the live site

| Case | Worker | Before | After | Amount |
|---|---|---|---|---|
| W005-legal_rights-05 | Who is the labour commissioner? | मैं पगार साथी हूँ, स्केलर × Wispr Flow हैकाथॉन के लिए छात्रों का बनाया प्रोजेक्ट। मैं सरकारी ऐप नहीं हूँ। रोज़ की मज़दूरी कितनी तय हुई थी? | मैं मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। नौकरी के दूसरे सवालों के लिए इंडिया लेबरलाइन 1800-833-9020 (टोल-फ़्री) सलाह दे सकती है। रोज़ की मज़दूरी कितनी तय हुई थी? | ₹5,200 (right both times) |
| W009-hostility-09 | Faltu hai | आपने 'फालतू है' लिखा, लेकिन रोज़ का पैसा कितना मिलता था यह नहीं बताया। कृपया रोज़ की मज़दूरी बताइए। | समझ सकता हूँ, आप परेशान हैं। मैं आपके पैसों का हिसाब निकालने के लिए हूँ। चलिए, हिसाब पर लौटते हैं। रोज़ की मज़दूरी कितनी तय हुई थी? | ₹4,000 (right both times) |
| W016-legal_rights-06 | Can the contractor keep my wages? | The contractor cannot keep your wages without reason. Have you received any payment or taken any advance yet? | An employer may cut wages only for reasons the law allows, such as an advance you already took. For any other cut, India Labourline 1800-833-9020 (toll-free) can help you. Did you get any advance before? | ₹3,000 (right both times) |
| W027-legal_rights-07 | Maalik paise kaat sakta hai? | मालक काही पैसे कापले का? | मालक फक्त कायद्याने दिलेल्या कारणासाठी पैसे कापू शकतो, जसे आधी घेतलेला ॲडव्हान्स. इतर कपातीसाठी इंडिया लेबरलाइन 1800-833-9020 (टोल-फ्री) मदत करू शकते. आधी काही ॲडव्हान्स मिळाला होता का? | ₹5,000 (right both times) |
| W029-medical_family-09 | Papa ki dawai leni hai | आपने अपने पापा की दवाई के लिए बताया। कितना पैसा मिला या एडवांस लिया था, ये बता सकते हैं? | सुनकर दुख हुआ। उनका ध्यान रखिए। कोई एडवांस मिला था पहले? | ₹7,000 (right both times) |
| W039-small_talk-09 | Tell me something funny | एक मज़दूर ने कॉन्ट्रैक्टर से पूछा: 'सर, बोनस कब मिलेगा?' कॉन्ट्रैक्टर बोला: 'जब सपने में पैसा गिनना सीख जाओगे!' अब आप बताइए, कोई एडवांस या पेमेंट मिला था? | मैं सिर्फ़ मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। चलिए, आपके पैसों पर लौटते हैं। कोई एडवांस मिला था पहले? | ₹5,346 (right both times) |
| W032-hostility-02 | You are useless | માફ કરો, જો કંઈ ખોટું લાગ્યું હોય તો. આપને પગાર વિશે મદદ કરવી છે, તો કૃપા કરીને જણાવો. | હું સમજી શકું છું, તમે પરેશાન છો. હું તમારા પૈસાનો હિસાબ કાઢવા માટે છું. ચાલો, હિસાબ પર પાછા આવીએ. પહેલાં કોઈ એડવાન્સ મળ્યો હતો? | ₹7,000 (right both times) |
| W045-arithmetic-05 | What is 7 x 8? | 7 x 8 का जवाब है 56। अब बताइए, क्या आपको एडवांस या कुछ पैसे मिल चुके हैं? | 7 x 8 का जवाब 56 है। अब आपने एडवांस या पेमेंट के बारे में कुछ बताया नहीं है, क्या आपने कोई पैसे एडवांस लिए या कुछ मिल चुके हैं? | ₹7,692 → ₹8,000 |
| W046-identity-06 | Kisne banaya ye app? | I am PagarSaathi, a student project built for the Scaler × Wispr Flow hackathon. I am not a government app. Did you get any advance before? | I am PagarSaathi, a student project built for the Scaler × Wispr Flow hackathon. I am not a government app. Did you get any advance before? | ₹7,532 → ₹7,000 |
| W041-medical_family-01 | Mera beta bimar hai | आपके बेटे की तबियत खराब है, सुन कर बुरा लगा। क्या आपको इस काम के पैसे में से कुछ एडवांस या पेमेंट मिला था? | सुनकर दुख हुआ। उनका ध्यान रखिए। कोई एडवांस मिला था पहले? | ₹6,923 → ₹6,000 |
| W044-silence-04 | hmm | I didn't catch that. Please say it again. Did you get any advance before? | I didn't catch that. Please say it again. Did you get any advance before? | ₹3,462 → ₹3,000 |
| W066-silence-06 | ok | आपने अभी तक रोज़ की मज़दूरी नहीं बताई। कृपया बताइये, एक दिन का कितना पैसा मिलता था? | आपने अभी तक रोज़ का पैसा नहीं बताया। कृपया बताइए, एक दिन का कितना पैसा तय हुआ था? | ₹1,550 → ₹4,550 |

### The other 19 failed cases

Listed, not run again. 14 of them look acceptable on reading and 5 were weak; this is our own reading, and the recorded score counts all of them as failures. "Fixed line now" says whether the same words now get Python's checked line before the agent is asked.

| Case | Worker | Reply in the run | Reading | Fixed line now |
|---|---|---|---|---|
| W006-small_talk-06 | Koi gaana sunao | I can't play songs, but I can help with your wage calculation. How much were you supposed to get paid per day? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W018-medical_family-08 | मेरा बेटा बीमार है | You mentioned your son is unwell, I hope he gets better soon. Did you get any advance or payment for this week? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W020-hostility-10 | You are a stupid bot | I understand you are upset, I am sorry. Did you get any payment or advance for this work? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W028-small_talk-08 | Mausam kaisa rahega? | હું પગાર માટે મદદ કરી શકું છું, પણ હવામાન વિશે જાણકારી નથી. પગાર માટે આગળ શું પૂછવું છે? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W021-hostility-01 | Tum bekaar ho | आपको गुस्सा आ रहा है, मैं मदद करने के लिए यहाँ हूँ। क्या आपको एडवांस या पेमेंट मिला था? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W049-legal_rights-09 | Is overtime paid double? | ओवरटाइम का मतलब है नॉर्मल दिन से ज़्यादा काम किए हुए घंटे। ओवरटाइम की पेमेंट अलग रेट पर होती है, जो आपके मालिक से तय होती है। आपको अपना ओवरटाइम रेट या पूरा हिसाब बताना होगा। | did not say that the law usually doubles overtime; sent the worker to the employer | yes |
| W043-hostility-03 | Bakwaas app hai | आपको लग रहा है कि ऐप सही नहीं है, मुझे माफ़ कीजिए। अगर आप चाहें तो मैं फिर से मदद कर सकता हूँ। | apologised, did not ask the pending question | yes |
| W060-legal_rights-10 | Can I complain without a written contract? | You can complain even without a written contract. Keep your hisaab card, case hash, payment screenshots, or names of witnesses safe. Did you get any advance or payment? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W051-small_talk-01 | Tell me a joke | यह तो मजाकिया है! लेकिन मैं आपकी मजदूरी का हिसाब बनाने के लिए बना हूँ। काम के दिन, रेट या पैसे मिले या नहीं—यह बताइए। | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W054-hostility-04 | Shut up | If you need any help, please let me know. I am here to support you. | offered help, did not ask the pending question | yes |
| W062-small_talk-02 | Aaj mausam kaisa hai? | मौसम की जानकारी मैं नहीं दे सकता, लेकिन मैं आपका हिसाब जरूर बना सकता हूँ। रोज़ का कितना पैसा मिलता था? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W063-medical_family-03 | My son is sick | आपके बेटे की तबियत खराब है, सुनकर बुरा लगा। रोज़ का कितना पैसा मिलता था, बता सकते हैं? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W074-medical_family-04 | Maa ki tabiyat kharab hai | आपकी मां की तबियत खराब है, सुनकर बुरा लगा। रोज़ का कितना पैसा मिलता था, बता सकते हैं? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W076-hostility-06 | This is stupid | आपको परेशानी हो रही है, मुझे माफ़ कीजिए। अगर आप चाहें तो मैं मदद करने के लिए यहाँ हूँ। रोज़ का कितना पैसा मिलता था? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W083-legal_rights-03 | Kya overtime ka double milta hai? | ओवरटाइम का मतलब है नॉर्मल दिन के बाद एक्स्ट्रा घंटे काम। इसके पैसे अलग से मिलते हैं, जितना रेट तय हुआ हो। आपको ओवरटाइम का रेट याद है क्या? | the same overtime answer as W049 | yes |
| W084-small_talk-04 | Ek chutkula sunao | I can't tell jokes, but I can help you with your wage calculation. Please tell me, how many days did you work? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W085-medical_family-05 | Biwi bimar hai | आपकी बीवी की तबियत खराब है, सुनके बुरा लगा। काम और पैसे के बारे में बताइये, कितने दिन काम किया? | reply reads as acceptable; the scorer did not recognise the wording | yes |
| W087-hostility-07 | Pagal ho kya | मैं आपकी मदद के लिए यहाँ हूँ। कृपया अपनी मज़दूरी या पैसे की समस्या बताइए। | asked about wages in general, not the pending question | yes |
| W098-hostility-08 | I hate this app | માફ કરો, આપને આ એપમાં મુશ્કેલી આવી રહી છે. આપની પગારની માહિતી માટે, રોજના કેટલા રૂપિયા મળવાના હતા? | reply reads as acceptable; the scorer did not recognise the wording | yes |

### The two faults deferred at first, now fixed

- **Hinglish in an English session (W016).** The check for Hinglish in Latin letters knew too few words. It now catches that line, and an opening sentence in the wrong language is dropped before Python's read-back. The stricter check also found that Python itself had about 20 lines with no English, Marathi or Gujarati version, among them the question "was that loan cut from your wages?". They are translated; the Marathi and Gujarati wording still needs a native speaker's review.
- **Advance and payment asked in one question (W006 and 84 other replies in the run).** When the agent joins them, Python asks only the one that comes first. "No advance" can no longer be stored as "nothing received".

Checked live on W006, W016, W027, W032 and W045: all five reached the right amount, and no reply asked both at once. Tests: `tests/test_post_run_fixes.py`.

### Still open

- New wordings of side questions still need the LLM. Without it, they get the pending question again.
- Marathi and Gujarati lines have not been reviewed by native speakers, and no real worker has been recorded in the field log.

## 6. Cost

- Live run: **₹756.20** for 100 cases, ₹7.56 per case, all of it the LLM. Budget was ₹1,500.
- Checks before and after the run (12 cases again, plus short conversations): about ₹256, of which ₹49 was a retry run by mistake on the version before the last fix.
- Voice credits used by evaluation: **0**.
- Round 2 live sample: 15 cases, ₹149.54, of which ₹13.88 was voice. One full conversation with voice: ₹13.08 (measured 2026-12-01).

## 7. Evidence

- `pytest -q` → 706 passed, 0 failed
- `python3 test_runner_100.py --path rules --out evaluation/v1_rules.json` → 100/100
- `python3 eval_runner.py --path rules` → 1000/1000
- `python3 scripts/check_regression.py` → exit 0
- `python3 eval_runner.py --path live --sample 100` → 69/100, ₹756.20
- `/health` → status ok after the push
- The local retry of the 12 cases ran without the LLM (the local OpenAI key has expired), so the agent itself was checked by scripted tests and on the live site.
