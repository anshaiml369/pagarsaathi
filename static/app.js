// PagarSaathi front end.
// Voice IN: one big button. Tap, speak, then tap again or stay quiet for 2 seconds; the recording goes to
// POST /voice, which turns it into text and answers. Wispr Flow still works: it dictates into a field that is
// never shown. Typing lives only at /?mode=text, and /?mode=scripted is the demo that types for itself.
// Voice OUT is Sarvam Bulbul (natural Hindi) when the server has a key, or a pre-recorded clip;
// otherwise the browser's own SpeechSynthesis (free). No arithmetic happens here: every number on the
// card comes from the server (wage_math.py). The count-up only animates the server's final value.
(() => {
  const params = new URLSearchParams(location.search);
  const scripted = params.get('mode') === 'scripted';
  const textMode = params.get('mode') === 'text';
  const voiceMode = !scripted && !textMode;
  document.body.classList.toggle('voice', voiceMode);
  const debug = params.get('debug') === '1';
  const dlog = (...a) => { if (debug) console.log('[PagarSaathi]', new Date().toISOString().slice(11, 23), ...a); };

  // The demo conversation: what the worker says (via Wispr Flow) at each turn.
  // Keep in sync with scripts/make_demo_audio.py. The compound case: a weekly wage split by the worker's own
  // days a week (Python asks), overtime, an advance, a yes: 6 × 833 + 7 × 500 − 3,000 = ₹5,498.
  const SCRIPT = [
    'This week I worked 6 days',
    'They pay me ₹5,000 a week',
    '6 days a week normally',
    'I also did 7 hours of overtime at ₹500 per hour',
    'I took ₹3,000 advance, I got nothing else',
    'Yes',
  ];

  // UI strings per language. Agent lines come from the server; these are the page's own labels.
  const UI = {
    hi: {
      err_heard: 'सुन नहीं पाया, फिर से बोलिए।', err_empty: 'पहले Wispr Flow से बोलिए या लिखिए, फिर आगे दबाइए।',
      err_server: 'सर्वर से कनेक्शन नहीं हुआ।', err_draft: 'मसौदा नहीं बना। सर्वर से कनेक्शन नहीं हुआ।',
      keyless: 'डेमो मोड: नियम + रिकॉर्ड की हुई आवाज़ (की नहीं हैं)',
      edit_btn: 'नंबर बदलना है?', recalc: 'दोबारा हिसाब',
      speaking: 'बोल रहा है', bolo_word: 'बोलो', idle: 'नमस्ते। शुरू करने के लिए नीचे के बॉक्स में Wispr Flow से बोलिए।', replay: 'फिर से सुनिए',
      answer_label: 'आपका जवाब', answer_src: 'Wispr Flow / टाइप किया', placeholder: 'जैसे: छह दिन',
      caption: '<b>बोलें:</b> Mac पर <b>Fn दो बार</b> दबाएँ · iPhone पर <b>कीबोर्ड का माइक</b>। आपकी आवाज़ लिखावट बन जाती है।',
      hint: 'जवाब <b>Wispr Flow</b> से बोलिए: Mac पर Fn दो बार दबाइए · iPhone पर Wispr Flow कीबोर्ड',
      assist: 'मदद चाहिए? किसी साथी से पूछकर सिर्फ़ नंबर बोलिए।', empty: 'अभी कोई बात नहीं हुई।',
      tagline: 'मज़दूरी का हिसाब, आवाज़ से', start: 'शुरू करें', bolo: 'दबाइए, फिर Wispr Flow से बोलिए',
      continue: 'आगे', hisaab: 'हिसाब', baaki: 'बाकी', confirmed: 'पक्का',
      nodue: 'हिसाब के हिसाब से कोई पैसा बाकी नहीं है।', case_id: 'केस आईडी',
      hash_caption: 'यह हैश केस की पहचान है। केस में कोई बदलाव हुआ तो हैश मेल नहीं खाएगा, इससे बदलाव पकड़ा जा सकता है।',
      escalate: 'शिकायत: मसौदा', share: 'यूनियन / कानूनी मदद', delete_confirm: 'यह केस हमेशा के लिए डिलीट करें? इसका कोई रिकॉर्ड नहीं बचेगा।', delete_done: 'केस डिलीट हो गया।', delete: 'केस डिलीट', safety: 'यह ऐप पैसे नहीं भेजती। सिर्फ़ हिसाब और मैसेज बनाती है।', thinking: 'सोच रहा हूँ…', draft: 'शिकायत का मसौदा (कॉपी करके समाधान पोर्टल पर दीजिए)',
      copy: 'कॉपी करें', copied: 'कॉपी हो गया', msg: 'ठेकेदार को मैसेज', send: 'WhatsApp पर भेजें', again: 'नया हिसाब', log: 'बातचीत',
      notes: 'आपने बताया', f_days: 'दिन', f_rate: 'रोज़', f_advance: 'एडवांस', f_payments: 'मिला', sent: 'भेजा गया',
      f_months: 'महीने', f_monthly: 'मासिक', f_weeks: 'हफ़्ते', f_weekly: 'साप्ताहिक',
      followup_demo: '24 घंटे बाद का फ़ॉलो-अप चलाइए (डेमो)',
      reminder: 'ठेकेदार का वादा', followup: 'पिछला केस', beta: '' },
    mr: {
      err_heard: 'ऐकू आलं नाही, पुन्हा बोला.', err_empty: 'आधी Wispr Flow ने बोला किंवा लिहा, मग पुढे दाबा.',
      err_server: 'सर्व्हरशी कनेक्शन झालं नाही.', err_draft: 'मसुदा बनला नाही. सर्व्हरशी कनेक्शन झालं नाही.',
      keyless: 'डेमो मोड: नियम + रेकॉर्ड केलेला आवाज (की नाहीत)',
      edit_btn: 'आकडे बदला', recalc: 'पुन्हा हिशोब',
      speaking: 'बोलतोय', bolo_word: 'बोला', idle: 'नमस्कार. सुरू करण्यासाठी खालच्या बॉक्समध्ये Wispr Flow ने बोला.', replay: 'पुन्हा ऐका',
      answer_label: 'तुमचे उत्तर', answer_src: 'Wispr Flow / टाइप केलेले', placeholder: 'उदा: सहा दिवस',
      caption: '<b>बोला:</b> Mac वर <b>Fn दोनदा</b> दाबा · iPhone वर <b>कीबोर्डचा माइक</b>. तुमचा आवाज मजकूर बनतो.',
      hint: 'उत्तर <b>Wispr Flow</b> ने बोला: Mac वर Fn दोनदा दाबा · iPhone वर Wispr Flow कीबोर्ड',
      assist: 'मदत हवी? एखाद्या साथीदाराला विचारून फक्त आकडे सांगा.', empty: 'अजून काही बोलणे झाले नाही.',
      tagline: 'मजुरीचा हिशोब, आवाजाने', start: 'सुरू करा', bolo: 'दाबा, मग Wispr Flow ने बोला',
      continue: 'पुढे', hisaab: 'हिशोब', baaki: 'बाकी', confirmed: 'निश्चित',
      nodue: 'हिशोबानुसार कोणतेही पैसे बाकी नाहीत.', case_id: 'केस आयडी',
      hash_caption: 'हा हॅश केसचा फिंगरप्रिंट आहे. केसमध्ये बदल झाला तर हॅश जुळणार नाही, त्यामुळे बदल पकडता येतो.',
      escalate: 'तक्रार: मसुदा', share: 'युनियन / कायदेशीर मदत', delete_confirm: 'हा केस कायमचा डिलीट करायचा? त्याचा कोणताही रेकॉर्ड राहणार नाही.', delete_done: 'केस डिलीट झाला.', delete: 'केस डिलीट', safety: 'हे ॲप पैसे पाठवत नाही. फक्त हिशोब आणि मेसेज बनवते.', thinking: 'विचार करतोय…', draft: 'तक्रारीचा मसुदा (कॉपी करून समाधानवर द्या)',
      copy: 'कॉपी करा', copied: 'कॉपी झाले', msg: 'ठेकेदाराला मेसेज', send: 'व्हॉट्सॲपवर पाठवा', again: 'नवीन हिशोब', log: 'संवाद',
      notes: 'तुम्ही सांगितले', f_days: 'दिवस', f_rate: 'रोज', f_advance: 'ॲडव्हान्स', f_payments: 'मिळाले', sent: 'पाठवले',
      f_months: 'महिने', f_monthly: 'मासिक', f_weeks: 'आठवडे', f_weekly: 'साप्ताहिक',
      followup_demo: '24 तासांनंतरचा फॉलो-अप चालवा (डेमो)',
      reminder: 'ठेकेदाराचे वचन', followup: 'मागची केस', beta: '' },
    gu: {
      err_heard: 'સંભળાયું નહીં, ફરી બોલો.', err_empty: 'પહેલાં Wispr Flow થી બોલો કે લખો, પછી આગળ દબાવો.',
      err_server: 'સર્વર સાથે કનેક્શન થયું નહીં.', err_draft: 'મુસદ્દો બન્યો નહીં. સર્વર સાથે કનેક્શન થયું નહીં.',
      keyless: 'ડેમો મોડ: નિયમો + રેકોર્ડ કરેલો અવાજ (કી નથી)',
      edit_btn: 'આંકડા બદલો', recalc: 'ફરી હિસાબ',
      speaking: 'બોલી રહ્યો છું', bolo_word: 'બોલો', idle: 'નમસ્તે. શરૂ કરવા માટે નીચેના બૉક્સમાં Wispr Flow થી બોલો.', replay: 'ફરી સાંભળો',
      answer_label: 'તમારો જવાબ', answer_src: 'Wispr Flow / ટાઇપ કરેલું', placeholder: 'જેમ કે: છ દિવસ',
      caption: '<b>બોલો:</b> Mac પર <b>Fn બે વાર</b> દબાવો · iPhone પર <b>કીબોર્ડનું માઇક</b>. તમારો અવાજ લખાણ બની જાય છે.',
      hint: 'જવાબ <b>Wispr Flow</b> થી બોલો: Mac પર Fn બે વાર દબાવો · iPhone પર Wispr Flow કીબોર્ડ',
      assist: 'મદદ જોઈએ? કોઈ સાથીને પૂછીને ફક્ત આંકડા કહો.', empty: 'હજી કોઈ વાત થઈ નથી.',
      tagline: 'મજૂરીનો હિસાબ, અવાજથી', start: 'શરૂ કરો', bolo: 'દબાવો, પછી Wispr Flow થી બોલો',
      continue: 'આગળ', hisaab: 'હિસાબ', baaki: 'બાકી', confirmed: 'નક્કી',
      nodue: 'હિસાબ મુજબ કોઈ પૈસા બાકી નથી.', case_id: 'કેસ આઈડી',
      hash_caption: 'આ હેશ કેસની ફિંગરપ્રિન્ટ છે. કેસમાં ફેરફાર થાય તો હેશ મળશે નહીં, તેથી ફેરફાર પકડાઈ જાય છે.',
      escalate: 'ફરિયાદ: મુસદ્દો', share: 'યુનિયન / કાનૂની મદદ', delete_confirm: 'આ કેસ કાયમ માટે ડિલીટ કરવો છે? તેનો કોઈ રેકોર્ડ નહીં રહે.', delete_done: 'કેસ ડિલીટ થઈ ગયો.', delete: 'કેસ ડિલીટ', safety: 'આ એપ પૈસા મોકલતી નથી. ફક્ત હિસાબ અને મેસેજ બનાવે છે.', thinking: 'વિચારું છું…', draft: 'ફરિયાદનો મુસદ્દો (કૉપી કરીને સમાધાન પર આપો)',
      copy: 'કૉપી કરો', copied: 'કૉપી થયું', msg: 'ઠેકેદારને મેસેજ', send: 'વોટ્સએપ પર મોકલો', again: 'નવો હિસાબ', log: 'વાતચીત',
      notes: 'તમે કહ્યું', f_days: 'દિવસ', f_rate: 'રોજ', f_advance: 'એડવાન્સ', f_payments: 'મળ્યા', sent: 'મોકલ્યો',
      f_months: 'મહિના', f_monthly: 'માસિક', f_weeks: 'અઠવાડિયા', f_weekly: 'સાપ્તાહિક',
      followup_demo: '24 કલાક પછીનો ફોલો-અપ ચલાવો (ડેમો)',
      reminder: 'ઠેકેદારનું વચન', followup: 'ગયો કેસ', beta: '' },
    en: {
      err_heard: 'I could not hear that, please say it again.', err_empty: 'First speak or type with Wispr Flow, then press Continue.',
      err_server: 'Could not connect to the server.', err_draft: 'The draft was not made. Could not connect to the server.',
      keyless: 'Demo mode: rules + recorded voice (no API keys)',
      edit_btn: 'Edit numbers', recalc: 'Recalculate',
      speaking: 'speaking', bolo_word: 'Speak', idle: 'Hello. To start, speak into the box below with Wispr Flow.', replay: 'Play again',
      answer_label: 'Your answer', answer_src: 'Wispr Flow / typed', placeholder: 'Like: six days',
      caption: '<b>Speak:</b> on a Mac press <b>Fn twice</b> · on an iPhone use <b>the keyboard mic</b>. Your voice becomes text.',
      hint: 'Answer with <b>Wispr Flow</b>: on a Mac press Fn twice · on an iPhone use the Wispr Flow keyboard',
      assist: 'Need help? Ask a friend and just say the number.', empty: 'Nothing has been said yet.',
      tagline: 'Your wages, worked out by voice', start: 'Start', bolo: 'Tap, then speak with Wispr Flow',
      continue: 'Continue', hisaab: 'Calculation', baaki: 'Owed', confirmed: 'Confirmed',
      nodue: 'By this calculation nothing is owed.', case_id: 'Case ID',
      hash_caption: "This hash is the case's fingerprint. If the case is changed, the hash will no longer match, so the change can be detected.",
      escalate: 'Escalate: complaint draft', share: 'Union / legal aid', delete_confirm: 'Delete this case for good? No record of it will be kept.', delete_done: 'The case is deleted.', delete: 'Delete case', safety: 'This app does not send money. It only works out the sum and writes the message.', thinking: 'thinking…', draft: 'Complaint draft (copy it to SAMADHAN)',
      copy: 'Copy', copied: 'Copied', msg: 'Message to contractor', send: 'Send on WhatsApp', again: 'New calculation', log: 'Conversation',
      notes: 'You told us', f_days: 'Days', f_rate: 'Daily', f_advance: 'Advance', f_payments: 'Paid', sent: 'Sent',
      f_months: 'Months', f_monthly: 'Monthly', f_weeks: 'Weeks', f_weekly: 'Weekly',
      followup_demo: 'Simulate 24h Follow-Up (Demo)',
      reminder: "Contractor's promise", followup: 'Earlier case', beta: '', },
    bn: { tagline: 'মজুরির হিসাব, কণ্ঠে', start: 'শুরু করুন', continue: 'এগিয়ে যান', hisaab: 'হিসাব', baaki: 'বাকি',
      f_days: 'দিন', f_rate: 'রোজ', f_advance: 'অগ্রিম', f_payments: 'পেয়েছি', again: 'নতুন হিসাব', log: 'কথোপকথন',
      beta: 'বেটা: এজেন্ট বাংলায় উত্তর দেয়, কিন্তু পড়ে শোনানো হিসাব ও ফল হিন্দিতে।' },
    ta: { tagline: 'கூலி கணக்கு, குரலில்', start: 'தொடங்கு', continue: 'தொடர்', hisaab: 'கணக்கு', baaki: 'பாக்கி',
      f_days: 'நாள்', f_rate: 'தினக்கூலி', f_advance: 'முன்பணம்', f_payments: 'பெற்றது', again: 'புதிய கணக்கு', log: 'உரையாடல்',
      beta: 'பீட்டா: முகவர் தமிழில் பதில் தருவார், ஆனால் சரிபார்ப்பும் முடிவும் இந்தியில்.' },
    te: { tagline: 'కూలీ లెక్క, గొంతుతో', start: 'ప్రారంభించండి', continue: 'కొనసాగించు', hisaab: 'లెక్క', baaki: 'బాకీ',
      f_days: 'రోజులు', f_rate: 'రోజు కూలీ', f_advance: 'అడ్వాన్స్', f_payments: 'అందింది', again: 'కొత్త లెక్క', log: 'సంభాషణ',
      beta: 'బీటా: ఏజెంట్ తెలుగులో జవాబిస్తారు, కానీ చదివి వినిపించే లెక్క, ఫలితం హిందీలో.' },
    bho: { tagline: 'मजूरी के हिसाब, आवाज से', start: 'सुरू करीं', again: 'नया हिसाब',
      beta: 'Beta: Bhojpuri mein jawab, lekin read-back aur nateeja Hindi mein, Hindi aawaz se.' },
  };
  // the chooser, the header links and the three-action checklist
  Object.assign(UI.hi, { cal_add: 'कैलेंडर में जोड़िए', whats_new: 'नया क्या है', ptt_tap: 'दबाइए और बोलिए', ptt_rec: 'सुन रहा हूँ… बोलकर रुक जाइए', mic_blocked: 'माइक बंद है। नीचे के लिंक से लिखकर जवाब दे सकते हैं।', voice_off: 'अभी यहाँ आवाज़ से जवाब नहीं लिया जा रहा। नीचे के लिंक से लिखकर जवाब दे सकते हैं।', type_link: 'लिखकर जवाब दें', flow_or: 'या Wispr Flow से बोलें',
    lang_link: 'भाषा', my_cases: 'मेरे केस', act_title: 'अब क्या करना है?',
    act_message: 'WhatsApp मैसेज भेजना है', act_complaint: 'शिकायत का मसौदा बनाना है (श्रम आयुक्त / लेबरलाइन)',
    act_save: 'केस सेव करना है', do_it: 'कर दीजिए', act_hint: 'एक से ज़्यादा चुन सकते हैं।',
    act_none: 'कम से कम एक काम चुनिए।', wa_opened: 'WhatsApp खुल गया', wa_blocked: 'WhatsApp नहीं खुला: ब्राउज़र ने नया टैब रोका। मैसेज कॉपी करके भेजिए।',
    see_cases: 'मेरे केस देखिए', helpline: 'इंडिया लेबरलाइन (टोल-फ़्री)', samadhan: 'समाधान पोर्टल', built: 'Wispr Flow से बना', demo: 'डेमो',
    wa_copy: 'यह मैसेज कॉपी करके WhatsApp पर भेजिए:',
    wa_copied: 'मैसेज कॉपी हो गया — ज़रूरत हो तो WhatsApp में पेस्ट कर सकते हैं।',
    sent_q: 'क्या आपने WhatsApp पर मैसेज भेज दिया?', sent_yes: 'हाँ, भेज दिया', sent_no: 'नहीं, कॉपी करो',
    sent_marked: 'भेजा गया: {time}. केस नंबर: {ref}.' });
  Object.assign(UI.mr, { cal_add: 'कॅलेंडरमध्ये जोडा', whats_new: 'नवीन काय आहे', ptt_tap: 'दाबा आणि बोला', ptt_rec: 'ऐकतोय… बोलून झाल्यावर थांबा', mic_blocked: 'माइक बंद आहे. खालच्या लिंकवरून लिहून उत्तर देऊ शकता.', voice_off: 'आत्ता इथे आवाजाने उत्तर घेता येत नाही. खालच्या लिंकवरून लिहून उत्तर देऊ शकता.', type_link: 'लिहून उत्तर द्या', flow_or: 'किंवा Wispr Flow ने बोला',
    lang_link: 'भाषा', my_cases: 'माझ्या केस', act_title: 'आता काय करायचं?',
    act_message: 'व्हॉट्सॲप मेसेज पाठवायचा आहे', act_complaint: 'तक्रारीचा मसुदा बनवायचा आहे (कामगार आयुक्त / लेबरलाइन)',
    act_save: 'केस सेव्ह करायची आहे', do_it: 'करून द्या', act_hint: 'एकापेक्षा जास्त निवडू शकता.',
    act_none: 'किमान एक काम निवडा.', wa_opened: 'व्हॉट्सॲप उघडलं', wa_blocked: 'व्हॉट्सॲप उघडलं नाही: ब्राउझरने नवीन टॅब थांबवला. मेसेज कॉपी करून पाठवा.',
    see_cases: 'माझ्या केस बघा', helpline: 'इंडिया लेबरलाइन (टोल-फ्री)', samadhan: 'समाधान पोर्टल', built: 'Wispr Flow ने बनवले', demo: 'डेमो',
    wa_copy: 'हा मेसेज कॉपी करून WhatsApp वर पाठवा:',
    wa_copied: 'मेसेज कॉपी झाला — गरज असेल तर WhatsApp मध्ये पेस्ट करू शकता.',
    sent_q: 'तुम्ही WhatsApp वर मेसेज पाठवला का?', sent_yes: 'हो, पाठवला', sent_no: 'नाही, पुन्हा कॉपी करा',
    sent_marked: 'पाठवला: {time}. केस नंबर: {ref}.' });
  Object.assign(UI.gu, { cal_add: 'કૅલેન્ડરમાં ઉમેરો', whats_new: 'નવું શું છે', ptt_tap: 'દબાવો અને બોલો', ptt_rec: 'સાંભળું છું… બોલીને અટકો', mic_blocked: 'માઇક બંધ છે. નીચેની લિંકથી લખીને જવાબ આપી શકો.', voice_off: 'હમણાં અહીં અવાજથી જવાબ લઈ શકાતો નથી. નીચેની લિંકથી લખીને જવાબ આપી શકો.', type_link: 'લખીને જવાબ આપો', flow_or: 'અથવા Wispr Flow થી બોલો',
    lang_link: 'ભાષા', my_cases: 'મારા કેસ', act_title: 'હવે શું કરવું છે?',
    act_message: 'વોટ્સએપ મેસેજ મોકલવો છે', act_complaint: 'ફરિયાદનો મુસદ્દો બનાવવો છે (શ્રમ કમિશનર / લેબરલાઇન)',
    act_save: 'કેસ સેવ કરવો છે', do_it: 'કરી આપો', act_hint: 'એકથી વધુ પસંદ કરી શકો.',
    act_none: 'ઓછામાં ઓછું એક કામ પસંદ કરો.', wa_opened: 'વોટ્સએપ ખૂલ્યું', wa_blocked: 'વોટ્સએપ ન ખૂલ્યું: બ્રાઉઝરે નવું ટેબ રોક્યું. મેસેજ કૉપી કરીને મોકલો.',
    see_cases: 'મારા કેસ જુઓ', helpline: 'ઇન્ડિયા લેબરલાઇન (ટોલ-ફ્રી)', samadhan: 'સમાધાન પોર્ટલ', built: 'Wispr Flow થી બનેલું', demo: 'ડેમો',
    wa_copy: 'આ મેસેજ કૉપી કરીને WhatsApp પર મોકલો:',
    wa_copied: 'મેસેજ કૉપી થઈ ગયો — જરૂર હોય તો WhatsApp માં પેસ્ટ કરી શકો.',
    sent_q: 'તમે WhatsApp પર મેસેજ મોકલ્યો?', sent_yes: 'હા, મોકલ્યો', sent_no: 'ના, ફરી કૉપી કરો',
    sent_marked: 'મોકલ્યો: {time}. કેસ નંબર: {ref}.' });
  Object.assign(UI.en, { cal_add: 'Add to calendar', whats_new: 'What is new', ptt_tap: 'Tap and speak', ptt_rec: 'Listening… stop when you are done', mic_blocked: 'The microphone is off. You can type your answer with the link below.', voice_off: 'Voice answers are not working here right now. You can type your answer with the link below.', type_link: 'Type your answer', flow_or: 'Or speak with Wispr Flow',
    lang_link: 'Language', my_cases: 'My cases', act_title: 'What do you want done?',
    act_message: 'Send a WhatsApp message', act_complaint: 'Make a complaint draft (labour commissioner / India Labourline)',
    act_save: 'Save the case', do_it: 'Do it', act_hint: 'You can pick more than one.',
    act_none: 'Pick at least one.', wa_opened: 'WhatsApp opened', wa_blocked: 'WhatsApp did not open: the browser blocked the new tab. Copy the message and send it.',
    see_cases: 'See my cases', helpline: 'India Labourline (toll-free)', samadhan: 'SAMADHAN portal', built: 'Built with Wispr Flow', demo: 'Demo',
    wa_copy: 'Copy this message and send it on WhatsApp:',
    wa_copied: 'Message copied — you can paste it in WhatsApp if needed.',
    sent_q: 'Did you send the message on WhatsApp?', sent_yes: 'Yes, sent', sent_no: 'No, copy it again',
    sent_marked: 'Marked as sent at {time}. Case ID: {ref}.' });
  UI['en-mix'] = UI.en;
  // Bengali, Kannada, Punjabi, Tamil, Telugu: every label, from lang5/ on the server (no native review yet)
  Object.entries(window.UI_MORE || {}).forEach(([code, words]) => { UI[code] = { ...(UI[code] || {}), ...words }; });
  // the Wispr Flow board, the microphone fallback and the input-source badges, in every language (flow_words.py)
  Object.entries(window.FLOW_UI || {}).forEach(([code, words]) => { const k = code === 'en-mix' ? 'en' : code; UI[k] = Object.assign(UI[k] || {}, words); });
  const BETA = new Set(['bho', ...['bn', 'ta', 'te'].filter((c) => !(window.UI_MORE || {})[c])]);
  const BETA_NOTE = 'Beta: the agent replies in your language, but the read-back and the result are in Hindi.';
  const VOICE_BCP = { hi: 'hi-IN', 'en-mix': 'en-IN', mr: 'mr-IN', gu: 'gu-IN', bn: 'bn-IN', ta: 'ta-IN', te: 'te-IN', kn: 'kn-IN', pa: 'pa-IN' };
  // The language is chosen on the first screen and held by the server for the whole conversation.
  let lang = 'hi';
  let langChosen = false;
  // the four chosen languages have every key (tests/test_language_lock.py); beta languages fall back to Hindi
  const t = (key) => (UI[lang] && UI[lang][key]) || UI.hi[key] || (UI.en[key] || '');

  const $ = (id) => document.getElementById(id);
  const el = {
    q: $('q'), agent: $('agent-text'), speaking: $('speaking'), replay: $('replay'), bolo: $('bolo'), caption: $('bolo-caption'),
    form: $('answer-form'), answer: $('answer'), cont: $('continue'), status: $('status'), error: $('error'), assist: $('assist'),
    result: $('result'), calc: $('calc'), nodue: $('nodue'), previewWrap: $('preview-wrap'),
    preview: $('preview'), send: $('send'), again: $('again'), log: $('log'), chip: $('mode-chip'),
    keyless: $('keyless'), blocked: $('popup-blocked'), toast: $('toast'),
  };
  const show = (node, on = true) => node.classList.toggle('hidden', !on);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const inr = (n) => '₹' + Number(n).toLocaleString('en-IN');

  function applyLang() {
    document.documentElement.lang = lang === 'en-mix' ? 'en' : lang;
    if (started) loadStatusVoice();
    document.querySelectorAll('[data-i18n]').forEach((n) => {
      if (n.id === 'agent-text' && started) return;        // the agent's line, not the idle label
      const v = t(n.dataset.i18n); if (v) n.textContent = v;
    });
    if (t('bolo_word')) el.bolo.setAttribute('aria-label', t('bolo_word'));
    // Our own constant strings with <b> markup (never user or server text).
    document.querySelectorAll('[data-i18n-html]').forEach((n) => { const v = t(n.dataset.i18nHtml); if (v) n.innerHTML = v; });
    document.querySelectorAll('[data-i18n-ph]').forEach((n) => { const v = t(n.dataset.i18nPh); if (v) n.placeholder = v; });
    if ($('mic-help').dataset.key) $('mic-help-text').textContent = t($('mic-help').dataset.key);
    const note = $('beta-note');
    note.textContent = BETA.has(lang) ? (UI[lang].beta || BETA_NOTE) : '';
    show(note, BETA.has(lang));
    el.caption.textContent = voiceMode ? t(recorder ? 'ptt_rec' : 'ptt_alt_caption') : started ? t('bolo') : t('start');
    if (voiceMode) document.querySelector('#bolo .bolo-word').textContent = t('ptt_alt');   // the fallback, under the board
  }

  // ---------- motion (motion.dev, vanilla). One guard for reduced motion: opacity only. ----------
  const reduced = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  const M = window.Motion && window.Motion.animate ? window.Motion : null;
  const SPRING = M ? { type: M.spring, stiffness: 300, damping: 30 } : {};
  function anim(node, keyframes, options = {}) {
    if (!node) return Promise.resolve();
    let kf = keyframes;
    let opts = options;
    if (reduced.matches) {
      if (!kf.opacity) return Promise.resolve();          // nothing moves or scales
      kf = { opacity: kf.opacity };
      opts = { duration: 0.2, ease: 'linear' };
    }
    if (!M) { node.style.opacity = ''; return Promise.resolve(); }   // CDN failed: no animation, page still works
    try {
      const c = M.animate(node, kf, opts);
      return c && c.finished ? c.finished : Promise.resolve(c);
    } catch (e) { dlog('animate failed', e); node.style.opacity = ''; return Promise.resolve(); }
  }
  // ₹0 → final value, once per case; with reduced motion the final value appears at once.
  function countUp(node, value) {
    const final = inr(value);
    if (reduced.matches || value <= 0) { node.textContent = final; return; }
    const start = performance.now();
    const step = (now) => {
      const p = Math.max(0, Math.min(1, (now - start) / 600));
      const eased = 1 - Math.pow(1 - p, 3);                     // ease-out
      node.textContent = p < 1 ? inr(Math.round(value * eased)) : final;
      if (p < 1) requestAnimationFrame(step);
    };
    node.textContent = inr(0);
    requestAnimationFrame(step);
  }

  // ---------- the Bolo button's states ----------
  let started = false;
  let recorder = null;         // the MediaRecorder while the worker is speaking
  let listenTimer = null;
  // the shared voice-button animation (style.css .vbtn): a 0.4 s red flash on tap, the red ring while the voice comes in,
  // two red flashes when sending failed; waiting for the reply is the glowing status line under the question
  function vflash(btn, kind = 'flash') {
    if (!btn) return;
    btn.dataset.v = kind;
    clearTimeout(btn._vt);
    btn._vt = setTimeout(() => { if (btn.dataset.v === kind) btn.dataset.v = ''; }, kind === 'fail' ? 800 : 400);
  }
  const failFlash = (btn) => vflash(btn, 'fail');
  function setBolo(state) {
    el.bolo.dataset.state = state;
    if (state === 'recording') { clearTimeout(el.bolo._vt); el.bolo.dataset.v = 'rec'; }
    else if (el.bolo.dataset.v === 'rec') el.bolo.dataset.v = '';
    el.bolo.setAttribute('aria-disabled', state === 'disabled' ? 'true' : 'false');
    // once the case is done there is nothing to answer: no greyed-out Bolo that does nothing
    el.bolo.closest('.bolo-wrap').classList.toggle('hidden', state === 'disabled');
  }
  function listening() {            // Wispr Flow text is arriving in the box
    if (el.bolo.dataset.state === 'processing' || el.bolo.dataset.state === 'disabled') return;
    setBolo('listening');
    el.cont.dataset.v = 'rec';                      // Wispr Flow is typing into the box: the same red ring on Continue
    clearTimeout(listenTimer);
    listenTimer = setTimeout(() => {
      if (el.cont.dataset.v === 'rec') el.cont.dataset.v = '';
      if (el.bolo.dataset.state === 'listening') setBolo('idle');
    }, 1000);
  }

  // ---------- the question: fade out, swap, fade in ----------
  let qSeq = 0;
  async function setQuestion(text) {
    const seq = ++qSeq;
    if (el.agent.textContent === text) return;
    await anim(el.agent, { opacity: [1, 0] }, { duration: 0.15, ease: 'easeIn' });
    if (seq !== qSeq) return;
    el.agent.textContent = text;
    el.agent.classList.toggle('long', text.length > 90 && text.length <= 160);
    el.agent.classList.toggle('xlong', text.length > 160);
    await anim(el.agent, { opacity: [0, 1], y: [8, 0] }, { duration: 0.2, ease: 'easeOut' });
  }
  // keep the sticky question's height in a CSS variable, so scrolled-to blocks land below it
  if (window.ResizeObserver) {
    new ResizeObserver(() => document.documentElement.style.setProperty('--qh', el.q.offsetHeight + 'px')).observe(el.q);
  }
  window.addEventListener('scroll', () => el.q.classList.toggle('stuck', window.scrollY > el.q.offsetTop + 4), { passive: true });

  let sessionId = null;
  let last = null;            // last server reply (for replay)
  let busy = false;
  let message = '';
  let countedFor = null;
  const player = new Audio();
  const played = new Set();      // "state|url": a clip never plays twice in the same state
  // Debug: every media event, so a stray or repeated clip shows up in the console (?debug=1).
  for (const ev of ['play', 'pause', 'ended', 'error']) {
    player.addEventListener(ev, () => dlog('audio', ev, player.currentSrc.split('/').pop(),
      ev === 'error' && player.error ? 'code ' + player.error.code : ''));
  }
  // A 0.1 s silent WAV, played inside the first tap so later clips are allowed to play (Safari/iOS).
  const SILENT = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';

  // ---------- voice out ----------
  let voices = [];
  const loadVoices = () => { voices = window.speechSynthesis ? speechSynthesis.getVoices() : []; };
  loadVoices();
  if (window.speechSynthesis) speechSynthesis.onvoiceschanged = loadVoices;
  const voiceFor = (code) => voices.find((v) => v.lang.replace('_', '-').toLowerCase().startsWith(code.toLowerCase()));
  const hindiVoice = () => voiceFor('hi');

  // One voice at a time. Every new utterance (a reply, a status line, a replay) takes the next number; anything
  // older is cancelled and, if it has not started yet, never starts. So Sarvam and the browser voice never overlap.
  let speechGen = 0;
  function stopSpeaking() {
    speechGen += 1;
    clearTimeout(statusSayTimer);
    if (window.speechSynthesis) speechSynthesis.cancel();
    player.pause();
    return speechGen;
  }

  function utter(text, voice, bcp, gen = speechGen) {
    return new Promise((resolve) => {
      if (gen !== speechGen) { resolve(); return; }            // a newer utterance has started: stay quiet
      speechSynthesis.cancel();
      dlog('browser voice', bcp, voice ? voice.name : '(default)', JSON.stringify(text));
      const u = new SpeechSynthesisUtterance(text);
      if (voice) u.voice = voice;
      u.lang = bcp;
      u.rate = 0.95;
      // Some browsers never fire onend: cap the wait by text length.
      const guard = setTimeout(resolve, 1500 + text.length * 90);
      u.onend = u.onerror = () => { clearTimeout(guard); resolve(); };
      speechSynthesis.speak(u);
    });
  }

  // Resolves true when the clip played to the end (or was cut off on purpose), false if it could
  // not play at all, so the caller can fall back to the browser voice instead of staying silent.
  function playClip(url, gen = speechGen) {
    return new Promise((resolve) => {
      if (gen !== speechGen) { resolve(true); return; }
      let begun = false;
      const finish = (ok) => { player.onended = player.onerror = player.onpause = player.onplaying = null; resolve(ok); };
      player.onplaying = () => { begun = true; };
      player.onended = () => finish(true);
      player.onpause = () => finish(begun);
      player.onerror = () => finish(false);
      player.src = url;
      player.play().catch((e) => { dlog('audio play() rejected', e.name); finish(false); });
    });
  }

  // Returns which voice actually spoke: "recorded", "sarvam", "browser" or "none".
  async function speak(reply, { force = false } = {}) {
    const gen = stopSpeaking();
    // one play per server turn: a line repeated in a NEW turn is spoken again (it was silent before)
    const key = (reply.turn_no ?? reply.state) + '|' + (reply.agent_audio_url || reply.agent_text);
    if (!force && played.has(key)) { dlog('skip repeat', key); return 'none'; }
    played.add(key);
    show(el.speaking, true);
    // Browser voices can read "?" aloud as "question mark": speak a danda instead.
    const clean = (s) => s.replace(/\s*[?？]+/g, '।').replace(/।\s*।/g, '।');
    try {
      const clip = reply.agent_audio_b64 ? 'data:audio/mpeg;base64,' + reply.agent_audio_b64 : reply.agent_audio_url;
      if (clip && await playClip(clip, gen)) { dlog('voice', reply.audio_source || 'recorded'); return reply.audio_source || 'recorded'; }
      if (gen !== speechGen) return 'none';                    // replaced while the clip was failing: no second voice
      const bcp = VOICE_BCP[reply.voice_lang] || 'hi-IN';
      // the line's own language voice; Marathi (Devanagari) can fall back to a Hindi voice
      const own = window.speechSynthesis && (voiceFor(bcp.slice(0, 2)) || (['hi-IN', 'mr-IN'].includes(bcp) && hindiVoice()));
      if (own) { dlog('voice', 'browser'); await utter(clean(reply.speak_text), own, own.lang || bcp, gen); return 'browser'; }
      // No voice for this language: an English voice may read only a Latin-script line. Hindi, Marathi or
      // Gujarati read by an English voice comes out as noise, so the line stays on screen, silent.
      const latin = !/[^\u0000-ɏ -⁯₹]/.test(reply.speak_text || reply.agent_text);
      if (window.speechSynthesis && voices.length && latin) { dlog('voice', 'browser'); await utter(clean(reply.speak_text || reply.agent_text), null, 'en-IN', gen); return 'browser'; }
      dlog('no voice for', bcp, '- line shown, not spoken');
      await sleep(Math.min(3500, 600 + reply.agent_text.length * 30));       // no voice at all: reading time
      return 'none';
    } finally {
      show(el.speaking, false);
    }
  }

  // ---------- status and errors ----------
  // One line at a time, directly under the question, in the session language, and spoken: the worker may not read
  // (status_lines.py; GET /status-voice gives each line and its clip, if any).
  let statusVoice = { lang: null, lines: {} };
  let statusSayTimer = null;
  async function loadStatusVoice() {
    if (statusVoice.lang === lang) return;
    statusVoice = { lang, lines: {} };
    try {
      const d = await (await fetch('/status-voice?lang=' + encodeURIComponent(lang))).json();
      if (statusVoice.lang === lang && d && d.lines) statusVoice.lines = d.lines;
    } catch { /* offline: the UI strings are shown, not spoken */ }
  }
  const statusText = (kind, fallback) => (statusVoice.lines[kind] || {}).text || fallback;
  // Speak a status line, never over the agent's own voice. A clip when the server has one, else the browser voice.
  async function sayStatus(text, kind) {
    if (!text || !started) return;
    if (!el.speaking.classList.contains('hidden') || (window.speechSynthesis && speechSynthesis.speaking)) return;
    window.__statusSaid = { kind, text };                    // read by the browser check
    const gen = ++speechGen;                                 // a reply that arrives now cancels this line
    const clip = kind && (statusVoice.lines[kind] || {}).url;
    if (clip && await playClip(clip, gen)) return;
    if (gen !== speechGen) return;
    const bcp = VOICE_BCP[lang] || 'hi-IN';
    const own = window.speechSynthesis && (voiceFor(bcp.slice(0, 2)) || (['hi-IN', 'mr-IN'].includes(bcp) && hindiVoice()));
    if (own) await utter(text, own, own.lang || bcp, gen);
  }
  function setStatus(text, kind) {
    clearTimeout(statusSayTimer);
    el.status.textContent = text || '';
    el.status.dataset.kind = kind || '';
    show(el.status, !!text);
    if (text) { el.error.textContent = ''; show(el.error, false); }       // never two at once
  }
  // "Ek minute, main dekh raha hoon." at once on screen; said aloud only if the reply is slow (a rules reply comes
  // in well under a second, and its own voice follows)
  function setThinking() {
    setStatus(statusText('thinking', t('thinking')), 'thinking');
    statusSayTimer = setTimeout(() => { if (busy && el.status.dataset.kind === 'thinking') sayStatus(el.status.textContent, 'thinking'); }, 1500);
  }
  function clearError() { el.error.textContent = ''; show(el.error, false); }
  // Never JSON: the server's own message, or a status line ("Aapki awaaz nahi aayi. Phir se boliye.") by kind.
  function showError(text, { inLog = false, kind = null } = {}) {
    const heard = t('err_heard');
    const line = kind ? statusText(kind, text || heard) : (text && text !== heard ? heard + ' ' + text : statusText('again', heard));
    setStatus('');
    el.error.textContent = line;
    el.error.dataset.kind = kind || 'again';
    show(el.error, true);
    sayStatus(line, kind || (text && text !== heard ? null : 'again'));
    anim(el.error, { opacity: [0, 1] }, { duration: 0.2 });
    anim(el.bolo, { x: [0, -6, 6, -3, 0] }, { duration: 0.3, ease: 'easeOut' });
    if (el.bolo.dataset.state !== 'disabled') setBolo('idle');
    if (inLog) bubble(line, 'agent');
  }

  const TEXT_LABEL = { agent: 'Text: Agent', agentic: 'Text: Agentic', llm: 'Text: LLM', rules: 'Text: Rules' };
  const VOICE_LABEL = { recorded: 'Voice: Recorded', sarvam: 'Voice: Sarvam', browser: 'Voice: Browser', none: 'Voice: off' };
  const INPUT_LABEL = { typed: 'Wispr Flow / typed', voice: 'Spoken · Sarvam Saaras', scripted: 'Scripted demo' };
  const sourceLabel = (s) => (s === 'wispr_flow' ? t('via_flow') : s === 'microphone' ? t('via_mic') : INPUT_LABEL[s] || 'Typed');

  // "manager kal dega": one tap puts the promised date in the phone's own calendar (an .ics file from the server)
  function showCalendar(cal) {
    show($('cal-add'), !!cal);
    if (!cal) return;
    $('cal-add').href = cal.url;
    $('cal-date').textContent = new Date(cal.date + 'T00:00:00').toLocaleDateString(VOICE_BCP[lang] || 'hi-IN', { day: 'numeric', month: 'short' });
  }

  // Small grey chips under the agent's line: the section of law the line names. Only ones the server marked as cited.
  function chips(after, citations) {
    $('q-cites').replaceChildren();
    show($('q-cites'), false);
    const named = (citations || []).filter((c) => c.cited && /^https:\/\/indiacode\.gov\.in\//.test(c.source_url));
    if (!named.length) return;
    const li = document.createElement('li');
    li.className = 'cites';
    li.setAttribute('role', 'note');
    for (const c of named) {
      const a = document.createElement('a');
      a.href = c.source_url;
      a.target = '_blank';
      a.rel = 'noopener';
      a.className = 'cite';
      a.title = c.title;
      a.textContent = `${c.act} §${c.section}`;
      li.append(a);
    }
    $('q-cites').append(...[...li.children].map((a) => a.cloneNode(true)));      // and under the line on top, in view
    show($('q-cites'), true);
    after.after(li);
    el.log.scrollTop = el.log.scrollHeight;
  }

  // Small grey provenance line under a bubble: where this line came from.
  function badge(li, text) {
    const b = document.createElement('li');
    b.setAttribute('role', 'note');
    b.className = 'prov ' + (li.classList.contains('worker') ? 'right' : 'left');
    b.textContent = text;
    li.after(b);
    el.log.scrollTop = el.log.scrollHeight;
    return b;
  }

  function bubble(text, who, tag) {
    const empty = el.log.querySelector('.empty');
    if (empty) empty.remove();
    const li = document.createElement('li');
    li.className = 'msg ' + (who === 'agent' ? 'agent' : 'worker');
    li.textContent = text;
    if (tag) {
      const s = document.createElement('span');
      s.className = 'tag';
      s.textContent = tag;
      li.append(s);
    }
    el.log.append(li);
    el.log.scrollTop = el.log.scrollHeight;            // the latest line stays in view
    anim(li, { opacity: [0, 1], y: [6, 0] }, { duration: 0.2, ease: 'easeOut' });
    return li;
  }

  // While a reply is awaited: the worker's words already in the log, then a small agent status line
  // ("soch raha hoon…"). handle() re-adds the worker bubble with its fact tag, so the preview goes first.
  function thinking(text) {
    const empty = el.log.querySelector('.empty');
    if (empty) empty.remove();
    const said = document.createElement('li');
    said.className = 'msg worker pending';
    said.textContent = text;
    const li = document.createElement('li');
    li.className = 'msg agent pending thinking';
    li.setAttribute('role', 'status');
    li.textContent = t('thinking');
    el.log.append(said, li);
    el.log.scrollTop = el.log.scrollHeight;
    return { remove() { said.remove(); li.remove(); } };
  }

  function showFact(parsed) {
    const box = parsed && document.querySelector(`.fact[data-field="${parsed.field}"]`);
    if (!box) return;
    box.classList.add('on');
    box.querySelector('b').textContent = (parsed.field === 'days' ? parsed.value : inr(parsed.value)) + (parsed.assumed ? '?' : '');
  }

  // A monthly or full-week wage: the days and rate chips (and the edit fields) say months / monthly wage
  // or weeks / weekly wage, never "Days 1 · Daily ₹10,000".
  function setWageUnit(plan) {
    const unit = plan && plan.unit;
    const keys = unit === 'month' ? ['f_months', 'f_monthly'] : unit === 'week' ? ['f_weeks', 'f_weekly'] : ['f_days', 'f_rate'];
    [['days', keys[0]], ['rate', keys[1]]].forEach(([field, key]) => {
      document.querySelectorAll(`.fact[data-field="${field}"] span, .edit-field input[data-field="${field}"]`).forEach((n) => {
        const label = n.tagName === 'INPUT' ? n.closest('label').querySelector('span') : n;
        if (label && t(key)) { label.dataset.i18n = key; label.textContent = t(key); }
      });
    });
  }

  function showFacts(facts) {      // the LLM can hear several facts in one sentence
    if (!facts) return;
    clearFacts();
    for (const [field, value] of Object.entries(facts)) showFact({ field, value });
  }

  function showNotes(notes) {     // context the agent kept: hospital, loan, years...
    const list = $('notes');
    list.replaceChildren();
    for (const n of notes || []) {
      const li = document.createElement('li');
      li.textContent = n;
      list.append(li);
    }
    show($('notes-wrap'), !!(notes && notes.length));
  }

  function clearFacts() {
    document.querySelectorAll('.fact').forEach((box) => {
      box.classList.remove('on');
      box.querySelector('b').textContent = '—';
    });
  }

  function factTag(parsed) {
    if (!parsed) return null;
    return (parsed.field === 'days' ? `${parsed.value} din` : inr(parsed.value)) + (parsed.assumed ? ' (maana)' : '');
  }

  // Inline icons for the calculation lines (constant markup, no user text).
  const SVG = (body, color = '#1a1a1a', w = 2) =>
    `<svg viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
  const ICONS = {
    calendar: SVG('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>'),
    clock: SVG('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'),
    minus: SVG('<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>'),
    rupee: SVG('<path d="M6 3h12M6 8h12M9 3c4 0 6 2 6 5s-2 5-6 5H6l8 8"/>'),
    wallet: SVG('<path d="M3 7h15a3 3 0 0 1 3 3v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/><path d="M3 7l12-4v4"/><circle cx="16.5" cy="14" r="1.2"/>'),
    check: SVG('<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>', '#034f46', 2.4),
  };
  const DOT = SVG('<circle cx="12" cy="12" r="3"/>');

  // the amount to claim: label above, the line with the amount bold and larger (built from text, never HTML)
  function renderClaim(box, claim) {
    show(box, !!claim);
    if (!claim) return;
    box.querySelector('.claim-label').textContent = claim.label;
    const line = box.querySelector('.claim-line');
    const b = document.createElement('b');
    b.className = 'claim-amount';
    b.textContent = claim.amount;
    line.replaceChildren(claim.before, b, claim.after);
  }
  // the WhatsApp preview: the one *bold* line (the amount owed) drawn as the same highlighted bar
  function renderPreview(pre, text) {
    pre.replaceChildren();
    for (const [i, raw] of text.split('\n').entries()) {
      const m = raw.match(/^\*(.+)\*$/);
      if (m) { const s = document.createElement('span'); s.className = 'claim-bar claim-inline'; s.textContent = m[1]; pre.append(s); }
      else pre.append(raw + (i < text.split('\n').length - 1 ? '\n' : ''));
    }
  }
  function renderCase(c) {
    el.calc.replaceChildren();
    renderClaim($('claim-bar'), c.claim);
    $('share').href = '/help?lang=' + encodeURIComponent(lang);
    const out = $('outstanding');
    out.classList.toggle('zero', c.outstanding <= 0);
    for (const line of c.breakdown) {
      const row = document.createElement('div');
      row.className = 'row' + (line.total ? ' total' : '');
      row.insertAdjacentHTML('afterbegin', ICONS[line.icon] || DOT);
      const dt = document.createElement('dt');
      dt.textContent = line.label;
      if (line.math && line.math !== 'minus') {
        const s = document.createElement('small');
        s.textContent = line.math;
        dt.append(s);
      }
      const dd = document.createElement('dd');
      dd.textContent = line.amount;
      row.append(dt, dd);
      el.calc.append(row);
    }
    // the work period the worker gave, a line per month, the payments and the sum (bill_dates.py, as text)
    for (const text of c.bill_dates || []) {
      const row = document.createElement('div');
      row.className = 'row bill-date';
      row.insertAdjacentHTML('afterbegin', ICONS.calendar);
      const dt = document.createElement('dt');
      dt.textContent = text;
      row.append(dt, document.createElement('dd'));
      el.calc.append(row);
    }
    show(el.nodue, c.outstanding <= 0);
    const key = sessionId + '|' + c.outstanding + '|' + c.breakdown.map((l) => l.amount).join(',');
    const entering = el.result.classList.contains('hidden');
    show(el.result, true);
    if (entering) anim(el.result, { opacity: [0, 1], y: [24, 0], scale: [0.96, 1] }, SPRING);
    if (key !== countedFor) { countedFor = key; countUp(out, Math.max(0, c.outstanding)); }
    else out.textContent = inr(Math.max(0, c.outstanding));
  }

  const when = (iso) => new Date(iso).toLocaleString(lang === 'mr' ? 'mr-IN' : 'en-IN',
    { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });

  function renderAudit(d) {
    if (!d.case_hash_short) return;
    show($('audit'), true);
    $('hash').textContent = d.case_hash_short;
    $('hash').title = d.case_hash;
    $('share').href = '/help?lang=' + encodeURIComponent(lang);
    if (d.sent_at) {
      const line = t('sent') + ': ' + when(d.sent_at);
      $('sent-at').textContent = '✓ ' + line;
      show($('sent-at'), true);
      showToast(line);
    }
    if (d.commitment_date) { $('reminder').textContent = '⏰ ' + t('reminder') + ': ' + d.commitment_date; show($('reminder'), true); }
    if (d.escalation_draft) showDraft(d.escalation_draft);
    if (d.ladder) renderLadder(d.ladder);                     // Part 4: "what if the contractor refuses?"
  }

  function showToast(text) {
    $('toast-text').textContent = text;
    if (!el.toast.classList.contains('hidden')) return;
    show(el.toast, true);
    document.body.classList.add('has-toast');
    anim(el.toast, { opacity: [0, 1], y: [24, 0] }, SPRING);
  }

  // Fix 8: open the saved case's 24-hour follow-up now (demo): the next start asks "what did the contractor say?"
  $('followup-demo').addEventListener('click', () => {
    try {
      if (sessionId) localStorage.setItem('ps_last_case', JSON.stringify({ session_id: sessionId, at: Date.now() }));
      localStorage.setItem('ps_followup_demo', '1');
    } catch { /* storage blocked */ }
    location.href = '/';
  });

  // The ladder card and the draft live inside the result card, which stays hidden until a wage is worked out. Stage Two
  // or an advance draft before that (escalate.py, emergency.draft) is moved just below it, so the worker sees it.
  function outsideResult(id) {
    const n = $(id);
    if (el.result.classList.contains('hidden') && el.result.contains(n)) { el.result.after(n); n.classList.add('card', 'outside'); }
  }
  function showDraft(text, title) {
    outsideResult('draft-wrap');
    const head = $('draft-wrap').querySelector('h3');
    if (!head.dataset.complaint) head.dataset.complaint = head.textContent;
    head.textContent = title || head.dataset.complaint;         // the advance request has its own heading
    $('draft').textContent = text;
    const wrap = $('draft-wrap');
    if (wrap.classList.contains('hidden')) { show(wrap, true); anim(wrap, { opacity: [0, 1], y: [8, 0] }, { duration: 0.2 }); }
  }

  // ?debug=1: the formula Python used when it proposed a derived number, and a chip when it asked
  // to clarify a range or a conflict. The visible proof that the agent computes, not the LLM.
  function derivedNote(after, d) {
    let at = after;
    if (d.derivation && d.derivation.formula) {
      const f = document.createElement('li');
      f.className = 'derive';
      f.textContent = d.derivation.formula + (d.derivation.slot === 'days' ? ' days' : '') +
        (d.derivation.assumption ? ' · assumes ' + d.derivation.assumption : '');
      at.after(f);
      at = f;
    }
    if (d.clarify === 'range' || d.clarify === 'conflict') {
      const c = document.createElement('li');
      c.className = 'derive-chip';
      c.textContent = 'clarify: ' + d.clarify;
      at.after(c);
    }
    el.log.scrollTop = el.log.scrollHeight;
  }

  function renderDebug(d) {
    if (!debug) return;
    show($('debug'), true);
    $('debug').textContent = 'node_path: ' + (d.node_path || []).join(' → ') + '\npolicy: ' + d.policy_source +
      ' · action: ' + (d.action || '-') + ' · lang: ' + d.language + ' · voice: ' + d.voice_lang +
      (d.llm_error ? ' · llm_error: ' + d.llm_error : '') + (d.case_hash ? '\nsha256: ' + d.case_hash : '');
  }

  // ---------- server ----------
  async function postJSON(url, body) {
    // keepalive: the request still completes if a blocked popup sends this tab on to WhatsApp
    const resp = await fetch(url, { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    let data = {};
    try { data = await resp.json(); } catch { /* an HTML or empty error page: never shown */ }
    if (!data || typeof data !== 'object') data = {};
    if (!resp.ok && typeof data.error !== 'string') data.error = t('err_server');
    return data;
  }
  // the chosen language goes with the first request only; a later change goes through /language
  const post = (body) => postJSON('/turn', { ...body, session_id: sessionId, mode: scripted ? 'scripted' : '',
    ...(!sessionId && langChosen ? { language: lang } : {}) });

  async function handle(data, saidText) {
    setStatus('');                                  // the reply replaces the status line
    if (data.error) { showError(data.error, { inLog: true }); return false; }
    clearError();
    sessionId = data.session_id;
    if (saidText !== undefined) badge(bubble(saidText, 'worker', factTag(data.parsed)), sourceLabel(data.input_source));
    showSourceSummary(data);
    if (data.state === 'ASK_DAYS' && saidText !== undefined && last && last.state === 'CONFIRM') clearFacts();
    setWageUnit(data.wage_plan);
    if (data.facts) showFacts(data.facts); else showFact(data.parsed);
    if (data.parsed && data.parsed.assumed) showFact(data.parsed);
    showNotes(data.context_notes);
    if (data.language && data.language !== lang) { lang = data.language; applyLang(); }   // the server holds it
    if (data.prior_case) {
      const chip = $('followup-chip');
      chip.textContent = t('followup') + ': ' + inr(data.prior_case.outstanding) + ' · ' + (data.prior_case.case_hash_short || '') +
        (data.prior_case.commitment_date ? ' · ⏰ ' + data.prior_case.commitment_date : '');
      show(chip, true);
    }
    if (data.deleted) {
      show($('audit'), false); show($('draft-wrap'), false); show(el.result, false); show($('followup-chip'), false);
      try { localStorage.removeItem('ps_last_case'); } catch { /* storage blocked */ }
    }

    last = data;
    setQuestion(data.agent_text);
    const prov = badge(bubble(data.agent_text, 'agent'), TEXT_LABEL[data.text_source] || 'Text: Rules');
    chips(prov, data.citations);
    showCalendar(data.calendar);
    if (data.ladder) renderPack(data.ladder);                 // said "aagey" / "ab bhi nahi hua" / "NGO se baat karni hai"
    if (data.options) optionButtons(prov, data.options);
    if (data.advance_draft) showDraft(data.advance_draft, data.advance_draft_title);   // the WhatsApp request to the manager      // the two-strike menu, or "Hisaab poora karein" after Stage Two
    if (debug) derivedNote(prov, data);
    dlog('reply', data.state, data.text_source, data.audio_source, JSON.stringify(data.agent_text));
    show(el.replay, true);
    show(el.assist, !!data.needs_assistance && !data.case_data);
    setStatus('');
    if (data.case_data) renderCase(data.case_data);
    show($('edit-open'), !!data.case_data && !data.deleted);
    renderAudit(data);
    renderDebug(data);
    if (data.case_hash_short) {
      try { localStorage.setItem('ps_last_case', JSON.stringify({ session_id: data.session_id, at: Date.now() })); } catch { /* storage blocked */ }
    }
    if (data.followup_draft) showDraft(data.followup_draft);   // still unpaid after the follow-up: the draft

    if (data.state === 'ASK_SEND' && data.case_data) showActions(data);
    const finished = data.done;
    const preview = data.state === 'SHOW_PREVIEW' && data.case_data && data.case_data.payment_request;
    if (finished || preview) { show(el.form, false); setBolo('disabled'); } else setBolo('idle');
    if (finished) show(el.again, true);
    if (data.edit_open) openEdit(data.facts);
    else if (!finished && !preview && voiceMode) el.answer.focus({ preventScroll: true });   // the Wispr Flow board takes the Fn dictation
    else if (!finished && !preview && !scripted) el.answer.focus({ preventScroll: true });   // Wispr Flow types into the focused field

    const spokenNote = $('spoken-note');
    if (spokenNote) spokenNote.classList.add('hidden');
    const spoken = speak(data).then((voice) => {
      // a mentor watching, not listening, sees that the reply was said aloud (and by which voice)
      if (spokenNote && voice !== 'none') {
        spokenNote.textContent = (['hi', 'mr'].includes(lang) ? 'यह जवाब सुनाया गया' : 'This reply was spoken') +
          ' · ' + (voice === 'sarvam' ? 'Sarvam' : voice === 'browser' ? 'browser voice' : 'recorded');
        spokenNote.classList.remove('hidden');
      }
      askAgainIfQuiet(data);
      // never silent without a reason: a voice-off turn says why, in the badge and the debug log
      const why = voice === 'none' ? ((data.voice && data.voice.note) || 'no voice in this browser') : '';
      if (why) dlog('voice_off', why);
      prov.textContent += ' · ' + VOICE_LABEL[voice] + (why ? ' (' + why + ')' : '');
    });
    if (preview) {
      // SHOW_PREVIEW: the message springs in first, the Send button after it.
      message = data.case_data.payment_request;
      el.preview.textContent = message;
      if (el.previewWrap.classList.contains('hidden')) {
        show(el.previewWrap, true);
        anim(el.previewWrap, { opacity: [0, 1], y: [24, 0], scale: [0.96, 1] }, SPRING);
      }
      el.previewWrap.scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth', block: 'start' });
      await sleep(1200);
      if (el.send.classList.contains('hidden') && !last.sent_at) {
        show(el.send, true);
        anim(el.send, { opacity: [0, 1], y: [8, 0] }, { duration: 0.2, ease: 'easeOut' });
      }
    }
    await spoken;
    return true;
  }

  let queued = false;
  async function submit(text, source) {
    if (!text) { showError(t('err_empty'), { kind: 'no_input' }); el.answer.focus(); return; }
    if (busy) { queued = true; setThinking(); return; }   // sent when the current reply arrives
    busy = true;
    el.cont.disabled = true;
    setBolo('processing');
    stopSpeaking();
    clearError();
    setThinking();
    const pending = thinking(text);
    try {
      const data = await post({ text, ...(source ? { input_source: source } : {}) });
      pending.remove();
      // Clear only what was sent: anything dictated meanwhile stays in the box.
      if (!data.error && el.answer.value.trim() === text) el.answer.value = '';
      busy = false;
      el.cont.disabled = false;
      const handled = handle(data, data.error ? undefined : text);
      if (queued) { queued = false; const next = el.answer.value.trim(); if (next) await submit(next, 'wispr_flow'); }
      await handled;
    } catch {
      pending.remove();
      failFlash(el.cont);
      showError(t('err_server'), { inLog: true, kind: 'server' });
    } finally {
      busy = false;
      el.cont.disabled = false;
      if (el.bolo.dataset.state === 'processing') setBolo('idle');
    }
  }

  // ---------- push to talk: tap, speak, tap again or stay quiet for 2 seconds ----------
  const desktop = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches;   // no on-screen keyboard
  const QUIET_MS = 2000;       // silence after speech that ends the answer
  const NO_SPEECH_MS = 10000;  // nothing said at all: stop, send nothing, and say the question again
  const IDLE_MS = 10000;       // no tap this long after the question ends: say it once more
  const MAX_MS = 28000;        // Sarvam takes at most 30 seconds
  let opening = false;         // the permission prompt is up
  let stopRecording = () => {};

  function micHelp(key) {      // one line and the link to /?mode=text: the only way to a keyboard
    $('mic-help-text').textContent = t(key);
    $('mic-help').dataset.key = key;
    show($('mic-help'), true);
  }

  let idleTimer = null;
  function askAgainIfQuiet(turn) {           // one gentle repeat per question; a worker who cannot read has only the voice
    clearTimeout(idleTimer);
    if (!voiceMode || !last || last.done || last.case_data) return;
    idleTimer = setTimeout(() => {
      if (last === turn && !recorder && !busy && !opening && !el.answer.value && !document.hidden) speak(last, { force: true });
    }, IDLE_MS);
  }

  async function record() {
    clearTimeout(idleTimer);
    if (busy || opening) return;
    stopSpeaking();
    clearError();
    show($('mic-help'), false);
    opening = true;
    setBolo('processing');       // the microphone can take a second to open: show that the tap worked
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (e) { dlog('mic', e && e.name); setBolo('idle'); micHelp('mic_blocked'); return; } finally { opening = false; }
    const type = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4'].find((m) => MediaRecorder.isTypeSupported(m));
    const rec = new MediaRecorder(stream, { ...(type ? { mimeType: type } : {}), audioBitsPerSecond: 32000 });
    const chunks = [];
    const begun = performance.now();
    let heard = false;         // has the worker said anything yet?
    let lastLoud = begun;
    let byTap = false;
    rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    // silence detection: louder than the room's own noise counts as speech
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === 'suspended') ctx.resume().catch(() => {});
    const meter = ctx.createAnalyser();
    meter.fftSize = 2048;
    ctx.createMediaStreamSource(stream).connect(meter);
    const wave = new Float32Array(meter.fftSize);
    let floor = 0.01;
    const tick = setInterval(() => {
      meter.getFloatTimeDomainData(wave);
      const level = Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length);
      const now = performance.now();
      if (level > Math.max(0.012, floor * 2.5)) { heard = true; lastLoud = now; }
      else floor = floor * 0.95 + level * 0.05;
      if (heard && now - lastLoud > QUIET_MS) stopRecording('quiet');
      else if (!heard && now - begun > NO_SPEECH_MS) stopRecording('nothing');
      else if (now - begun > MAX_MS) stopRecording('limit');
    }, 100);
    rec.onstop = () => {
      clearInterval(tick);
      stream.getTracks().forEach((track) => track.stop());
      ctx.close().catch(() => {});
      recorder = null;
      applyLang();
      const seconds = (performance.now() - begun) / 1000;
      dlog('recorded', seconds.toFixed(1) + 's', 'heard', heard, 'tap', byTap);
      const clip = new Blob(chunks, { type: rec.mimeType || 'audio/webm' });
      if ((!heard && !byTap) || clip.size < 500) {         // silence is never sent: the worker hears the question again
        showError(t('err_heard'), { kind: 'no_input' });
        if (last) setTimeout(() => speak(last, { force: true }), 2600);   // the status line first, then the question
        return;
      }
      sendVoice(clip, seconds);
    };
    stopRecording = (why = 'tap') => {
      if (rec.state === 'inactive' || performance.now() - begun < 500) return;    // a second tap too soon is not a stop
      byTap = why === 'tap';
      window.__pttStop = why;                                  // read by the browser check
      rec.stop();
    };
    recorder = rec;
    rec.start(250);
    setBolo('recording');
    applyLang();
  }

  async function sendVoice(blob, seconds) {
    busy = true;
    setBolo('processing');
    setThinking();
    const pending = thinking('…');
    const body = new FormData();
    body.append('audio', blob, 'answer');
    body.append('session_id', sessionId || '');
    body.append('language', lang);
    body.append('seconds', seconds.toFixed(1));
    body.append('input_source', 'microphone');
    let data;
    try {
      data = await (await fetch('/voice', { method: 'POST', body })).json();
    } catch { data = { error: t('err_server'), upload_failed: true }; }
    pending.remove();
    busy = false;
    setStatus('');
    if (data.upload_failed) { failFlash(el.bolo); showError(t('err_server'), { kind: 'no_input' }); return; }
    if (data.voice_error === 'off') { setBolo('idle'); micHelp('voice_off'); return; }
    if (data.error) { if (data.voice_error) showError(t('err_heard'), { kind: 'again' }); else showError(data.error); return; }
    await handle(data, data.transcript || '…');
  }

  // ---------- scripted demo: fills the box as Wispr Flow would, presses Continue ----------
  async function runScript() {
    for (const line of SCRIPT) {
      await sleep(900);
      el.answer.focus({ preventScroll: true });
      for (let i = 1; i <= line.length; i++) {           // text "appears" like dictation
        el.answer.value = line.slice(0, i);
        listening();
        await sleep(18);
      }
      await sleep(1100);
      await anim(el.cont, { scale: [1, 0.97, 1] }, { duration: 0.12 });
      await submit(el.answer.value.trim());
      if (last && (last.state === 'SHOW_PREVIEW' || last.done)) break;   // stop cleanly: never type past the end
    }
    dlog('script finished at', last && last.state);
  }

  // ---------- wiring ----------
  async function start() {
    started = true;
    applyLang();
    // Unlock the audio element inside this tap, so later clips may play without one.
    player.src = SILENT;
    player.play().then(() => { if (player.src === SILENT) player.pause(); }).catch(() => {});
    // Unlock speech on this tap (browsers need a user gesture before talking).
    if (window.speechSynthesis) speechSynthesis.speak(new SpeechSynthesisUtterance(''));
    show(el.form, true);
    anim(el.form, { opacity: [0, 1], y: [8, 0] }, { duration: 0.2, ease: 'easeOut' });
    show($('wispr-hint'), false);   // the answer box carries the Wispr Flow label from here on
    setBolo('processing');
    loadStatusVoice();
    setStatus('Shuru ho raha hai…');
    try {
      let prior = null;
      try { prior = scripted ? null : JSON.parse(localStorage.getItem('ps_last_case') || 'null'); } catch { /* storage blocked */ }
      // Fix 8: "Simulate 24h Follow-Up (Demo)" set this flag; the saved case's follow-up opens now
      let demo = false;
      try { demo = localStorage.getItem('ps_followup_demo') === '1'; localStorage.removeItem('ps_followup_demo'); } catch { /* storage blocked */ }
      const ok = await handle(await post(prior ? { prior_session: prior.session_id, demo_followup: demo } : {}));
      if (ok && scripted) runScript();
      if (!ok) { started = false; applyLang(); }
    } catch {
      started = false;
      applyLang();
      showError(t('err_server'), { kind: 'server' });
    }
  }

  el.bolo.addEventListener('click', () => {
    anim(el.bolo, { scale: [1, 0.97, 1] }, { duration: 0.12 });
    if (!recorder) vflash(el.bolo);
    if (!started) { start(); return; }
    if (el.bolo.dataset.state === 'disabled') return;
    if (voiceMode) { if (recorder) stopRecording(); else record(); return; }
    el.answer.focus({ preventScroll: true });
    el.form.scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth', block: 'nearest' });
  });

  el.form.addEventListener('submit', (e) => { e.preventDefault(); vflash(el.cont); submit(el.answer.value.trim(), scripted ? undefined : 'wispr_flow'); });
  el.answer.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); vflash(el.cont); submit(el.answer.value.trim(), scripted ? undefined : 'wispr_flow'); }
  });
  el.answer.addEventListener('input', () => { if (el.answer.value) { stopSpeaking(); listening(); } });
  el.replay.addEventListener('click', () => last && speak(last, { force: true }));

  async function markSent() {
    try {
      const data = await postJSON('/mark-sent', { session_id: sessionId, mode: scripted ? 'scripted' : '' });
      if (data.error) { showError(data.error); return; }
      last = data;
      renderAudit(data);
      renderDebug(data);
      show(el.send, false);
      show(el.blocked, false);
      setQuestion(data.agent_text);
      const prov = badge(bubble(data.agent_text, 'agent'), TEXT_LABEL[data.text_source] || 'Text: Rules');
      show(el.again, true);
      speak(data).then((voice) => { prov.textContent += ' · ' + VOICE_LABEL[voice]; });
    } catch { /* WhatsApp already opened; the card stays as it was */ }
  }

  el.send.addEventListener('click', async () => {
    // Plain deep link, no WhatsApp API: the worker picks the contractor's chat and presses send.
    // Opened first, inside the tap, so the browser allows the new tab.
    const w = window.open('https://wa.me/?text=' + encodeURIComponent(message), '_blank');
    await anim(el.send, { scale: [1, 0.97, 1] }, { duration: 0.12 });
    if (!w) { show(el.blocked, true); anim(el.blocked, { opacity: [0, 1] }, { duration: 0.2 }); return; }
    try { w.opener = null; } catch { /* cross-origin already */ }
    anim(el.previewWrap, { opacity: [1, 0.6] }, { duration: 0.2 });
    markSent();
  });

  // Copy never fails silently: clipboard API, then the old execCommand, then select the text and say so.
  function copyFrom(pre, button, onDone) {
    const text = pre.textContent;
    const sel = () => { const r = document.createRange(); r.selectNodeContents(pre); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); };
    const ok = () => { button.textContent = t('copied'); if (onDone) onDone(); };
    const fallback = () => {
      sel();
      let done = false;
      try { done = document.execCommand('copy'); } catch { done = false; }
      if (done) ok(); else button.textContent = 'Text select ho gaya: lamba dabakar ya Ctrl+C se copy karein';
    };
    (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(ok, fallback);
  }

  $('copy-msg').addEventListener('click', () => copyFrom($('preview'), $('copy-msg'), markSent));

  el.again.addEventListener('click', () => location.reload());

  // ---------- the edit panel (Phase 65): change a number, Python recalculates ----------
  const editPanel = $('edit-panel');
  const editInputs = [...editPanel.querySelectorAll('input[data-field]')];
  function openEdit(facts) {
    for (const input of editInputs) {
      const v = facts && facts[input.dataset.field];
      input.value = v === null || v === undefined ? '' : String(v);
    }
    show($('edit-error'), false);
    show(editPanel, true);
    editPanel.scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth', block: 'start' });
    editInputs[0].focus({ preventScroll: true });     // Wispr Flow types into the focused field
  }
  $('edit-open').addEventListener('click', () => openEdit(last && (last.facts || last.case_data)));
  $('recalc').addEventListener('click', async () => {
    const body = { session_id: sessionId, mode: scripted ? 'scripted' : '' };
    for (const input of editInputs) body[input.dataset.field] = input.value.trim();
    const btn = $('recalc');
    btn.disabled = true;
    let data;
    try {
      data = await postJSON('/edit', body);
    } catch {
      data = { error: 'server' };
    } finally {
      btn.disabled = false;                 // ready again as soon as the server answered, not after the voice
    }
    if (data.error) {
      $('edit-error').textContent = data.error === 'server' ? t('err_server') : t('err_empty');
      show($('edit-error'), true);
      return;
    }
    show(editPanel, false);
    handle(data);
  });

  $('escalate').addEventListener('click', async () => {
    const errLine = $('escalate-error');
    show(errLine, false);
    try {
      const d = await postJSON('/escalate', { session_id: sessionId });
      if (d.escalation_draft) {
        showDraft(d.escalation_draft);
        $('draft-wrap').scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth', block: 'start' });
        return;
      }
      errLine.textContent = 'Draft nahi bana. ' + (d.error || 'Phir se dabaiye.');
    } catch {
      errLine.textContent = t('err_draft');
    }
    show(errLine, true);
  });
  $('copy-draft').addEventListener('click', () => copyFrom($('draft'), $('copy-draft')));
  // Delete goes through the agent: it asks "Pakka?" and deletes only after a spoken (dictated) yes.
  // Case delete: the browser's confirm dialog, then a hard delete of the saved row (POST /case/delete), then the start screen
  $('delete').addEventListener('click', async () => {
    if (!sessionId || !window.confirm(t('delete_confirm'))) return;
    let d;
    try { d = await postJSON('/case/delete', { session_id: sessionId }); } catch { d = { error: t('err_server') }; }
    if (d.error) { showError(d.error); return; }
    try { localStorage.removeItem('ps_last_case'); } catch { /* storage blocked */ }
    const done = $('delete-done');
    done.textContent = d.line || t('delete_done');
    show(done, true);
    window.__deleted = d;                                   // read by the browser check
    sayStatus(done.textContent, null);
    setTimeout(() => { window.location.href = '/' + (scripted ? '?mode=scripted' : ''); }, 2500);
  });

  // ---------- the language chooser: the first screen, and the header's Language link ----------
  document.querySelectorAll('.lang-pick').forEach((b) => b.addEventListener('click', async () => {
    lang = b.dataset.lang;
    langChosen = true;
    document.body.classList.remove('choosing');
    applyLang();
    if (!started) { start(); return; }            // the greeting is spoken only now, in this language
    const d = await postJSON('/language', { session_id: sessionId, language: lang });
    if (d.error) showError(d.error);
  }));
  $('lang-open').addEventListener('click', () => {
    stopSpeaking();
    document.body.classList.add('choosing');
    window.scrollTo({ top: 0 });
  });

  // ---------- the three actions: tick any, one button runs each on its own ----------
  const acts = { message: $('act-message'), complaint: $('act-complaint'), save: $('act-save') };
  function showActions(data) {
    const box = $('actions');
    if (box.classList.contains('hidden')) {
      Object.values(acts).forEach((c) => { c.checked = false; });
      $('act-status').textContent = '';
      show(box, true);
    }
    if (data.message_draft) { $('act-text').value = data.message_draft; renderPreview($('act-preview'), data.message_draft); }
    for (const a of data.actions_checked || []) if (acts[a]) acts[a].checked = true;   // ticked by voice
    show($('send'), false); show(el.previewWrap, false);
  }
  function statusLine(text, ok, link) {
    const li = document.createElement('li');
    li.textContent = text;
    if (!ok) li.className = 'fail';
    if (link) { const a = document.createElement('a'); a.href = link.href; a.textContent = ' · ' + link.text; li.append(a); }
    $('act-status').append(li);
  }
  // ---------- BUG 1: WhatsApp goes back to its chat list after Send, not to the chat. So the message is
  // copied first, and when the worker comes back to this tab a one-tap bar asks whether it was sent.
  let waTapAt = 0;
  let waMessage = '';
  function copyText(text) {
    const legacy = () => {
      const ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.append(ta); ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch { ok = false; }
      ta.remove();
      return ok;
    };
    window.__waCopied = text;                                  // read by the automated test
    return (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(() => true, legacy);
  }
  function showSentBar() {
    let bar = $('sent-bar');
    if (bar) return;
    bar = document.createElement('div');
    bar.id = 'sent-bar'; bar.className = 'sent-bar'; bar.setAttribute('role', 'status');
    const q = document.createElement('span'); q.textContent = t('sent_q');
    const yes = document.createElement('button'); yes.type = 'button'; yes.id = 'sent-yes'; yes.className = 'btn btn-primary'; yes.textContent = t('sent_yes');
    const no = document.createElement('button'); no.type = 'button'; no.id = 'sent-no'; no.className = 'btn btn-ghost'; no.textContent = t('sent_no');
    bar.append(q, yes, no);
    $('act-status').after(bar);
    yes.addEventListener('click', async () => {
      yes.disabled = true;
      let m;
      try { m = await postJSON('/mark-sent', { session_id: sessionId }); } catch { m = { error: t('err_server') }; }
      if (m.error || !m.sent_at) { yes.disabled = false; showError(m.error || t('err_server')); return; }
      const at = new Date(m.sent_at);
      const time = isNaN(at) ? m.sent_at : at.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      bar.replaceChildren(Object.assign(document.createElement('span'), {
        id: 'sent-marked', textContent: t('sent_marked').replace('{time}', time).replace('{ref}', m.case_ref || '') }));
      waTapAt = 0;
      if (last) renderAudit({ ...last, sent_at: m.sent_at });
    });
    no.addEventListener('click', () => {
      copyText(waMessage).then(() => showToast(t('wa_copied')));
      $('wa-fallback-text').textContent = waMessage;
      show($('wa-fallback'), true);
      bar.remove();
      waTapAt = Date.now();                                    // back again later: ask again
    });
  }
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && waTapAt && Date.now() - waTapAt < 5 * 60 * 1000) showSentBar();
  });

  $('do-it').addEventListener('click', async () => {
    const picked = Object.entries(acts).filter(([, c]) => c.checked).map(([a]) => a);
    const err = $('act-error');
    show(err, false);
    if (!picked.length) { err.textContent = t('act_none'); show(err, true); showError('', { kind: 'wrong' }); return; }
    // FIX A: the wa.me link is built here, from the message box, and opened on this same click: a popup
    // opened later (after a fetch) is blocked by browsers. The server still records the actions.
    const message = $('act-text').value.trim();
    const waUrl = picked.includes('message') && message && message.length <= 1500
      ? 'https://wa.me/?text=' + encodeURIComponent(message) : null;
    $('do-it').disabled = true;
    $('act-status').textContent = '';
    const pending = postJSON('/actions', { session_id: sessionId, actions: picked, message: $('act-text').value });
    let opened = null;
    if (waUrl) {
      waMessage = message;
      waTapAt = Date.now();
      copyText(message).then((ok) => { if (ok) showToast(t('wa_copied')); });
      const old = $('sent-bar'); if (old) old.remove();
      opened = window.open(waUrl, '_blank');
      window.__waPopup = { url: waUrl, opened: !!opened };      // read by the automated smoke test
      if (!opened) {
        // blocked: show the message to copy, then go to WhatsApp in this tab (same tick)
        $('wa-fallback-text').textContent = message;
        show($('wa-fallback'), true);
        window.location.href = waUrl;
      }
    }
    let d;
    try { d = await pending; } catch { d = { error: t('err_server') }; }
    $('do-it').disabled = false;
    if (d.error) { err.textContent = d.error; show(err, true); return; }
    for (const r of d.results) {
      if (r.action === 'message' && r.ok) {
        // not marked as sent here: only the worker's "Yes, sent" on the return bar marks it (BUG 1)
        if (opened) statusLine(t('wa_opened'), true);
        else statusLine(t('wa_blocked'), false);
      } else if (r.action === 'save' && r.ok) {
        statusLine(r.status, true, { href: '/cases', text: t('see_cases') });
      } else {
        statusLine(r.status, r.ok);
      }
    }
    if (d.escalation_draft) showDraft(d.escalation_draft);
    if (d.ladder) renderLadder(d.ladder);                     // Part 4: "what if the contractor refuses?"
    if (d.closing) { statusLine(d.closing, true); setQuestion(d.closing); }   // BUG 2: in the session language
    renderAudit({ ...last, ...d });
    if (d.case_hash_short) {
      try { localStorage.setItem('ps_last_case', JSON.stringify({ session_id: sessionId, at: Date.now() })); } catch { /* storage blocked */ }
    }
    show(el.again, true);
    show($('followup-demo'), !!(d.reference_id || d.case_hash_short));   // a saved case: the loop can be shown
  });

  // "This case was recorded via Wispr Flow." above the result card, from the server's count of each path
  function showSourceSummary(data) {
    const n = data.input_sources || {}, box = $('source-summary');
    if (!data.case_data || !(n.wispr_flow || n.microphone)) { show(box, false); return; }
    const how = n.wispr_flow && n.microphone ? t('both') : n.wispr_flow ? t('via_flow') : t('via_mic');
    box.textContent = t('summary').replace('{x}', how);
    show(box, true);
  }

  // ---------- Part 4: the escalation ladder (ladder.py). Text from the server goes in as text, never as HTML ----------
  function node(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function linkTo(href, text, cls, download) {
    const a = node('a', cls || 'ladder-link', text);
    a.href = href;
    if (download) a.setAttribute('download', '');
    else if (/^https?:/.test(href)) { a.target = '_blank'; a.rel = 'noopener'; }
    return a;
  }
  function contactCard(c, w) {
    const card = node('div', 'ladder-card');
    card.appendChild(node('b', null, c.name));
    if (c.address) card.appendChild(node('p', 'caption', c.address));
    const row = node('p', 'ladder-row');
    if (c.tel) row.appendChild(linkTo(c.tel, w.call + ' ' + c.phone, 'link-btn-solid ladder-call'));
    else row.appendChild(node('span', 'caption', c.phone));
    row.appendChild(linkTo(c.source_url, w.open, 'link-btn-solid ladder-link'));
    card.appendChild(row);
    return card;
  }
  function optionButtons(after, options) {
    const row = node('p', 'ladder-row');
    options.forEach((o) => {
      const b = node('button', 'btn btn-ghost', o.label);
      b.type = 'button';
      b.onclick = () => { row.remove(); submit(o.label); };
      row.appendChild(b);
    });
    (after && after.parentNode ? after.parentNode : $('ladder-pack')).insertBefore(row, after ? after.nextSibling : null);
  }
  // the case's stage (1, 2 or 3) above the ladder question: "Yeh case Stage 1 par hai…"; it only moves up
  function renderStage(info) {
    if (!info || !info.stage_line) return;
    const n = Math.min(3, Math.max(1, info.case_stage || info.stage || 1));
    const b = $('stage-badge');
    b.textContent = info.stage_badge || ('Stage ' + n);
    b.className = 'stage-badge stage-' + n;
    b.dataset.stage = String(n);
    $('stage-line').textContent = info.stage_line;
    show($('stage-row'), true);
  }
  function renderLadder(info) {
    renderStage(info);
    const w = info.words;
    $('ladder-q').textContent = w.q;
    $('ladder-next').textContent = w.next;
    $('ladder-next').onclick = () => askStage(2);
    show($('ladder-next'), (info.stage || 1) < 2);
    show($('ladder'), true);
  }
  async function askStage(stage) {
    let d;
    try { d = await postJSON('/ladder', { session_id: sessionId, stage }); } catch { d = { error: t('err_server') }; }
    if (d.error) { statusLine(d.error, false); return; }
    renderPack(d.ladder);
  }
  function renderPack(p) {
    outsideResult('ladder');
    renderStage(p);
    const w = p.words, box = $('ladder-pack');
    box.textContent = '';
    show($('ladder'), true);
    $('ladder-q').textContent = w.q;
    show($('ladder-next'), false);
    box.appendChild(node('h3', 'preview-title', p.stage === 2 ? w.s2_title : w.s3_title));
    if (p.note && p.note_first) box.appendChild(node('p', 'ladder-draft', p.note));     // "the contacts are below"
    if (p.stage === 3) {
      box.appendChild(node('p', 'ladder-draft', w.draft_header));
      box.appendChild(node('p', 'caption ladder-wrap', p.authority_shown || p.authority));
    }
    // the §17 due date and the §45 filing deadline, only when the worker's dates give them (bill_dates.py)
    [p.due, p.deadline].filter(Boolean).forEach((x) => box.appendChild(node('p', 'ladder-draft', x)));
    if (p.law && p.law.length) {
      const law = node('p', 'ladder-row');
      law.appendChild(node('span', 'caption', w.law + ': '));
      p.law.forEach((c) => law.appendChild(linkTo(c.source_url, c.act + ' §' + c.section, 'chip')));
      box.appendChild(law);
    }
    if (p.stage === 2) {
      [p.department, p.helpline, p.ngo].filter(Boolean).forEach((c) => box.appendChild(contactCard(c, w)));
      box.appendChild(node('p', null, w.send_line));
    }
    if (p.note && !p.note_first) box.appendChild(node('p', 'ladder-draft', p.note));   // the calculation is not finished yet
    // copy the complaint, and the government portal link (from resources_corpus.json): he sends it himself
    const copies = node('p', 'ladder-row');
    const copyBtn = (label, text, done) => {
      const b = node('button', 'btn btn-ghost', label);
      b.type = 'button';
      b.onclick = async () => {
        if (await copyText(text)) { showToast(done); return; }    // clipboard, then the old execCommand
        // no clipboard at all (as copyFrom does): show the text selected, to copy by hand
        const pre = node('pre', 'ladder-wrap caption', text);
        copies.after(pre);
        const r = document.createRange(); r.selectNodeContents(pre);
        const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
        b.textContent = 'Text select ho gaya: lamba dabakar ya Ctrl+C se copy karein';
      };
      return b;
    };
    if (p.complaint) copies.appendChild(copyBtn(w.copy_complaint, p.complaint, w.copied_complaint));
    if (p.portal && p.portal.url) {
      copies.appendChild(copyBtn(w.copy_portal, p.portal.url, w.copied_portal));
      copies.appendChild(linkTo(p.portal.url, p.portal.name, 'link-btn-solid ladder-link'));
    }
    if (copies.childNodes.length) box.appendChild(copies);
    if (p.unsaved) {                       // no saved case yet: the draft as text to copy, no files or calendar
      const pre = node('pre', 'ladder-wrap caption', p.complaint);
      box.appendChild(pre);
      box.scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }
    const docs = node('p', 'ladder-row');
    docs.appendChild(linkTo(p.pdf, (p.stage === 2 ? w.pdf : w.court_pdf), 'btn btn-ghost', true));
    box.appendChild(docs);
    const cal = node('div', 'ladder-card');
    cal.appendChild(node('b', null, p.calendar.ask));
    if (p.calendar.assumed) cal.appendChild(node('p', 'caption', p.calendar.assumed));
    cal.appendChild(linkTo(p.ics, w.yes_cal, 'btn btn-teal', true));
    box.appendChild(cal);
    if (p.stage === 2) {
      const still = node('button', 'btn btn-primary', w.still);
      still.type = 'button';
      still.onclick = () => askStage(3);
      box.appendChild(still);
    }
    box.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  applyLang();
  if (scripted) show(el.chip, true);
  if (textMode) { el.chip.textContent = 'Text mode'; show(el.chip, true); }

  // Tell a judge up front when the server runs without keys (rules + recorded voice).
  fetch('/health').then((r) => r.json()).then((h) => {
    dlog('health', JSON.stringify(h));
    if (voiceMode && !(h.stt_providers || []).length) micHelp('voice_off');    // no speech-to-text here: say so at once
    if (h.mode === 'keyless' && !scripted) {
      el.keyless.textContent = t('keyless');
      el.keyless.title = 'LLM aur Sarvam voice ke liye server par ' + h.missing.join(' aur ') + ' set kijiye.';
      show(el.keyless, true);
    }
  }).catch(() => {});

  // The page's first entrance: one spring, the same guard as everything else.
  anim(document.querySelector('main'), { opacity: [0, 1], y: [24, 0] }, SPRING);
})();
