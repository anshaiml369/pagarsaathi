# Scaling PagarSaathi

What it costs now, what it would cost at lakhs of users, and what has to change. Every figure is marked **[MEASURED]**, **[LIST PRICE]**, **[ASSUMED]** or **[NOT BUILT]**.

## 1. Cost per turn today

One spoken turn uses up to three paid services: one speech-to-text call, one LLM turn (the agent may call the model more than once inside it) and one text-to-speech call.

| Part | Per turn | Basis |
|---|---|---|
| LLM (`gpt-4.1`) | **₹1.60** | [MEASURED] 100 live conversations, 472 turns, ₹756.20 in all (2 December 2026) |
| Speech-to-text (Saaras v4) | **₹0.04** | [MEASURED] 24.8 seconds over 5 spoken answers at ₹0.49 a minute (4 December 2026) |
| Text-to-speech (Bulbul v4-flash) | **₹0.32** | [MEASURED] 802 new characters over 5 replies at ₹2 per 1,000 |
| Rules, arithmetic, law search | **₹0** | [MEASURED] about 0.4 ms for a rules turn and 0.3 ms for a law search on a laptop |
| **Total** | **about ₹1.96** | |

Per conversation: **₹9.36** on average (₹7.56 LLM + ₹1.80 speech). The one full voice conversation run on the live site cost **₹12.87**. The LLM is about 80% of the bill. Prices assume $1 = ₹85 and exclude GST and hosting.

## 2. At 1 lakh users a day

With one conversation each and nothing changed: **about ₹9.4 lakh a day** (₹9.36 × 1,00,000), and up to ₹12.9 lakh if every conversation were as long as the one full voice run. **That is not affordable for a free service, and we do not plan to run it that way.**

The app as deployed could not serve that load either. It runs as one process, keeps open conversations in memory and stores cases in one SQLite file. Before adding servers, open conversations must move to a shared store (such as Redis) and cases to a server database (such as Postgres). **[NOT BUILT]**

## 3. The rules path is the guarantee

The rules path is plain Python. It finishes 100 of 100 conversations in our test set, makes no model call and has no per-use fee. Once conversations are in a shared store, it can run on any number of servers behind a load balancer.

Two limits belong next to that claim:

- **100/100 is a regression score.** The rules were fixed against those cases. On 38 conversations in new wording, written before any run, the first score was **19 of 38 (50%)**.
- **Speech is not free.** A rules conversation still needs the worker's voice turned into text and the reply spoken: about ₹1.80, unless the browser's own voice is used.

## 4. The four levers

**(a) Route by complexity. [NOT BUILT]** Today the order is the other way round: with a key set, most turns go to the LLM, and the rules take over when it fails or for fixed answers (danger, identity, labour law). At scale the rules go first. A standard line such as "6 din kaam kiya" or "roz 700" is read by Python, and the LLM is called only when the rules cannot place what was said or the worker asks something new. The read-back to the worker stays, so a misread number is still caught before any sum.

**(b) Cache identical turns by hash. [PARTLY BUILT]** Voice clips are already cached by a hash of the text and the voice, so a repeated line is spoken without a new charge. The same can be done for LLM decisions, with a hash of the language, the pending question, the facts so far, the cleaned-up message and the prompt version. Only answers with no names, places or free-form story may be shared between workers, which keeps the hit rate modest.

**(c) A small extraction classifier. [NOT BUILT]** Most turns only need the numbers and their kinds: days, rate, advance, paid. A small model fine-tuned for that job could aim to cover 80% of turns without a large model. That 80% is a target, not a result. It needs real, consented worker phrasings. Eight testers (contract workers and domestic staff) were recorded in December 2026; their phrasings are in the videos and not yet written up (`docs/FIELD_TEST_LOG.md`), and ten conversations are far short of a training set.

**(d) Law from a cached index. [BUILT]** The 200 sections are indexed once and the index is reused (`rag.py`). A question is matched against it in memory in about 0.3 ms, with no embedding call and no network. Messages without a wage-dispute signal are not searched at all.

## 5. In one sentence

> The rules path is the guarantee at any scale. At lakhs of users we shift workload from the LLM to the rules and to cached retrieval — not the other way around. The LLM is an experience layer that degrades gracefully; the arithmetic and the evidence record never depend on it.

## 6. Projection with levers (a) and (b)

Assumptions: one conversation per user per day; 4.72 turns each [MEASURED]; the rules settle **50%** of turns [ASSUMED, from the held-out score above, which counts conversations, not turns]; the cache serves **10%** [ASSUMED]; the full model gets the remaining **40%** at ₹1.60; speech costs ₹1.80 a conversation with no cached clips.

| Users a day | LLM turns avoided by rules | Served by cache | Need the full model | Estimated cost a day | Today's design |
|---|---|---|---|---|---|
| 1,000 | 2,360 | 472 | 1,888 | **₹4,825** | ₹9,360 |
| 10,000 | 23,600 | 4,720 | 18,880 | **₹48,248** | ₹93,600 |
| 1,00,000 | 2,36,000 | 47,200 | 1,88,800 | **₹4.8 lakh** | ₹9.4 lakh |
| 10,00,000 | 23,60,000 | 4,72,000 | 18,88,000 | **₹48.2 lakh** | ₹93.6 lakh |

- **The floor is speech.** With no LLM at all, 1 lakh users a day still cost about ₹1.8 lakh in speech at list price. Cached clips, browser voices and volume pricing would lower it.
- **The biggest unknown is the 50%.** If real workers' wording is harder, the rules settle fewer turns and the cost rises. Only a field test can tell.
- Not included: hosting, support staff, GST, retries, and any volume discount.
