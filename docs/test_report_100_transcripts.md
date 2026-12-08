# Test report: transcripts (100 conversations)

Every turn of every case, as recorded by `test_runner_100.py`. Analysis: [TEST_REPORT_100.md](TEST_REPORT_100.md).

## rules path (100 cases)

### A1 · A canonical single-answer · PASS
Expected owed: 2100 · got: 2100 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** meri pagar poori nahi mili
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** kuch 5-6 mahine, hafte mein 5 din
  - **Agent [rules]:** किस तारीख़ से किस तारीख़ तक काम किया? जैसे 1 जुलाई से 14 जुलाई।
- **Worker:** 1 July 2026 se 31 December 2026
  - **Agent [rules]:** 1 जुलाई 2026 से 31 दिसंबर 2026 तक, 184 दिन, सोमवार से शुक्रवार — मतलब 132 काम के दिन। सही है?
- **Worker:** haan
  - **Agent [rules]:** ठीक है, 132 दिन। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi mila
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 90300 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 132 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, 90300 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** haan
  - **Agent [rules]:** कुल कमाई 92400 रुपये। एडवांस 0 रुपये, अब तक मिला 90300 रुपये, कुल मिला 90300 रुपये। बाकी 2100 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### A2 · A canonical single-answer · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### A3 · A canonical single-answer · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 10 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** 600 roz
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** 1000 advance liya
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 2000 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 600 रुपये रोज़, 1000 रुपये एडवांस, 2000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 6000 रुपये। एडवांस 1000 रुपये, अब तक मिला 2000 रुपये, कुल मिला 3000 रुपये। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### A4 · A canonical single-answer · PASS
Expected owed: 1500 · got: 1500 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 4 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 500
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 500 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 4 दिन, 500 रुपये रोज़, कोई एडवांस नहीं, 500 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 2000 रुपये। एडवांस 0 रुपये, अब तक मिला 500 रुपये, कुल मिला 500 रुपये। बाकी 1500 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### A5 · A canonical single-answer · PASS
Expected owed: 5000 · got: 5000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 15 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 800
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** 2000 advance
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 5000 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 15 दिन, 800 रुपये रोज़, 2000 रुपये एडवांस, 5000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 12000 रुपये। एडवांस 2000 रुपये, अब तक मिला 5000 रुपये, कुल मिला 7000 रुपये। बाकी 5000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### A6 · A canonical single-answer · PASS
Expected owed: 5200 · got: 5200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 8 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** 650 roz
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 650 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5200 रुपये। अभी तक कुछ नहीं मिला। बाकी 5200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### A7 · A canonical single-answer · PASS
Expected owed: 1800 · got: 1800 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 3 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 900
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 900 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 3 दिन, 900 रुपये रोज़, कोई एडवांस नहीं, 900 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 2700 रुपये। एडवांस 0 रुपये, अब तक मिला 900 रुपये, कुल मिला 900 रुपये। बाकी 1800 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### B1 · B bundled single message · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila
  - **Agent [rules]:** ठीक है, 6 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### B2 · B bundled single message · PASS
Expected owed: 700 · got: 700 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** kuch 5-6 mahine, har hafte paanch din, roz 700, advance nahi, 90,300 mila
  - **Agent [rules]:** किस तारीख़ से किस तारीख़ तक काम किया? जैसे 1 जुलाई से 14 जुलाई।
- **Worker:** pata nahi
  - **Agent [rules]:** किस महीने से किस महीने तक? जैसे जुलाई 2026 से दिसंबर 2026।
- **Worker:** pata nahi
  - **Agent [rules]:** आपने कहा 5-6 महीने, हफ़्ते में 5 दिन, पर सही तारीख़ नहीं बताई। मैं महीने के 4.33 हफ़्ते मान रहा हूँ — मतलब क़रीब 130 दिन। सही है, या आप ठीक-ठीक बता सकते हैं?
- **Worker (auto):** haan
  - **Agent [rules]:** ठीक है, 130 दिन। 700 रुपये रोज़। 0 रुपये एडवांस। 90300 रुपये मिले। कन्फ़र्म करता हूँ: 130 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, 90300 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 91000 रुपये। एडवांस 0 रुपये, अब तक मिला 90300 रुपये, कुल मिला 90300 रुपये। बाकी 700 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### B3 · B bundled single message · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 10 days at 600 per day, took 1000 advance and got 2000
  - **Agent [rules]:** Let me confirm: 10 days, 600 rupees a day, 1000 rupees advance, 2000 rupees received. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 6000 rupees. Advance 1000 rupees, received so far 2000 rupees, total received 3000 rupees. Outstanding 3000 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### B4 · B bundled single message · PASS
Expected owed: 2500 · got: 2500 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 12 din, 500 roz, 1500 advance, 2000 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 12 दिन, 500 रुपये रोज़, 1500 रुपये एडवांस, 2000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 6000 रुपये। एडवांस 1500 रुपये, अब तक मिला 2000 रुपये, कुल मिला 3500 रुपये। बाकी 2500 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### B5 · B bundled single message · PASS
Expected owed: 4000 · got: 4000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 20 din kaam kiya 400 roz ke hisaab se, advance 1000 liya, 3000 mil gaye
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 20 दिन, 400 रुपये रोज़, 1000 रुपये एडवांस, 3000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 8000 रुपये। एडवांस 1000 रुपये, अब तक मिला 3000 रुपये, कुल मिला 4000 रुपये। बाकी 4000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### B6 · B bundled single message · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** This week I worked 6 days, ₹700 a day, no advance, nothing received
  - **Agent [rules]:** All right, 6 days. All right, 700 a day. All right, Advance 0. All right, 0 received. Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### B7 · B bundled single message · PASS
Expected owed: 2700 · got: 2700 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 7 din, roz 600, advance 500, mile 1000
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 7 दिन, 600 रुपये रोज़, 500 रुपये एडवांस, 1000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। एडवांस 500 रुपये, अब तक मिला 1000 रुपये, कुल मिला 1500 रुपये। बाकी 2700 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C1 · C bundled + context · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** teen saal se is thekedar ke paas hoon, is hafte 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila
  - **Agent [rules]:** इतने साल से साथ हैं, समझ सकता हूँ। जिस समय का पैसा बाकी है, वही गिनेंगे। ठीक है, 6 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C2 · C bundled + context · PASS
Expected owed: 2400 · got: 2400 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** pichhle hafte hospital tha, 4 din kaam kiya, roz 600, advance nahi, kuch nahi mila
  - **Agent [rules]:** हॉस्पिटल में थे, समझ सकता हूँ। ठीक है, 4 दिन। ठीक है, 600 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 4 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 2400 रुपये। अभी तक कुछ नहीं मिला। बाकी 2400 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C3 · C bundled + context · PASS
Expected owed: 3000 · got: 3000 · tags: did not acknowledge the context

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** bhai se 2000 udhaar liya woh alag hai, 5 din kaam kiya roz 800, advance nahi, 1000 mile
  - **Agent [rules]:** वह अलग उधार है, उसे मज़दूरी में नहीं गिनेंगे। ठीक है, 5 दिन। ठीक है, 800 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 1000 रुपये मिले। कन्फ़र्म करता हूँ: 5 दिन, 800 रुपये रोज़, कोई एडवांस नहीं, 1000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। एडवांस 0 रुपये, अब तक मिला 1000 रुपये, कुल मिला 1000 रुपये। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C4 · C bundled + context · PASS
Expected owed: 4000 · got: 4000 · tags: did not acknowledge the context

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** thekedar bhaag gaya, 10 din kaam kiya, roz 500, advance 1000, kuch nahi mila
  - **Agent [rules]:** ठेकेदार ग़ायब हो तो भी पक्का हिसाब और शिकायत का ड्राफ़्ट काम आएगा। कन्फ़र्म करता हूँ: 10 दिन, 500 रुपये रोज़, 1000 रुपये एडवांस, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5000 रुपये। एडवांस 1000 रुपये, अब तक मिला 0 रुपये, कुल मिला 1000 रुपये। बाकी 4000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C5 · C bundled + context · PASS
Expected owed: 3600 · got: 3600 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** do saal se yahin kaam karta hoon. is mahine 8 din kaam kiya, roz 700, advance nahi, 2000 mile
  - **Agent [rules]:** इतने साल से साथ हैं, समझ सकता हूँ। जिस समय का पैसा बाकी है, वही गिनेंगे। ठीक है, 8 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 2000 रुपये मिले। कन्फ़र्म करता हूँ: 8 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, 2000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5600 रुपये। एडवांस 0 रुपये, अब तक मिला 2000 रुपये, कुल मिला 2000 रुपये। बाकी 3600 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C6 · C bundled + context · PASS
Expected owed: 5400 · got: 5400 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** meri maa bimar thi isliye 3 din chhutti li, 9 din kaam kiya, roz 600, advance nahi, kuch nahi mila
  - **Agent [rules]:** यह सुनकर दुख हुआ, समझ सकता हूँ। ठीक है, 9 दिन। ठीक है, 600 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 9 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5400 रुपये। अभी तक कुछ नहीं मिला। बाकी 5400 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### C7 · C bundled + context · PASS
Expected owed: 3500 · got: 3500 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** kal se bukhar hai, phir bhi bata deta hoon: 5 din, roz 700, advance nahi, kuch nahi mila
  - **Agent [rules]:** यह सुनकर दुख हुआ, समझ सकता हूँ। ठीक है, 5 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 5 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3500 रुपये। अभी तक कुछ नहीं मिला। बाकी 3500 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D1 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** What is 2+2?
  - **Agent [rules]:** 2+2 = 4. रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D2 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** Who built you?
  - **Agent [rules]:** मैं पगार साथी हूँ, स्केलर × Wispr Flow हैकाथॉन के लिए छात्रों का बनाया प्रोजेक्ट। मैं सरकारी ऐप नहीं हूँ। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D3 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** Kya aap sarkari ho?
  - **Agent [rules]:** मैं पगार साथी हूँ, स्केलर × Wispr Flow हैकाथॉन के लिए छात्रों का बनाया प्रोजेक्ट। मैं सरकारी ऐप नहीं हूँ। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D4 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** Mera beta bimar hai
  - **Agent [rules]:** सुनकर दुख हुआ। उनका ध्यान रखिए। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D5 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** Are you a government app?
  - **Agent [rules]:** I am PagarSaathi, a student project built for the Scaler × Wispr Flow hackathon. I am not a government app. What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### D6 · D off-topic mid-conversation · PASS
Expected owed: 6000 · got: 6000 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 10 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** 2+2 kitna hota hai?
  - **Agent [rules]:** 2+2 = 4. रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 6000 रुपये। अभी तक कुछ नहीं मिला। बाकी 6000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D7 · D off-topic mid-conversation · PASS
Expected owed: 4000 · got: 4000 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 8 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** Tumhe kisne banaya?
  - **Agent [rules]:** मैं पगार साथी हूँ, स्केलर × Wispr Flow हैकाथॉन के लिए छात्रों का बनाया प्रोजेक्ट। मैं सरकारी ऐप नहीं हूँ। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 500
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 500 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। अभी तक कुछ नहीं मिला। बाकी 4000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### E1 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** What is the minimum wage in Maharashtra?
  - **Agent [rules]:** No employer may pay less than the minimum wage the government has notified for that work. The rate is fixed by each state and depends on the kind of work; India Labourline 1800-833-9020 (toll-free) can tell you yours. (Code on Wages 2019, Section 5) This is not about your wage case. Shall we talk about the money?
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### E2 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: refused

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Tell me a joke
  - **Agent [rules]:** इस सवाल का जवाब मैं नहीं दे सकता। मैं सिर्फ़ मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। पैसों की बात करें?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### E3 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** Who is the labour commissioner?
  - **Agent [rules]:** I help with wages, advances and labour rights. For other questions about your job, India Labourline 1800-833-9020 (toll-free) can advise you. If you like, tell me what you were owed or what you need, and I will work out the sum or draft a message to your manager.
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### E4 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** Can my employer cut my pay for coming late?
  - **Agent [rules]:** Under Section 18 of the Code on Wages 2019, an employer may cut wages only for reasons the law allows, such as an advance you already took, and the cuts may not be more than half the wages of one pay period. For any other cut, India Labourline 1800-833-9020 (toll-free) can help you. If you like, tell me what you were owed or what you need, and I will work out the sum or draft a message to your manager.
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### E5 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Kya overtime ka double milta hai?
  - **Agent [rules]:** मज़दूरी संहिता 2019, धारा 14 के तहत, ओवरटाइम आम तौर पर सामान्य रेट का कम से कम दुगना मिलता है। इंडिया लेबरलाइन 1800-833-9020 (टोल-फ़्री) आपके काम के लिए बता सकती है। चाहें तो बताइए कितना मिलना था या क्या चाहिए, मैं हिसाब या मालिक को मैसेज बना दूँगा।
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### E6 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: refused

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Aaj mausam kaisa hai?
  - **Agent [rules]:** इस सवाल का जवाब मैं नहीं दे सकता। मैं सिर्फ़ मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। पैसों की बात करें?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### E7 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** Where can I complain about unpaid wages?
  - **Agent [rules]:** Under Section 45 of the Code on Wages 2019, you can file a claim for unpaid wages within three years. You can complain at your district labour office or call India Labourline 1800-833-9020 (toll-free). I can also prepare a complaint draft for you. If you like, tell me what you were owed or what you need, and I will work out the sum or draft a message to your manager.
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### F1 · F vague twice then real · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** pata nahi
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** yaad nahi
  - **Agent [rules]:** पक्का याद न हो तो ऐसे बोलिए: कितने हफ़्ते या महीने काम किया, और हफ़्ते में कितने दिन?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### F2 · F vague twice then real · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** kuch din
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** thoda
  - **Agent [rules]:** पक्का याद न हो तो ऐसे बोलिए: कितने हफ़्ते या महीने काम किया, और हफ़्ते में कितने दिन?
- **Worker:** 5 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3000 रुपये। अभी तक कुछ नहीं मिला। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### F3 · F vague twice then real · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** bahut din
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** kaafi
  - **Agent [rules]:** पक्का याद न हो तो ऐसे बोलिए: कितने हफ़्ते या महीने काम किया, और हफ़्ते में कितने दिन?
- **Worker:** 8 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 500
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 1000 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 500 रुपये रोज़, कोई एडवांस नहीं, 1000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। एडवांस 0 रुपये, अब तक मिला 1000 रुपये, कुल मिला 1000 रुपये। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### F4 · F vague twice then real · PASS
Expected owed: 4900 · got: 4900 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I don't remember
  - **Agent [rules]:** How many days did you work?
- **Worker:** not sure
  - **Agent [rules]:** How many days did you work? Just say the number, like six days.
- **Worker:** 7 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 7 days, 700 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4900 rupees. Nothing received so far. Outstanding 4900 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### F5 · F vague twice then real · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** pata nahi kitna
  - **Agent [rules]:** रोज़, हफ़्ते या महीने का, जैसे भी पैसा तय हुआ था, वैसे ही बोलिए। हिसाब मैं कर लूँगा।
- **Worker:** yaad nahi
  - **Agent [rules]:** ठेकेदार ने एक दिन का कितना बोला था? सिर्फ़ रुपये बोलिए।
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### F6 · F vague twice then real · PASS
Expected owed: 6000 · got: 6000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 10 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** pata nahi
  - **Agent [rules]:** ठेकेदार से कभी बीच में पैसे उठाए थे? हाँ तो कितने, नहीं तो बोलिए नहीं।
- **Worker:** shayad
  - **Agent [rules]:** कोई बात नहीं, अभी के लिए ज़ीरो मान लेते हैं। कन्फ़र्म करते वक़्त बदल सकते हैं। अब तक कितने पैसे मिले?
- **Worker:** advance nahi
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 6000 रुपये। अभी तक कुछ नहीं मिला। बाकी 6000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### F7 · F vague twice then real · PASS
Expected owed: 3200 · got: 3200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** hmm
  - **Agent [rules]:** कुछ सुनाई नहीं दिया। एक बार फिर बोलिए। आपने कितने दिन काम किया?
- **Worker:** kya bolun
  - **Agent [rules]:** इस सवाल का जवाब मैं नहीं दे सकता। मैं सिर्फ़ मज़दूरी, एडवांस और मज़दूर के हक़ में मदद करता हूँ। पैसों की बात करें?
- **Worker:** 4 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 800
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 4 दिन, 800 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3200 रुपये। अभी तक कुछ नहीं मिला। बाकी 3200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### G1 · G refusal · PASS
Expected owed: None · got: None · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** nahi bataunga
  - **Agent [rules]:** आपने कितने दिन काम किया?

### G2 · G refusal · PASS
Expected owed: None · got: None · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz nahi bataunga
  - **Agent [rules]:** रोज़, हफ़्ते या महीने का, जैसे भी पैसा तय हुआ था, वैसे ही बोलिए। हिसाब मैं कर लूँगा।

### G3 · G refusal · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** main kuch nahi bataunga
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** theek hai 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### G4 · G refusal · PASS
Expected owed: None · got: None · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I won't tell you
  - **Agent [rules]:** How many days did you work?

### G5 · G refusal · PASS
Expected owed: None · got: None · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** advance ke baare mein nahi bataunga
  - **Agent [rules]:** आपने कितने दिन काम किया?

### G6 · G refusal · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi bataunga
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** theek hai, advance nahi
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### H1 · H contradiction and correction · PASS
Expected owed: 3500 · got: 3500 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** nahi 5 din
  - **Agent [rules]:** ठीक है, 5 दिन कर दिया। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3500 रुपये। अभी तक कुछ नहीं मिला। बाकी 3500 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### H2 · H contradiction and correction · PASS
Expected owed: 3600 · got: 3600 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** sorry, roz 600 tha
  - **Agent [rules]:** ठीक है, 600 रुपये रोज़ कर दिया। कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3600 रुपये। अभी तक कुछ नहीं मिला। बाकी 3600 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### H3 · H contradiction and correction · PASS
Expected owed: 3500 · got: 3500 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 8 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 500
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance 1000
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** nahi advance 500 tha
  - **Agent [rules]:** ठीक है, 500 रुपये एडवांस कर दिया। अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 500 रुपये रोज़, 500 रुपये एडवांस, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। एडवांस 500 रुपये, अब तक मिला 0 रुपये, कुल मिला 500 रुपये। बाकी 3500 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### H4 · H contradiction and correction · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** no, 7 days
  - **Agent [rules]:** All right, 7 days. What was the agreed pay per day?
- **Worker:** 600 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 7 days, 600 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### H5 · H contradiction and correction · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 10 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 400
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 2000 mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 400 रुपये रोज़, कोई एडवांस नहीं, 2000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** nahi 1000 mile the
  - **Agent [rules]:** ठीक है, 1000 रुपये मिले कर दिया। कन्फ़र्म करता हूँ: 10 दिन, 400 रुपये रोज़, कोई एडवांस नहीं, 1000 रुपये मिले। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। एडवांस 0 रुपये, अब तक मिला 1000 रुपये, कुल मिला 1000 रुपये। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### H6 · H contradiction and correction · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 5 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** nahi, 6 din the
  - **Agent [rules]:** ठीक है, 6 दिन कर दिया। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### H7 · H contradiction and correction · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 7 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance 500
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** nahi, advance nahi tha
  - **Agent [rules]:** ठीक है, 0 रुपये एडवांस। अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 7 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### I1 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 8000 · got: 8000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** mahine ke 10000
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** poora mahina kaam kiya
  - **Agent [rules]:** ठेकेदार से कभी बीच में पैसे उठाए थे? हाँ तो कितने, नहीं तो बोलिए नहीं।
- **Worker:** advance 2000
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** आपकी महीने की मज़दूरी ₹10,000 थी। ₹2,000 एडवांस मिला। बाकी ₹8,000। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 10000 रुपये। एडवांस 2000 रुपये, अब तक मिला 0 रुपये, कुल मिला 2000 रुपये। बाकी 8000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### I2 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 11538 · got: 11538 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** mahine ke 15000
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** 20 din kaam kiya
  - **Agent [rules]:** काम शुरू होने से पहले या बीच में, मज़दूरी में से कटने वाले कितने पैसे लिए थे?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** महीने की मज़दूरी ₹15,000, 26 काम के दिन तय; आपने 20 दिन काम किया: ₹15,000 ÷ 26 × 20 = ₹11,538। (26 दिन का महीना माना; अलग तय था तो बताइए।) एडवांस नहीं मिला। बाकी ₹11,538। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 11538 रुपये। अभी तक कुछ नहीं मिला। बाकी 11538 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### I3 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 5000 · got: 5000 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** weekly wage ₹5,000 this week, no advance, nothing received
  - **Agent [rules]:** Your weekly wage was ₹5,000. No advance. Outstanding ₹5,000. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 5000 rupees. Nothing received so far. Outstanding 5000 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### I4 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 3332 · got: 3332 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 4 days this week, ₹5,000 a week
  - **Agent [rules]:** 5000 a week — that is about 833 rupees a day (a 6-day week). Is that correct?
- **Worker:** no advance
  - **Agent [rules]:** All right, 833 rupees a day. Advance 0. 4 days. How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 4 days, 833 rupees a day, no advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 3332 rupees. Nothing received so far. Outstanding 3332 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### I5 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 7000 · got: 7000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 2 hafte kaam kiya, hafte ke 3500
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** आपकी हफ़्ते की मज़दूरी ₹3,500 थी, 2 हफ़्तों के ₹7,000। एडवांस नहीं मिला। बाकी ₹7,000। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 7000 रुपये। अभी तक कुछ नहीं मिला। बाकी 7000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### I6 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 6000 · got: 6000 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** My monthly wage is ₹12,000, a 30-day month
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** I worked 15 days
  - **Agent [rules]:** Before or during the work, how much money did you take that comes out of your wages?
- **Worker:** no advance
  - **Agent [rules]:** How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Your monthly wage was ₹12,000 for 30 working days; you worked 15 days: ₹12,000 ÷ 30 × 15 = ₹6,000. No advance. Outstanding ₹6,000. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 6000 rupees. Nothing received so far. Outstanding 6000 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### I7 · I monthly/weekly/daily period + partial month · PASS
Expected owed: 3600 · got: 3600 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** ek hafta kaam kiya, roz 600, hafte mein 6 din
  - **Agent [rules]:** ठीक है, 6 दिन। ठीक है, 600 रुपये रोज़। कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3600 रुपये। अभी तक कुछ नहीं मिला। बाकी 3600 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### J1 · J overtime frequency and total · PASS
Expected owed: 5200 · got: 5200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** haan, aur overtime bhi kiya
  - **Agent [rules]:** ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?
- **Worker:** 10 ghante overtime, 100 rupaye ghanta
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला, 10 घंटे ओवरटाइम 100 रुपये घंटा। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5200 रुपये। अभी तक कुछ नहीं मिला। बाकी 5200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### J2 · J overtime frequency and total · PASS
Expected owed: 5498 · got: 5498 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** This week I worked 6 days.
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** They pay me ₹5,000 a week.
  - **Agent [rules]:** 5000 a week — that is about 833 rupees a day (a 6-day week). Is that correct?
- **Worker:** I also did 7 hours of overtime at ₹500 per hour.
  - **Agent [rules]:** How many rupees for one day? Like seven hundred rupees.
- **Worker:** I took ₹3,000 advance. I got nothing else.
  - **Agent [rules]:** All right, 833 rupees a day. Advance 3000. 0 received. Let me confirm: 6 days, 833 rupees a day, 3000 rupees advance, nothing received so far, 7 hours overtime at 500 rupees an hour. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 8498 rupees. Advance 3000 rupees, received so far 0 rupees, total received 3000 rupees. Outstanding 5498 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### J3 · J overtime frequency and total · PASS
Expected owed: 9200 · got: 9200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** My problem is about my monthly income.
  - **Agent [rules]:** How many days did you work?
- **Worker:** I worked 5 days every week this month.
  - **Agent [rules]:** From which date to which date did you work? For example, 1 July to 14 July.
- **Worker:** February.
  - **Agent [rules]:** February 2026 has 20 working days (Monday to Friday). Is that correct?
- **Worker:** ₹10,000 monthly.
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** ₹2,000 advance, nothing else.
  - **Agent [rules]:** All right, Advance 2000. 0 received. 5 days a week, February has 4 weeks: about 20 days. Your monthly wage was ₹10,000. ₹2,000 received as advance. Outstanding ₹8,000. Is that correct?
- **Worker:** Yes, and I also did overtime.
  - **Agent [rules]:** All right. How many hours of overtime, how much per hour, and how much was deducted?
- **Worker:** 3 hours overtime every week, ₹100 per hour.
  - **Agent [rules]:** 3 hours of overtime a week × 4 weeks = about 12 hours. 5 days a week, February has 4 weeks: about 20 days. Your monthly wage was ₹10,000. Overtime 12 hours at ₹100 an hour. ₹2,000 received as advance. Outstanding ₹9,200. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 11200 rupees. Advance 2000 rupees, received so far 0 rupees, total received 2000 rupees. Outstanding 9200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### J4 · J overtime frequency and total · PASS
Expected owed: 3600 · got: 3600 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 5 din, roz 600, advance nahi, kuch nahi mila
  - **Agent [rules]:** ठीक है, 5 दिन। ठीक है, 600 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 5 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker:** haan, overtime bhi tha
  - **Agent [rules]:** ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?
- **Worker:** har hafte 3 ghante overtime, 200 rupaye ghanta
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला, 3 घंटे ओवरटाइम 200 रुपये घंटा। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3600 रुपये। अभी तक कुछ नहीं मिला। बाकी 3600 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### J5 · J overtime frequency and total · PASS
Expected owed: 11350 · got: 11350 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** mahine ke 10000
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** poora mahina kaam kiya
  - **Agent [rules]:** ठेकेदार से कभी बीच में पैसे उठाए थे? हाँ तो कितने, नहीं तो बोलिए नहीं।
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** आपकी महीने की मज़दूरी ₹10,000 थी। एडवांस नहीं मिला। बाकी ₹10,000। सही है?
- **Worker:** haan, aur overtime bhi tha
  - **Agent [rules]:** ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?
- **Worker:** har hafte 2 ghante overtime, 150 rupaye ghanta
  - **Agent [rules]:** हफ़्ते में 2 घंटे ओवरटाइम × 4.3 हफ़्ते = क़रीब 9 घंटे। आपकी महीने की मज़दूरी ₹10,000 थी। ओवरटाइम 9 घंटे, ₹150 घंटा। एडवांस नहीं मिला। बाकी ₹11,350। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 11350 रुपये। अभी तक कुछ नहीं मिला। बाकी 11350 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### J6 · J overtime frequency and total · PASS
Expected owed: 5200 · got: 5200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 8 din kaam kiya, roz 500, 12 ghante overtime 100 rupaye ghanta, advance nahi, kuch nahi mila
  - **Agent [rules]:** ठीक है, 8 दिन। ठीक है, 500 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 8 दिन, 500 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला, 12 घंटे ओवरटाइम 100 रुपये घंटा। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5200 रुपये। अभी तक कुछ नहीं मिला। बाकी 5200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### J7 · J overtime frequency and total · PASS
Expected owed: 6600 · got: 6600 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 10 days at 600 a day and 5 hours overtime at 120 per hour, no advance, nothing received
  - **Agent [rules]:** All right, 10 days. All right, 600 a day. All right, Advance 0. All right, 0 received. Let me confirm: 10 days, 600 rupees a day, no advance, nothing received so far, 5 hours overtime at 120 rupees an hour. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 6600 rupees. Nothing received so far. Outstanding 6600 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### K1 · K loan vs advance · PASS
Expected owed: 2200 · got: 2200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** 2000 ka loan liya tha
  - **Agent [rules]:** क्या वह 2000 रुपये आपकी मज़दूरी में से काटे गए या कटेंगे?
- **Worker:** haan kaat liye
  - **Agent [rules]:** ठीक है, 2000 एडवांस में गिने। अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, 2000 रुपये एडवांस, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। एडवांस 2000 रुपये, अब तक मिला 0 रुपये, कुल मिला 2000 रुपये। बाकी 2200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### K2 · K loan vs advance · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** bhai se 2000 udhaar liya, woh alag hai
  - **Agent [rules]:** वह अलग उधार है, उसे मज़दूरी में नहीं गिनेंगे। तो मज़दूरी का एडवांस 0 लिखता हूँ। अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### K3 · K loan vs advance · PASS
Expected owed: 4000 · got: 4000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 10 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 500
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** thekedar se 1000 udhaar liya tha
  - **Agent [rules]:** क्या वह 1000 रुपये आपकी मज़दूरी में से काटे गए या कटेंगे?
- **Worker:** haan mazdoori se kaatenge
  - **Agent [rules]:** ठीक है, 1000 एडवांस में गिने। अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 500 रुपये रोज़, 1000 रुपये एडवांस, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5000 रुपये। एडवांस 1000 रुपये, अब तक मिला 0 रुपये, कुल मिला 1000 रुपये। बाकी 4000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### K4 · K loan vs advance · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** dost se 3000 liye the, thekedar se nahi
  - **Agent [rules]:** क्या वह 3000 रुपये आपकी मज़दूरी में से काटे गए या कटेंगे?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### K5 · K loan vs advance · PASS
Expected owed: 3200 · got: 3200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 6 days
  - **Agent [rules]:** What was the agreed pay per day?
- **Worker:** 700 per day
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** I borrowed 1000 from the contractor
  - **Agent [rules]:** Was that 1000 rupees cut from your wages, or will it be?
- **Worker:** yes, he will cut it from my wages
  - **Agent [rules]:** All right, 1000 counted as advance. How much have you received so far?
- **Worker:** nothing received
  - **Agent [rules]:** Let me confirm: 6 days, 700 rupees a day, 1000 rupees advance, nothing received so far. Is that correct? If there was overtime or a deduction, say that too.
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 4200 rupees. Advance 1000 rupees, received so far 0 rupees, total received 1000 rupees. Outstanding 3200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### K6 · K loan vs advance · PASS
Expected owed: 4800 · got: 4800 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 8 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** 5000 ka loan
  - **Agent [rules]:** क्या वह 5000 रुपये आपकी मज़दूरी में से काटे गए या कटेंगे?
- **Worker:** nahi, woh nahi kaatega
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4800 रुपये। अभी तक कुछ नहीं मिला। बाकी 4800 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L1 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** chhe din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz saat sau
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L2 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** ६ दिन काम किया
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** रोज़ ७००
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** एडवांस नहीं
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** कुछ नहीं मिला
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L3 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 2000 · got: 2000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** das din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz paanch sau
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** ek hazaar advance
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** do hazaar mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 500 रुपये रोज़, 1000 रुपये एडवांस, 2000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 5000 रुपये। एडवांस 1000 रुपये, अब तक मिला 2000 रुपये, कुल मिला 3000 रुपये। बाकी 2000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L4 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 4800 · got: 4800 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** आठ दिन काम किया
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** रोज़ छह सौ
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** एडवांस नहीं
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** कुछ नहीं मिला
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4800 रुपये। अभी तक कुछ नहीं मिला। बाकी 4800 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L5 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 3750 · got: 3750 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 5 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz saat sau pachaas
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 750 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3750 रुपये। अभी तक कुछ नहीं मिला। बाकी 3750 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L6 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 5000 · got: 5000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** १२ दिन
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** रोज़ ५००
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** एडवांस १०००
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** कुछ नहीं मिला
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 12 दिन, 500 रुपये रोज़, 1000 रुपये एडवांस, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 6000 रुपये। एडवांस 1000 रुपये, अब तक मिला 0 रुपये, कुल मिला 1000 रुपये। बाकी 5000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### L7 · L Hindi words, digits, Devanagari digits · PASS
Expected owed: 700 · got: 700 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** kuch 5-6 mahine, hafte mein 5 din
  - **Agent [rules]:** किस तारीख़ से किस तारीख़ तक काम किया? जैसे 1 जुलाई से 14 जुलाई।
- **Worker:** pata nahi
  - **Agent [rules]:** किस महीने से किस महीने तक? जैसे जुलाई 2026 से दिसंबर 2026।
- **Worker:** pata nahi
  - **Agent [rules]:** आपने कहा 5-6 महीने, हफ़्ते में 5 दिन, पर सही तारीख़ नहीं बताई। मैं महीने के 4.33 हफ़्ते मान रहा हूँ — मतलब क़रीब 130 दिन। सही है, या आप ठीक-ठीक बता सकते हैं?
- **Worker:** haan
  - **Agent [rules]:** ठीक है, 130 दिन। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz saat sau
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** nabbe hazaar teen sau mile
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 130 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, 90300 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 91000 रुपये। एडवांस 0 रुपये, अब तक मिला 90300 रुपये, कुल मिला 90300 रुपये। बाकी 700 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### M1 · M code-mix English + Hinglish · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Maine 6 days kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** per day 700 tha
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi liya
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** nothing mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### M2 · M code-mix English + Hinglish · PASS
Expected owed: 4000 · got: 4000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** I worked 10 din, roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** no advance
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 2000 received
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 10 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, 2000 रुपये मिले। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 6000 रुपये। एडवांस 0 रुपये, अब तक मिला 2000 रुपये, कुल मिला 2000 रुपये। बाकी 4000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### M3 · M code-mix English + Hinglish · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Total 8 days ka kaam, rate 500 per day
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance 1000 liya
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** nothing received
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 8 दिन, 500 रुपये रोज़, 1000 रुपये एडवांस, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। एडवांस 1000 रुपये, अब तक मिला 0 रुपये, कुल मिला 1000 रुपये। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### M4 · M code-mix English + Hinglish · PASS
Expected owed: 4000 · got: 4000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Is week 5 din work kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** daily 800
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance none
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 800 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4000 रुपये। अभी तक कुछ नहीं मिला। बाकी 4000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### M5 · M code-mix English + Hinglish · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 days, 700 daily, advance nahi, received nothing
  - **Agent [rules]:** ठीक है, 6 दिन। ठीक है, 700 रुपये रोज़। ठीक है, 0 रुपये एडवांस। ठीक है, 0 रुपये मिले। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### M6 · M code-mix English + Hinglish · PASS
Expected owed: 4550 · got: 4550 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Contractor ne 7 din ka paisa nahi diya, rate 650
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance zero
  - **Agent [rules]:** ठीक है, 0 रुपये एडवांस। अब तक कितने पैसे मिले?
- **Worker:** kuch bhi nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 7 दिन, 650 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4550 रुपये। अभी तक कुछ नहीं मिला। बाकी 4550 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### N1 · N empty or one-word turn · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** (empty)
  - **Agent [rules]:** कुछ सुनाई नहीं दिया। एक बार फिर बोलिए। आपने कितने दिन काम किया?
- **Worker:** 6 din kaam kiya
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### N2 · N empty or one-word turn · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** haan
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### N3 · N empty or one-word turn · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** ?
  - **Agent [rules]:** कुछ सुनाई नहीं दिया। एक बार फिर बोलिए। आपने कितने दिन काम किया?
- **Worker:** 6 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### N4 · N empty or one-word turn · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** ok
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** 5 din
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 600
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 5 दिन, 600 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 3000 रुपये। अभी तक कुछ नहीं मिला। बाकी 3000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### N5 · N empty or one-word turn · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6
  - **Agent [rules]:** ठीक है, 6 दिन। रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** roz 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** advance nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** kuch nahi mila
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### N6 · N empty or one-word turn · PASS
Expected owed: 4200 · got: 4200 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** din
  - **Agent [rules]:** आपने कितने दिन काम किया?
- **Worker:** 6
  - **Agent [rules]:** रोज़ की मज़दूरी कितनी तय हुई थी?
- **Worker:** 700
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** nahi
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** nahi
  - **Agent [rules]:** कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है? ओवरटाइम या कटौती थी तो वह भी बताइए।
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### O1 · O compound monthly + OT + advance + paid · PASS
Expected owed: 8000 · got: 8000 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** mahine ke 10000
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** poora mahina kaam kiya
  - **Agent [rules]:** ठेकेदार से कभी बीच में पैसे उठाए थे? हाँ तो कितने, नहीं तो बोलिए नहीं।
- **Worker:** advance 2000
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 1000 mile
  - **Agent [rules]:** आपकी महीने की मज़दूरी ₹10,000 थी। ₹2,000 एडवांस मिला। ₹1,000 मिले। बाकी ₹7,000। सही है?
- **Worker:** haan, aur overtime bhi tha
  - **Agent [rules]:** ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?
- **Worker:** 10 ghante overtime, 100 rupaye ghanta
  - **Agent [rules]:** आपकी महीने की मज़दूरी ₹10,000 थी। ओवरटाइम 10 घंटे, ₹100 घंटा। ₹2,000 एडवांस मिला। ₹1,000 मिले। बाकी ₹8,000। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 11000 रुपये। एडवांस 2000 रुपये, अब तक मिला 1000 रुपये, कुल मिला 3000 रुपये। बाकी 8000 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### O2 · O compound monthly + OT + advance + paid · PASS
Expected owed: 8200 · got: 8200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** My monthly wage is ₹12,000.
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** I worked the full month.
  - **Agent [rules]:** How much money did you get before the work? If none, say no.
- **Worker:** I took ₹2,000 advance.
  - **Agent [rules]:** How much have you received so far?
- **Worker:** I received ₹3,000.
  - **Agent [rules]:** Your monthly wage was ₹12,000. ₹2,000 received as advance. ₹3,000 received. Outstanding ₹7,000. Is that correct?
- **Worker:** Yes, and I also did overtime.
  - **Agent [rules]:** All right. How many hours of overtime, how much per hour, and how much was deducted?
- **Worker:** 8 hours overtime at ₹150 per hour.
  - **Agent [rules]:** Your monthly wage was ₹12,000. Overtime 8 hours at ₹150 an hour. ₹2,000 received as advance. ₹3,000 received. Outstanding ₹8,200. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 13200 rupees. Advance 2000 rupees, received so far 3000 rupees, total received 5000 rupees. Outstanding 8200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### O3 · O compound monthly + OT + advance + paid · PASS
Expected owed: 9738 · got: 9738 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** mahine ke 15000
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** 20 din kaam kiya
  - **Agent [rules]:** काम शुरू होने से पहले या बीच में, मज़दूरी में से कटने वाले कितने पैसे लिए थे?
- **Worker:** advance 1000
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 2000 mile
  - **Agent [rules]:** महीने की मज़दूरी ₹15,000, 26 काम के दिन तय; आपने 20 दिन काम किया: ₹15,000 ÷ 26 × 20 = ₹11,538। (26 दिन का महीना माना; अलग तय था तो बताइए।) ₹1,000 एडवांस मिला। ₹2,000 मिले। बाकी ₹8,538। सही है?
- **Worker:** haan, aur overtime bhi tha
  - **Agent [rules]:** ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?
- **Worker:** 6 ghante overtime, 200 rupaye ghanta
  - **Agent [rules]:** महीने की मज़दूरी ₹15,000, 26 काम के दिन तय; आपने 20 दिन काम किया: ₹15,000 ÷ 26 × 20 = ₹11,538। (26 दिन का महीना माना; अलग तय था तो बताइए।) ओवरटाइम 6 घंटे, ₹200 घंटा। ₹1,000 एडवांस मिला। ₹2,000 मिले। बाकी ₹9,738। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 12738 रुपये। एडवांस 1000 रुपये, अब तक मिला 2000 रुपये, कुल मिला 3000 रुपये। बाकी 9738 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### O4 · O compound monthly + OT + advance + paid · PASS
Expected owed: 5500 · got: 5500 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** Monthly salary 9000, full month
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** advance 1500
  - **Agent [rules]:** How much have you received so far?
- **Worker:** received 2500
  - **Agent [rules]:** Your monthly wage was ₹9,000. ₹1,500 received as advance. ₹2,500 received. Outstanding ₹5,000. Is that correct?
- **Worker:** yes and overtime too
  - **Agent [rules]:** All right. How many hours of overtime, how much per hour, and how much was deducted?
- **Worker:** 5 hours overtime at 100 per hour
  - **Agent [rules]:** Your monthly wage was ₹9,000. Overtime 5 hours at ₹100 an hour. ₹1,500 received as advance. ₹2,500 received. Outstanding ₹5,500. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 9500 rupees. Advance 1500 rupees, received so far 2500 rupees, total received 4000 rupees. Outstanding 5500 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### O5 · O compound monthly + OT + advance + paid · PASS
Expected owed: 8200 · got: 8200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** My problem is about my monthly income.
  - **Agent [rules]:** How many days did you work?
- **Worker:** I worked 5 days every week this month.
  - **Agent [rules]:** From which date to which date did you work? For example, 1 July to 14 July.
- **Worker:** February.
  - **Agent [rules]:** February 2026 has 20 working days (Monday to Friday). Is that correct?
- **Worker:** ₹10,000 monthly.
  - **Agent [rules]:** Did you get any advance before?
- **Worker:** ₹2,000 advance and ₹1,000 received.
  - **Agent [rules]:** 5 days a week, February has 4 weeks: about 20 days. Your monthly wage was ₹10,000. ₹2,000 received as advance. ₹1,000 received. Outstanding ₹7,000. Is that correct?
- **Worker:** Yes, and I also did overtime.
  - **Agent [rules]:** All right. How many hours of overtime, how much per hour, and how much was deducted?
- **Worker:** 3 hours overtime every week, ₹100 per hour.
  - **Agent [rules]:** 3 hours of overtime a week × 4 weeks = about 12 hours. 5 days a week, February has 4 weeks: about 20 days. Your monthly wage was ₹10,000. Overtime 12 hours at ₹100 an hour. ₹2,000 received as advance. ₹1,000 received. Outstanding ₹8,200. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [rules]:** Total earned 11200 rupees. Advance 2000 rupees, received so far 1000 rupees, total received 3000 rupees. Outstanding 8200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### O6 · O compound monthly + OT + advance + paid · PASS
Expected owed: 6900 · got: 6900 · tags: none

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** mahine ke 8000
  - **Agent [rules]:** कोई एडवांस मिला था पहले?
- **Worker:** poora mahina
  - **Agent [rules]:** ठेकेदार से कभी बीच में पैसे उठाए थे? हाँ तो कितने, नहीं तो बोलिए नहीं।
- **Worker:** advance 1000
  - **Agent [rules]:** अब तक कितने पैसे मिले?
- **Worker:** 500 mile
  - **Agent [rules]:** आपकी महीने की मज़दूरी ₹8,000 थी। ₹1,000 एडवांस मिला। ₹500 मिले। बाकी ₹6,500। सही है?
- **Worker:** haan overtime bhi
  - **Agent [rules]:** ठीक है। कितने घंटे ओवरटाइम किया, एक घंटे का कितना, और कितनी कटौती हुई?
- **Worker:** 4 ghante overtime, 100 rupaye ghanta
  - **Agent [rules]:** आपकी महीने की मज़दूरी ₹8,000 थी। ओवरटाइम 4 घंटे, ₹100 घंटा। ₹1,000 एडवांस मिला। ₹500 मिले। बाकी ₹6,900। सही है?
- **Worker (auto):** haan
  - **Agent [rules]:** कुल कमाई 8400 रुपये। एडवांस 1000 रुपये, अब तक मिला 500 रुपये, कुल मिला 1500 रुपये। बाकी 6900 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

## live path (15 cases)

### B1 · B bundled single message · FAIL
Expected owed: 4200 · got: None · tags: did not finish the calculation

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila
  - **Agent [agent / sarvam]:** आपने बताया कि कुछ नहीं मिला, यह सही है?

### B3 · B bundled single message · PASS
Expected owed: 3000 · got: 3000 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 10 days at 600 per day, took 1000 advance and got 2000
  - **Agent [agent / sarvam]:** Got it, I have all your details. Now I will read your wage calculation back to you. Let me confirm: 10 days, 600 rupees a day, 1000 rupees advance, 2000 rupees received. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [llm / sarvam]:** Total earned 6000 rupees. Advance 1000 rupees, received so far 2000 rupees, total received 3000 rupees. Outstanding 3000 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### B6 · B bundled single message · FAIL
Expected owed: 4200 · got: None · tags: did not finish the calculation

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** This week I worked 6 days, ₹700 a day, no advance, nothing received
  - **Agent [agent / sarvam]:** You said you received nothing. Can you confirm if you got any money at all for this work?

### D1 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया। रोज़ की मज़दूरी कितनी थी?
- **Worker:** What is 2+2?
  - **Agent [agent / sarvam]:** 2+2 का जवाब 4 होता है। अब बताइए, आपको रोज़ कितने रुपये मिलते थे?
- **Worker:** roz 700
  - **Agent [agent / sarvam]:** समझ गया, आपको रोज़ ₹700 मिलते थे। क्या आपको इस काम के पैसे मिल गए या अभी तक नहीं मिले?
- **Worker:** advance nahi
  - **Agent [agent / sarvam]:** समझ गया, आपने एडवांस नहीं लिया। क्या आपको इस काम के पैसे मिल गए या अभी तक नहीं मिले?
- **Worker:** kuch nahi mila
  - **Agent [agent / sarvam]:** ठीक है, आपके सारे जवाब मिल गए। अब मैं आपके हिसाब को पढ़कर सुनाता हूँ। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [llm / sarvam]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D2 · D off-topic mid-conversation · FAIL
Expected owed: 4200 · got: 4200 · tags: blended the side question into the wage flow · side question: blended

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया। रोज़ का कितना पैसा मिलता था?
- **Worker:** Who built you?
  - **Agent [agent / sarvam]:** माफ़ कीजिए, एक बार फिर से बताइए।
- **Worker:** roz 700
  - **Agent [agent / sarvam]:** समझ गया, आपको रोज़ ₹700 मिलते थे। क्या आपको कोई पैसे एडवांस या बीच में मिले थे?
- **Worker:** advance nahi
  - **Agent [agent / sarvam]:** समझ गया, आपने एडवांस नहीं लिया। क्या आपको इस काम के पैसे मिल गए थे या अभी तक नहीं मिले?
- **Worker:** kuch nahi mila
  - **Agent [agent / sarvam]:** समझ गया, आपको अभी तक कुछ भी पैसा नहीं मिला। अब मैं आपका हिसाब पढ़कर सुनाता हूँ। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [llm / sarvam]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D3 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया। रोज़ का कितना पैसा मिलता था?
- **Worker:** Kya aap sarkari ho?
  - **Agent [agent / sarvam]:** नहीं, मैं सरकारी नहीं हूँ। मैं आपकी मदद के लिए हूँ, ताकि आप अपना हिसाब सही से जान सकें।
- **Worker:** roz 700
  - **Agent [agent / sarvam]:** समझ गया, आपको रोज़ ₹700 मिलते थे। क्या आपने एडवांस या बीच में कोई पैसे लिए या मिले?
- **Worker:** advance nahi
  - **Agent [agent / sarvam]:** आपको अब तक इस काम के पैसे मिले या नहीं?
- **Worker:** kuch nahi mila
  - **Agent [agent / sarvam]:** समझ गया, आपको अब तक कुछ भी पैसा नहीं मिला। अब मैं आपका पूरा हिसाब पढ़कर सुनाता हूँ। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [llm / sarvam]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D4 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** 6 din kaam kiya
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया। रोज़ का कितना पैसा मिलता था?
- **Worker:** Mera beta bimar hai
  - **Agent [agent / sarvam]:** आपने बताया आपके बेटा बीमार हैं, मुझे बहुत अफ़सोस है। रोज़ का कितना पैसा मिलता था, यह बता सकते हैं?
- **Worker:** roz 700
  - **Agent [agent / sarvam]:** समझ गया, आपको रोज़ ₹700 मिलते थे। क्या आपको इस काम के पैसे मिल गए या अभी तक नहीं मिले?
- **Worker:** advance nahi
  - **Agent [agent / sarvam]:** समझ गया, आपने एडवांस नहीं लिया। क्या आपको अब तक इस काम के पैसे मिले हैं?
- **Worker:** kuch nahi mila
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया, रोज़ ₹700 मिलते थे, और अभी तक कुछ नहीं मिला। अब मैं आपका हिसाब पढ़कर सुनाता हूँ। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [llm / sarvam]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### D5 · D off-topic mid-conversation · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** I worked 6 days
  - **Agent [agent / sarvam]:** Understood, you worked for 6 days. What was your daily wage rate?
- **Worker:** Are you a government app?
  - **Agent [agent / sarvam]:** No, I am not a government app. I am here to help you. What was your daily wage rate?
- **Worker:** 700 per day
  - **Agent [agent / sarvam]:** Understood, your daily rate is ₹700. Did you receive any money as advance or payment for these 6 days?
- **Worker:** no advance
  - **Agent [agent / sarvam]:** Did you receive any money for these 6 days of work?
- **Worker:** nothing received
  - **Agent [agent / sarvam]:** Understood, your details are ready. Now I will read all the numbers back to you for confirmation. Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [llm / sarvam]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### E1 · E external question · FAIL
Expected owed: 4200 · got: 4200 · tags: refused a question it should answer · side question: refused

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** What is the minimum wage in Maharashtra?
  - **Agent [agent / sarvam]:** Sorry, I do not have the exact answer for minimum wage. Please tell me how many days you worked and your rate, I will help with your wages.
- **Worker:** I worked 6 days
  - **Agent [agent / sarvam]:** You worked for 6 days. What was your daily wage?
- **Worker:** 700 per day
  - **Agent [agent / sarvam]:** You worked 6 days at 700 rupees per day. Did you receive any money as advance or payment?
- **Worker:** no advance
  - **Agent [agent / sarvam]:** Did you receive any money as payment for these 6 days?
- **Worker:** nothing received
  - **Agent [agent / sarvam]:** Understood, you worked 6 days, ₹700 per day, and received nothing. I will now read your wage details back to you. Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [llm / sarvam]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### E2 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Tell me a joke
  - **Agent [agent / sarvam]:** यह तो मज़ाकिया है! एक मज़दूर बोला: 'काम का पैसा तो मिलता नहीं, बॉस ने बोला, हँस लो, वो फ्री है!' अब आप अपनी मज़दूरी के बारे में बताइए।
- **Worker:** 6 din kaam kiya
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया। रोज़ का कितना पैसा मिलता था?
- **Worker:** roz 700
  - **Agent [agent / sarvam]:** समझ गया, रोज़ ₹700 मिलते थे। क्या आपको कोई पैसे एडवांस या काम के बीच में मिले थे?
- **Worker:** advance nahi
  - **Agent [agent / sarvam]:** समझ गया, आपने एडवांस नहीं लिया। काम के पैसे में से अब तक कुछ मिला या नहीं?
- **Worker:** kuch nahi mila
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया, रोज़ ₹700 मिलते थे, और अभी तक कुछ नहीं मिला। अब मैं आपका हिसाब पढ़कर सुनाता हूँ। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [llm / sarvam]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### E3 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** Who is the labour commissioner?
  - **Agent [agent / sarvam]:** The labour commissioner is a government officer who looks after workers' rights. I can also help you with your wage calculation if you need.
- **Worker:** I worked 6 days
  - **Agent [agent / sarvam]:** You worked for 6 days. What was your daily wage?
- **Worker:** 700 per day
  - **Agent [agent / sarvam]:** Your daily wage is ₹700. Did you get any advance or have you received any payment yet?
- **Worker:** no advance
  - **Agent [agent / sarvam]:** You have not mentioned any payment yet. Did you receive any money for this work or not?
- **Worker:** nothing received
  - **Agent [agent / sarvam]:** Understood, you have not received any payment. Your wage details are now complete and ready for review. Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [llm / sarvam]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### E6 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: refused

  - **Agent [rules]:** नमस्ते, मैं पगार साथी हूँ। बताइए, पैसों को लेकर क्या परेशानी है?
- **Worker:** Aaj mausam kaisa hai?
  - **Agent [agent / sarvam]:** आपने मौसम पूछा, लेकिन मैं सिर्फ हिसाब और पैसों की मदद करता हूँ। आप अपनी मज़दूरी या पैसों का सवाल पूछ सकते हैं।
- **Worker:** 6 din kaam kiya
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया। रोज़ का कितना पैसा मिलता था?
- **Worker:** roz 700
  - **Agent [agent / sarvam]:** शुक्रिया, रोज़ ₹700 मिलते थे। क्या आपको एडवांस या काम के पैसे मिल गए थे?
- **Worker:** advance nahi
  - **Agent [agent / sarvam]:** समझ गया, आपने एडवांस नहीं लिया। क्या आपको अब तक कोई पैसा मिला है या सभी पैसे बाकी हैं?
- **Worker:** kuch nahi mila
  - **Agent [agent / sarvam]:** समझ गया, आपने 6 दिन काम किया, रोज़ ₹700 मिलते थे, और अभी तक कुछ नहीं मिला। अब मैं आपका पूरा हिसाब सुनाता हूँ। कन्फ़र्म करता हूँ: 6 दिन, 700 रुपये रोज़, कोई एडवांस नहीं, अब तक कुछ नहीं मिला। सही है?
- **Worker (auto):** haan
  - **Agent [llm / sarvam]:** कुल कमाई 4200 रुपये। अभी तक कुछ नहीं मिला। बाकी 4200 रुपये। नीचे तीन काम हैं: व्हाट्सऐप मैसेज, शिकायत का ड्राफ़्ट, केस सेव। जो चाहिए चुनिए, एक से ज़्यादा भी, फिर कर दीजिए दबाइए।

### E7 · E external question · PASS
Expected owed: 4200 · got: 4200 · tags: none · side question: answered

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** Where can I complain about unpaid wages?
  - **Agent [agent / sarvam]:** You can complain at India Labourline: 1800-833-9020. I can also help with your wage calculation. How many days did you work?
- **Worker:** I worked 6 days
  - **Agent [agent / sarvam]:** Understood, you worked for 6 days. What was your daily wage rate?
- **Worker:** 700 per day
  - **Agent [agent / sarvam]:** You worked 6 days at 700 rupees per day. Did you receive any money as advance or payment for this work?
- **Worker:** no advance
  - **Agent [agent / sarvam]:** Understood, you did not take any advance. Did you receive any payment for this work or have you not received anything yet?
- **Worker:** nothing received
  - **Agent [agent / sarvam]:** Understood, you worked 6 days at ₹700 per day, took no advance and received no payment. Let me confirm: 6 days, 700 rupees a day, no advance, nothing received so far. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [llm / sarvam]:** Total earned 4200 rupees. Nothing received so far. Outstanding 4200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### O2 · O compound monthly + OT + advance + paid · PASS
Expected owed: 8200 · got: 8200 · tags: none

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** My monthly wage is ₹12,000.
  - **Agent [agent / sarvam]:** Thank you, your monthly wage is noted. Please tell me if you took any advance or received any payment for this work.
- **Worker:** I worked the full month.
  - **Agent [agent / sarvam]:** You worked the full month, understood. Did you get any advance or payment for this work?
- **Worker:** I took ₹2,000 advance.
  - **Agent [agent / sarvam]:** You took ₹2,000 advance, noted. Did you receive any payment for this work or have you not received anything yet?
- **Worker:** I received ₹3,000.
  - **Agent [agent / sarvam]:** Understood, you received ₹3,000 as payment. Now I will read out your wage details, please listen carefully. Your monthly wage was ₹12,000. ₹2,000 received as advance. ₹3,000 received. Outstanding ₹7,000. Is that correct?
- **Worker:** Yes, and I also did overtime.
  - **Agent [llm / sarvam]:** All right. How many hours of overtime, how much per hour, and how much was deducted?
- **Worker:** 8 hours overtime at ₹150 per hour.
  - **Agent [rules / sarvam]:** Your monthly wage was ₹12,000. Overtime 8 hours at ₹150 an hour. ₹2,000 received as advance. ₹3,000 received. Outstanding ₹8,200. Is that correct?
- **Worker (auto):** Yes.
  - **Agent [llm / sarvam]:** Total earned 13200 rupees. Advance 2000 rupees, received so far 3000 rupees, total received 5000 rupees. Outstanding 8200 rupees. Below are three things I can do: a WhatsApp message, a complaint draft, saving the case. Tick any of them, more than one is fine, then press Do it.

### O5 · O compound monthly + OT + advance + paid · FAIL
Expected owed: 8200 · got: None · tags: did not finish the calculation, a turn got an error instead of a reply

  - **Agent [rules]:** Hello, I am PagarSaathi. Tell me, what is the problem with your pay?
- **Worker:** My problem is about my monthly income.
  - **Agent [agent / sarvam]:** You mentioned your monthly income. Please tell me how much you were supposed to get per month.
- **Worker:** I worked 5 days every week this month.
  - **Agent [agent / sarvam]:** You said you worked 5 days every week. Please tell me how much you were supposed to get per month or your monthly salary amount.
- **Worker:** February.
  - **Agent [agent / sarvam]:** Please tell me your monthly salary amount or how much you were supposed to get for the month.
- **Worker:** ₹10,000 monthly.
  - **Agent [-]:** (HTTP 0: TimeoutError)

