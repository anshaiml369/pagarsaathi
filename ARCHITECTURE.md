# PagarSaathi: architecture decision

## 1. Do we need a custom neural network (an RNN or LSTM)?

**No.**

The design we build (an LLM policy plus a frame) already is the recurrent architecture that was proposed. It just doesn't need training.

| RNN idea | PagarSaathi |
|---|---|
| Hidden state | **The frame**: the four numbers (`days`, `rate`, `advance`, `payments`), `context_notes`, `unresolved`, `last_question`, `turn_count` |
| Input at step *t* | The worker's latest Wispr Flow message |
| Cell function | **The LLM policy** (`prompts/policy.txt`): reads the frame, the whole transcript and the input |
| Output and new state | A JSON action (`ask_slot`, `clarify`, `acknowledge_context`, ...), the line to say, and the facts it heard. Python validates those facts and writes the next frame. |

Each turn reads the state and the input, then returns an action and an updated state. That is the loop the RNN proposal describes.

The difference is in where the knowledge comes from:
- A **trained** RNN or LSTM dialogue-state tracker learns that cell function from data. It would need thousands of labelled Hinglish wage-dispute dialogues, and no such dataset exists.
- A **prompted** LLM already reads Hinglish, Devanagari, digits and spelled-out numbers, and it can follow the rules we write.

In two days a small model trained on a few hundred synthetic examples would do worse than the prompted LLM on exactly the inputs that matter: bundled sentences, context, corrections and code-mixing. So we do not build one.

## 2. Three architectures compared

| | What it is | Data needed | Time to build | Expected accuracy | Risk |
|---|---|---|---|---|---|
| **(a) Fine-tuned small classifier + LLM** | A small model (for example IndicBERT or MuRIL) tags each number with a slot; an LLM only writes the reply | A few thousand labelled Hinglish utterances, each number tagged with its slot | 2–4 weeks, including labelling | High on the patterns in its training data; weak on context it has never seen (hospital, a loan) | Needs a labelled dataset we don't have; drifts as real phrasing changes |
| **(b) RNN or LSTM dialogue-state tracker** (the original proposal) | A recurrent network carries the dialogue state across turns and predicts slot values and the next action | Thousands of complete annotated dialogues | 4–8 weeks | Below (a) and (c) until there is a lot of data; it has no knowledge of the world beyond its training dialogues | Not feasible now: there is no data, and it would lose to a prompted LLM |
| **(c) LLM policy + frame** (what we build) | The LLM decides each move from the frame and transcript; Python validates numbers, breaks loops and does the maths | None to start; a prompt, plus a held-out test set to measure it | Days | Measured in [EVALUATION.md](EVALUATION.md) | Cost and latency per turn; needs an API key (rules take over without one) |

**(a) and (b) are optional future work. They are not built in this run.** Real conversations from a pilot, once anonymised and labelled, could later train (a) as a cheaper, faster slot reader underneath (c).

## 3. Honest limitations of (c)

- **Cost per turn.** Every worker message is one or more LLM calls (`gpt-4.1`, the tool-using agent; measured cost per case in README, "Cost per case"), plus one Sarvam voice clip.
- **Latency.** The LLM takes about 2 s per turn. Live turns measured 6–16 s, because the Sarvam voice is added on top. The LLM gets at most 8 s per turn (`LLM_TIMEOUT_S`); after that the turn uses the rules.
- **It needs keys.** Without an OpenAI or OpenRouter key, the built-in rules run instead. They handle a few known topics (hospital, loan, years, "ek hafta") but are much less flexible. The evaluation reports them separately as `v3-fallback`.
- **It cannot settle a truly contradictory account.** If the worker's own figures conflict and they cannot resolve them, the agent can ask and read back, but it cannot know which figure is true. After the turn cap it points them to a union or a helpline.
- **No learning.** The policy does not improve from conversations. Every change is a prompt or code change, checked against the test set.
- **One work period at a time.** It works out one stretch of work, such as a week or a month, at one daily rate. Overtime, half days and several rates are not modelled.

## 4. Observations and derivation (Phase 16)

### The old frame and the new frame

**Old (v3).** The frame held four slots: `days`, `rate`, `advance` and `payments`. The agent's job was to fill each one with a number the worker said.
- When the worker said "kuch 5-6 mahine", there was no day count to fill, so v3 asked "kitne din?" again.
- Then "har hafte ke paanch din" arrived, and the 5 was taken as **5 days of work**.
- The proof conversation ended at ₹0 outstanding instead of ₹700. See the A1 row in [EVALUATION.md](EVALUATION.md).

**New (v4).** The frame stores **observations**: what the worker actually said, tagged by type.

| Type | Example |
|---|---|
| `period` | "5-6 mahine" → `{value: "5-6", unit: "month", range: [5, 6]}` |
| `frequency` | "hafte mein 5 din" |
| `explicit_days` | "26 din" |
| `rate` | per day, per week, per month or per trip, with an optional range |
| `trips` | trips per day |
| `advance` | can be marked `ambiguous` |
| `payment` | an amount received |
| `deduction` | an amount cut |
| `bonus` | an amount promised |
| `context` | something said outside the numbers |

From these, `derive.py`, which is pure Python, computes `canonical` (the four numbers and the outstanding amount), a `derivation` entry for each number, and an `ambiguity` list.
- Each `derivation` entry holds `{value, formula, source, confirmed, assumption}`.
- Each `ambiguity` item holds `{slot, kind, blocking, question}`.

**A derived number is not a fact until the worker agrees.** The agent says the formula in words and waits for a yes:

> "5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?"

The `?debug=1` view shows the formula itself: `5-6 mo (6 used) × 4.33 wk × 5 d/wk ≈ 130`.

Since 8 December 2026 that estimate is a fallback only. For a period with no dates the app first asks for the dates ("Kis tareekh se kis tareekh tak?"), then the month(s) and year, or for a period in weeks the days a week. Exact dates or a named month are counted on the calendar (`calendar_utils.py`: 1 July to 31 December 2026, Monday to Friday, is 132 days). Only after two "pata nahi" does the estimate above come back, said out loud ("Main mahine ke 4.33 hafte maan raha hoon…"), and it counts only after a yes. Every derived entry carries `path` (said / dates / month / weeks / assumption) and `assumption_used`.

### The rule

**Never ask for a number Python can compute.** Ask only for the one thing it cannot: a range end, a missing period, trips a day, or whether a loan is an advance. Ask that once.

The LLM tags observations. It never converts units or does arithmetic (`prompts/policy.txt`, OBSERVATIONS and DERIVED NUMBERS). Python also drops any LLM observation whose number the worker never said (`_valid_llm_observations`).

### Fallback assumptions (used only when the worker cannot give dates; said aloud, and a yes is needed)

| Constant | Value | Used for |
|---|---|---|
| `WORK_DAYS_PER_MONTH` | 26 | Fallback: a period in months with no dates and no weekly frequency; a monthly rate ÷ 26 (said aloud) |
| `WEEKS_PER_MONTH` | 4.33 | Fallback: months × weeks × days a week when no dates or months were given |
| `DEFAULT_DAYS_PER_WEEK` | 6 | Fallback: a period in weeks with no frequency; a weekly rate ÷ 6 (said aloud) |

Each of these sets `assumption_used: true` on the derivation, and the read-back says it out loud. Exact dates, a named month (its weekdays from the calendar) and weeks × days a week use no assumption.

For a range like "5-6 mahine", the first proposal uses the upper end, and the confirmation line names the range. If the worker says "nahi, 5 mahine", that corrects it. A bare "nahi" gets one question: "5 ya 6, kaunsa?"

### Where it lives

**There is no `graph.py` in this codebase.** The brief described a `derive` node between `extract` and `validate` in a graph. Here the conversation is one state machine in `conversation.py`, so the node is a function: `derive_turn()`.
- It runs first on every collecting turn, called from `_pre()` before the existing core turn logic (`_step_core` and `_step_policy_core`).
- When derivation has nothing to say (for example plain "6 din" or "700 roz"), it returns `None`, and the core handles the turn exactly as before. That keeps the scripted demo lines byte-identical, so their recorded clips still match.
- `node_path` records `DERIVE` whenever a derived number is proposed.

### Validate: contradictions, rephrasing and acknowledgement (Python)

**Contradiction (17.5).** When a new observation disagrees with a stored one of the same type and is not marked as a correction ("nahi", "arre", "galat"), nothing is overwritten.
- The agent asks: "Aapne pehle 6 din kaha, ab 5 din — kaunsa sahi hai?"
- The worker's answer decides, and both values stay in the turn record.
- "X nahi Y" and "pehle X bola tha, Y sahi hai" are read against the stored numbers, so a correction with no unit still lands on the right slot.

**Rephrase guard (17.6).** In `_post()`, a reply more than 80% similar to the previous agent line is replaced with that question's next rephrasing, in the order `angle`, then `example`, then `simpler`. Similarity is measured with `difflib`. A re-ask of the same question type is replaced the same way.
- `last_question_type` is stored in the session.
- A new derived number ("…52 din" becoming "…26 din") is not treated as a repeat.

**Acknowledgement (17.7).** When the worker's turn holds a `context` observation and the reply has none of the phrases in `ACK_MARKERS`, Python adds one fixed line from `ACKS` in front of the reply. Examples:
- "Dara mat, hum sirf hisaab nikal rahe hain."
- "Main PagarSaathi, aapki pagar ka hisaab karne ke liye."

**Deviation from the brief.** The brief said to reject the reply and re-prompt the LLM once. Python adds a fixed line instead, because a second LLM call adds 2 s or more to the turn and can fail again. A fixed line is always one line and always present.


---

# Visual design spec (merged from DESIGN.md)

The page should feel like part of the Wispr Flow world (warm cream, ink, lavender, a serif voice) while staying usable for a worker who reads little, under stress, on a 390 px phone. Accessibility rules win over looks every time.

This is a palette and type direction inspired by Wispr Flow's public site. It does not use Wispr Flow's logo, name as our brand, or copy any of its pages.

### Tokens

| Token | Value | Use |
|---|---|---|
| `--canvas` | `#ffffeb` | Page background, card fill, glass fallback |
| `--ink` | `#1a1a1a` | All text, 2 px card borders, the ₹ amount |
| `--lavender` | `#f0d7ff` | Primary button fill (black text) |
| `--lavender-hover` | `#e6c4ff` | Primary button hover |
| `--teal` | `#034f46` | "Safe / confirmed": Escalate outline, confirmed ticks, listening ring, "Bheja gaya" |
| `--ember` | `#ffa946` | **Fills and underlines only**: the underline under the amount owed, error marker bar |
| `--ember-ink` | `#8a4b00` | Ember-coloured **text** (error line): `#ffa946` text on cream is 1.88:1 and fails AA |
| `--muted` | `#555555` | Helper text, never lighter |
| `--line` | `#1a1a1a` at 2 px | Card borders |
| `--glass` | `rgba(255,255,235,0.72)` + `backdrop-filter: blur(12px)` | Only the final-card overlay and the turn-log backdrop; solid `--canvas` when `backdrop-filter` is unsupported |

| Type | Font | Weight | Size / tracking / leading |
|---|---|---|---|
| Agent's spoken line (`h1`) | EB Garamond | 400 | 32 px on 390 px, 40 px at ≥768 px; tracking −0.03em; line-height 1.05 for multi-line Hindi (0.9 clips Devanagari matras, see note) |
| Amount owed (₹700) | EB Garamond | 400 | 72 px (floor 64 px); tracking −0.03em; line-height 0.9 |
| UI labels, buttons | Figtree | 600 | 16–18 px |
| Body, turn log, calculation labels | Figtree | 400 | 16 px minimum |
| Helper text | Figtree | 400 | 14 px minimum, `--muted` or darker |
| Case-hash caption | Figtree | 400 | 14 px (the old 12 px exception is removed) |

Note: line-height 0.9 is kept for the number, which is one line of digits. For the agent's line it is raised to 1.05, because Devanagari and wrapped Hinglish at 0.9 overlap between lines.

| Shape | Value |
|---|---|
| Main card | 40 px radius on 390 px, 64 px at ≥768 px |
| Buttons, inputs, pills | 12 px |
| Chips (facts, context notes, language) | full radius (999 px) |
| Touch targets | 48 px minimum; the "Bolo" button 160 px |

### Components

On the main page the "Bolo" button (2) is the microphone: 180 px tall, the full width of a phone, with a red ring while it records (`providers.py`, `POST /voice`). Wispr Flow dictates into a field that is never shown. With `?mode=text` and `?mode=scripted` it is the older 160 px round button that only focuses the answer box; there, "Listening" means text is arriving.

| # | Component | Default | Hover | Active | Disabled | Error |
|---|---|---|---|---|---|---|
| 1 | Agent question block (`h1`) | Garamond line on cream, "PagarSaathi" label above in Figtree 14 px muted | — | Speaking: a small teal "bol raha hai…" tag | — | Replaced by the Hinglish error line, never JSON |
| 2 | Bolo button (160 px) | Lavender circle, ink 2 px border, "Bolo" label + Wispr Flow hint below; soft pulse | Lavender-hover fill | Pressed: scale 0.97 for 120 ms; listening: teal ring + stronger pulse while text arrives; processing: rotating teal ring | Flat, 50% opacity, no pulse | Shakes; "Sun nahi paya, phir se boliye" below in `--ember-ink` with an ember bar |
| 3 | Turn-log bubble | Agent: left, cream with ink border; worker: right, lavender fill; Figtree 16 px | — | Newest bubble fades in | — | A failed turn shows the Hinglish error as an agent bubble |
| 4 | Calculation card (`section` + `dl`) | Cream, 2 px ink border, 40 px radius; four lines (calendar Kaam, wallet Advance, wallet Ab tak mila, check Baaki), each icon + 16 px label + amount; total ₹ in Garamond 72 px with ember underline | — | Springs in once | — | Not shown until Python has calculated |
| 5 | Message preview | Cream, 2 px ink border, 12 px radius, Figtree 16 px, pre-wrapped | — | — | — | — |
| 6 | Send button | Lavender fill, ink text and border, 56 px tall, WhatsApp glyph | Lavender-hover | Scale 0.97 for 120 ms | 50% opacity, `aria-disabled` | Popup blocked: "WhatsApp nahi khula. Neeche message copy karein." + Copy button |
| 7 | Escalate button | Transparent, 2 px teal border, teal text | Teal 8% tint | Scale 0.97 | 50% opacity | Request failed: Hinglish error line under it |
| 8 | Case-hash footer | "Case ID" + 12-char mono hash in ink, 14 px caption in muted; "Bheja gaya: <time>" in teal | — | — | — | Hidden if there is no sealed case |
| 9 | Language toggle | Pill select, top right, 48 px tall, 2 px ink border | Lavender tint | Focus ring 3 px teal | — | — |
| 10 | Keyless banner | Small cream chip, 2 px ink border, full radius, 14 px ink text; sits under the header, never over the Bolo button | — | — | — | — |

### Motion

Motion (motion.dev) from a CDN, vanilla (`Motion.animate`, `Motion.spring`), no React. Every animation goes through one guard: with `prefers-reduced-motion: reduce`, only opacity changes, nothing moves or scales, and numbers appear at their final value.

| Moment | What moves | Duration / easing |
|---|---|---|
| Page load | Main card enters: y 24→0, opacity 0→1 | Spring, stiffness 300, damping 30 |
| Turn advance | Old question opacity 1→0, then new question opacity 0→1 and y 8→0 | 150 ms ease-in, then 200 ms ease-out |
| New turn-log bubble | Opacity 0→1, y 6→0 | 200 ms ease-out |
| Bolo idle | Scale 1→1.03→1, every 3 s | 1.2 s ease-in-out, repeats |
| Bolo listening (text arriving) | Scale 1→1.08→1 + teal ring opacity in | 0.8 s ease-in-out, repeats while typing, stops 1 s after the last keystroke |
| Bolo processing (request in flight) | Teal ring rotates | 1.6 s linear, until the reply arrives |
| Calculation card (state reaches READ_RESULT / ASK_SEND / SHOW_PREVIEW, once) | y 24→0, scale 0.96→1, opacity 0→1 | Spring, stiffness 300, damping 30 (about 400 ms) |
| Amount count-up | ₹0 → ₹700, plays once per case | 600 ms ease-out |
| Send tap | Button scale 1→0.97→1, then preview opacity 1→0.6 | 120 ms, then 200 ms |
| Error | Bolo x 0, −6, 6, −3, 0; error line fades in | 300 ms; 200 ms |

### Accessibility checklist (each item is tested in Phase 5)

- [ ] A1 The amount owed is EB Garamond, ink, at least 64 px, with an ember underline.
- [ ] A2 Every calculation line has an icon and a 16 px text label; no line is icon-only.
- [ ] A3 No body text under 16 px; no helper text under 14 px or lighter than `#555`.
- [ ] A4 Every interactive element is at least 48 × 48 px; the Bolo button is 160 px.
- [ ] A5 Every text/background pair passes WCAG AA (4.5:1 normal text, 3:1 for text 24 px+ or 18.66 px bold).
- [ ] A6 On a 390 × 844 viewport the agent's current question is visible without scrolling, in every state.
- [ ] A7 `prefers-reduced-motion: reduce` leaves only opacity changes.
- [ ] A8 No horizontal scroll at 390 px.
- [ ] A9 Glass is used only on the final-card overlay and the turn-log backdrop, with a solid cream fallback.
- [ ] A10 The turn log is an `ol` with `aria-live="polite"`; the question is the page's `h1`.

Contrast of the token pairs (computed with the WCAG formula):

| Text | Background | Ratio | AA |
|---|---|---|---|
| ink `#1a1a1a` | canvas `#ffffeb` | 17.2 | Pass |
| ink | lavender `#f0d7ff` | 13.15 | Pass |
| ink | lavender-hover `#e6c4ff` | 11.36 | Pass |
| teal `#034f46` | canvas | 9.39 | Pass |
| canvas | teal | 9.39 | Pass |
| muted `#555555` | canvas | 7.37 | Pass |
| ember-ink `#8a4b00` | canvas | 6.72 | Pass |
| ink | ember `#ffa946` | 9.13 | Pass |
| ember `#ffa946` | canvas | 1.88 | **Fail**, so ember is never used for text |

### Constraints carried over from the product

- No typing on the main page: the text box is only at `?mode=text`.
- Every number on the card comes from the server (`wage_math.py`); the count-up only animates the server's final value.
- Backend routes, state names and `conversation.py` / `wage_math.py` / `app.py` logic do not change in the redesign. (The brief mentions a LangGraph graph; this app has none, so there is nothing to keep there.)
- Fonts and Motion come from CDNs (Google Fonts, jsDelivr). If they fail to load, the page falls back to system serif/sans fonts and no animation; it still works.
