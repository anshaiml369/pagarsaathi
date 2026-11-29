# Demo script (90 seconds)

**Bold** = the worker speaks it with Wispr Flow. *Italic* = what to do on screen. With keys set, the LLM writes the acknowledgement live, so its exact words vary between takes. The derived days, the read-back and the ₹700 come from Python and never vary.

## Before you record

- [ ] Wispr Flow installed and signed in, languages Hindi + English. On a Mac, double-tap Fn tested. On an iPhone, the Wispr Flow keyboard is selected. **The Wispr Flow pill or keyboard must be visible in the recording.**
- [ ] `curl -s https://pagarsaathi.up.railway.app/health` shows `"llm": true, "voice": true`.
- [ ] The app is open at **https://pagarsaathi.up.railway.app** in a fresh private window, so there's no saved case and no follow-up question.
- [ ] WhatsApp Web is signed in, so Send opens a real chat.
- [ ] A backup tab is open at **https://pagarsaathi.up.railway.app/?mode=scripted**.
- [ ] Mac volume is up, and the screen recording includes sound.

## Script

| Time | Who | What |
|---|---|---|
| 0–5s | Screen | *The Wispr Flow pill (Mac) or the Wispr Flow keyboard (iPhone) is visible. Tap **Bolo**.* The agent says: "Namaste, main PagarSaathi hoon. Bataiye, paise ko lekar kya pareshani hai?" |
| 5–22s | Worker | *Double-tap Fn (or tap the Wispr mic) and speak:* **"Thekedar bhaag gaya, 5-6 mahine hafte mein 5 din kaam kiya, roz 700, advance nahi, 90,300 mila."** *The words appear in the box. Tap Continue. "soch raha hoon…" shows under the last bubble.* |
| 22–35s | Agent | It acknowledges first, then shows the maths, e.g. "…5-6 mahine, hafte mein 5 din — matlab kareeb 130 din. Sahi hai?" *Point at the line: the worker never said 130; Python worked it out and is asking.* |
| 35–38s | Worker | **"Haan."** Continue. |
| 38–50s | Agent | "Theek hai, 130 din. Roz 700. Advance 0. Mile 90300. Confirm karta hoon: ek sau tees din, saat sau roz, koi advance nahi, nabbe hazaar teen sau paid. Sahi hai?" *The four fact chips are filled.* |
| 50–53s | Worker | **"Haan."** Continue. |
| 53–68s | Agent + screen | The card shows **Baaki ₹700** and the Case ID. The agent says: "…Baaki saat sau rupaye. Ab kya karun: message bhejun, escalate karun, ya sirf case save karun?" |
| 68–72s | Worker | **"Message bhej do."** Continue. |
| 72–80s | Worker | *Tap **WhatsApp par bhejein** (full width).* WhatsApp opens with the message filled in. *Switch back:* the card says **"Bheja gaya: <time>"**. |
| 80–86s | Screen | *Point at **India Labourline 1800 1800 999** on the card. Tapping it opens the phone's dialer (`tel:18001800999`).* Point at the footer: "Yeh app paise nahi bhejti. Sirf hisaab aur message banati hai." |
| 86–90s | Close | "PagarSaathi. Bolo, hisaab pao. Built with Wispr Flow and Claude Code." End card: **pagarsaathi.up.railway.app** |

**About the "1916" link from the brief.** The brief asked for a "1916" tap-to-call link. The repo's own check (README, "Not used: 1916") found no national 1916 labour line; listings tie that number to local services. The card links India Labourline instead, which is sourced in the README.

## If the live demo stutters

- **A reply takes more than about 8 seconds, the agent asks the same thing twice, or there's a server error:** switch to the backup tab at **https://pagarsaathi.up.railway.app/?mode=scripted** and record that take. It types each line as Wispr Flow would and presses Continue by itself. It runs on the built-in rules and recorded voice, with no LLM or voice calls, and ends at ₹700. Note: the scripted arc is the earlier one (an illness, then "chhe din, saat sau roz, paanch sau advance", then "teen hazaar mile"), not the 5-6-month line above.
- **Wispr Flow text lands somewhere else:** tap the answer box first, then dictate.
- **Wrong number at the read-back:** say **"Nahi, roz 800 tha"**. The agent reads everything back again.
- **"Aapne pehle … kaha, ab … — kaunsa sahi hai?":** a number changed. Say which one is right.
- **A follow-up question instead of the greeting:** the browser kept an earlier case. Use a private window.
