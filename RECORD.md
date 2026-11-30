# RECORD.md: one take, read from a second screen

**Open:** https://pagarsaathi.up.railway.app
**Backup:** http://localhost:5050/?mode=scripted (start it first: `docker compose up`, or `python3 app.py` in WISPR_HACK)
The backup runs the built-in Hindi demo by itself and ends at ₹700 (the A1 regression case), not ₹5,498.

## The flow (compound case, English). Type each line with Wispr Flow (Mac: double-tap Fn), then press Continue.
1. Open the live URL. **Screen:** only the language chooser (हिन्दी · English · मराठी · ગુજરાતી), no speech yet.
2. Click **English**. **Screen:** "Hello, I am PagarSaathi. Tell me, what is the problem with your pay?" (spoken).
3. Say: **"This week I worked 6 days."** **Screen:** "You worked 6 days. What is your pay for one day of work?"
4. Say: **"They pay me ₹5,000 a week."** **Screen:** an English question; nothing in Hindi.
5. Say: **"I also did 7 hours of overtime at ₹500 per hour."**
6. Say: **"I took ₹3,000 advance. I got nothing else."**
   If the agent asks anything else before the read-back, answer only: **"No, nothing else."**
7. **Screen:** the read-back (live run PS-2026-0005): "₹5000 a week over 6 working days: ₹833 a day. … 6 days, 833 rupees a day,
   3000 rupees advance, nothing received so far, 7 hours overtime at 500 rupees an hour. Is that correct?"
   Say: **"Yes."** (If it says "a separate ₹3000 paid", do not say yes: stop and use the backup URL.)
8. **Screen:** the result card, **Owed ₹5,498** (earned ₹8,498, received ₹3,000) and three checkboxes.
9. Say: **"Do three of them."** **Screen:** "Ticked: message, complaint, save. Press Do it." and all three boxes
   ticked. No "which ones?" question. (If a box is not ticked, tick it by hand; do not say it again.)
10. Click **Do it**. **Screen:** a toast "Message copied — you can paste it in WhatsApp if needed.", and WhatsApp
    opens in a new tab with the message (ends "Case ID (sha256): …"). Pick a chat and send it there.
    WhatsApp then goes back to its chat list, not the chat: that is WhatsApp's behaviour. Switch back to PagarSaathi.
11. **Screen:** the bar "Did you send the message on WhatsApp?" with **Yes, sent** / **No, copy it again**.
    Tap **Yes, sent**. **Screen:** "Marked as sent at [time]. Case ID: PS-2026-…".
    Status lines: "Case saved: PS-2026-…", "WhatsApp opened", "Complaint draft ready — … India Labourline 1800 1800 999",
    "Thank you. All three actions are done."
12. Click **See my cases** → /cases lists the PS- reference. Click it → /case/PS-2026-…: numbers, transcript,
    the complaint draft; its "Case hash" equals the hash in the WhatsApp message.
13. Say the closing line (below). Stop recording.

If any screen does not show what the step says: stop and switch to the backup URL.

## If it stutters
Switch to the backup tab (http://localhost:5050/?mode=scripted), click **हिन्दी**, and let it play to ₹700.
Do not restart the live take. Say: "This is the same app on the built-in rules, no LLM."

## Five answers if a judge asks
1. **Languages:** Hindi, Marathi, Gujarati and English are offered and verified end to end. Bengali, Kannada, Punjabi,
   Tamil and Telugu have a verified voice but are not offered (the fixed lines are not translated).
   Malayalam and Odia have no voice on the TTS model (Sarvam Bulbul v4-flash). The chosen language is held all session.
2. **The number:** the LLM only tags what the worker said (with the quote). Python does every sum (wage_math.py).
   Without the LLM, the built-in rules path still reaches the answer: that is the guarantee.
3. **Helpline:** India Labourline 1800 1800 999 (tap to call). Nineteen-sixteen is a police line, not a labour line.
4. **Persistence:** saved cases live in SQLite on a Railway volume at /data; they survived a redeploy.
5. **What changed in v2.1:** the message is copied before WhatsApp opens, and a one-tap "did you send it?" bar
   on return records the send (WhatsApp itself goes back to its chat list). Numbers are spoken in the session
   language by that language's voice. "Do three of them" ticks the boxes; there is no menu question.

## Closing line (on camera)
"The LLM tags what the worker said. Python does the arithmetic. The rules path is the guarantee."

## Regression note
A1 (5-6 months, 5 days a week, ₹700 a day, no advance, ₹90,300 received) must still end at ₹700.
It is the backup demo and tests/test_a1_regression.py, not the on-camera case.
