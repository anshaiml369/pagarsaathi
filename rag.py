"""Legal citations: find the sections of law a worker's question is about, and let a reply cite one only if it is real.

The corpus (legal_corpus.json) is cut from the official act PDFs on India Code by scripts/build_legal_corpus.py.
The index is TF-IDF (scikit-learn): offline, free, built once and cached in rag_index.pkl. RAG.md has the details.

Who may write what:
  - retrieve() ranks sections. Repealed acts are in the corpus but are not returned unless asked for, so a worker is
    never told that the 1936, 1948 or 1970 act is today's law.
  - SAYS holds one checked plain-language sentence per section, in each language. Only these sentences name a section
    number, and only when retrieval returned that section.
  - check() reads every finished reply, whoever wrote it. A section or act it names that was not retrieved is removed.
"""
import hashlib
import json
import logging
import os
import pickle
import re
import threading

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(BASE, "legal_corpus.json")
RESOURCES = os.path.join(BASE, "resources_corpus.json")      # labour offices, helplines, NGOs (Part 4), same index
LEGAL_QA = os.path.join(BASE, "legal_corpus_qa.json")         # hand-curated worker questions, each answered by one section
INDEX = os.getenv("RAG_INDEX_PATH") or os.path.join(BASE, "rag_index.pkl")
BUILD = "3"                  # raise it when the way text is indexed changes
MIN_SCORE = 0.08             # below this nothing in the corpus is about the question
COW = "Code on Wages 2019"
_lock, _cache = threading.Lock(), {}
log = logging.getLogger("rag")

# What the worker says -> the words the statute uses. The acts are in English and TF-IDF matches words, so a Hindi,
# Marathi, Gujarati or Hinglish question is searched with the English legal words for its subject.
SIGNALS = (
    ("minimum", r"minimum (?:wage|pay)|nyuntam|न्यूनतम|किमान (?:वेतन|मजुरी)|લઘુત્તમ",
     "payment of minimum rate of wages no employer shall pay less than the minimum rate notified"),
    ("overtime", r"over ?time|ओवरटाइम|ओव्हरटाइम|ઓવરટાઇમ|ઓવરટાઈમ",
     "wages for overtime work twice the normal rate of wages normal working day"),
    ("deduction", r"deduct|\bcut\b|katauti|\bkaa?t(?:a|e|i|o|ta|te|na|ne|ega|enge|oge|kar|oti)?\b|withh(?:e|o)ld|\bfine\b|\bkeep (?:my|our|the) (?:wages|pay|money)|"
                  r"advance|एडवांस|अडवांस|कटौती|काट|कपात|ॲडव्हान्स|अॅडव्हान्स|कापू|कापल|એડવાન્સ|કપાત|કાપ",
     "deductions which may be made from wages authorised recovery of advances"),
    ("proof", r"\bproof\b|\bprove\b|saboot|sabut|सबूत|पुरावा|પુરાવ", "burden of proof dues have been paid shall be on the employer"),
    ("complaint", r"complain|shikayat|शिकायत|तक्रार|ફરિયાદ|labou?r (?:office|court)",
     "claims under code and procedure application filed authority claim"),
    ("unpaid", r"unpaid|not (?:been )?paid|(?:did ?n.t|did not|has ?n.t|never|won.t|not) (?:pay|paid|give|given)|nahi (?:mil|di|de)|nahin (?:mil|di|de)|"
               r"baa?ki|owe|नहीं (?:मिल|दि|दे)|बाकी|बाक़ी|मिळाल[ेाीं]* नाही|दिल[ेाीं]* नाही|નથી (?:મળ|આપ)|મળ્યા નથી|બાકી",
     "time limit for payment of wages employer shall pay wages before expiry"),
)
_SIGNALS = tuple((name, re.compile(rx, re.I), words) for name, rx, words in SIGNALS)


def signals(text):
    """The wage-dispute subjects in a message: ["overtime", ...], empty when there is none."""
    return [name for name, rx, _ in _SIGNALS if rx.search(text or "")]


# ---------- the index ----------

def _load_corpus():
    """The law sections, the resources, then the curated questions; every entry tagged "law", "resource" or "legal_qa"."""
    with open(CORPUS, "rb") as f:
        raw = f.read()
    law = [{**s, "category": "law"} for s in json.loads(raw)]
    res = []
    if os.path.exists(RESOURCES):
        with open(RESOURCES, "rb") as f:
            more = f.read()
        raw += more
        res = [{**r, "kind": r["category"], "category": "resource", "act": None, "section": None}
               for r in json.loads(more)["entries"]]
    qa = []
    if os.path.exists(LEGAL_QA):
        with open(LEGAL_QA, "rb") as f:
            more = f.read()
        raw += more
        # indexed on the worker's words (question + keywords); the answer restates the cited section
        qa = [{**q, "category": "legal_qa", "status": "in_force", "text": f"{q['keywords']} {q['answer']}"}
              for q in json.loads(more)["entries"]]
    return law + res + qa, hashlib.sha256(raw).hexdigest()


def index():
    """{sections, vectorizer, matrix}. Built from the corpus once; the file is reused while the corpus, the indexing
    code and the scikit-learn version are the same, and rebuilt when any of them changes."""
    with _lock:
        if _cache:
            return _cache
        import sklearn
        from sklearn.feature_extraction.text import TfidfVectorizer
        sections, digest = _load_corpus()
        key = f"{BUILD}|{sklearn.__version__}|{digest}"
        try:
            with open(INDEX, "rb") as f:
                saved = pickle.load(f)
            if saved["key"] == key:
                _cache.update(saved)
                return _cache
        except (OSError, EOFError, KeyError, pickle.UnpicklingError, AttributeError, ImportError, TypeError, ValueError):
            pass                                        # no file, or one another version wrote: build it
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        matrix = vec.fit_transform([f"{s.get('question') or s['title']}. " * 3 + s["text"] + " " + " ".join(s.get("district") or [])
                                    for s in sections])     # the heading (or the curated question) counts most
        _cache.update(key=key, sections=sections, vectorizer=vec, matrix=matrix)
        try:
            tmp = f"{INDEX}.{os.getpid()}.part"
            with open(tmp, "wb") as f:
                pickle.dump(dict(_cache), f)
            os.replace(tmp, INDEX)
        except OSError as e:                            # a read-only disk: the index still works from memory
            log.warning("rag index not cached: %s", type(e).__name__)
        return _cache


def warm():
    """Build or load the index in the background at startup, so no worker waits for it."""
    threading.Thread(target=lambda: _safe(index), daemon=True).start()


def _safe(fn, *a, default=None):
    """The law is an extra: if the index cannot be used, the conversation goes on without citations."""
    try:
        return fn(*a)
    except Exception as e:  # noqa: BLE001
        log.warning("rag unavailable: %s", type(e).__name__)
        return default


_HELP_WORDS = "labour commissioner office complaint wage claim helpline NGO legal aid union unpaid wages"
_WHERE = re.compile(r"\b(?:kahan|kahaan|kidhar|kisse|kis se|where|who can help|help ?line|madad|union|ngo)\b|कहाँ|कहां|किससे|मदद|कुठे|ક્યાં", re.I)


def retrieve(query, k=3, include_repealed=False, kinds=("law",)):
    """The k entries closest to the query, best first. By default only law sections ({act, section, title, text,
    source_url, status, score, category: "law"}); kinds=("law", "resource") also returns labour offices, helplines and
    NGOs from resources_corpus.json (category "resource", kind department / helpline / ngo / legal_aid);
    kinds=("legal_qa",) returns the curated question-and-answer entries. A single kind may be given as a string."""
    if isinstance(kinds, str):
        kinds = (kinds,)
    ix = index()
    words = " ".join([query or "", *(w for name, _, w in _SIGNALS if name in signals(query))])
    if "resource" in kinds and (_WHERE.search(query or "") or "complaint" in signals(query)):
        words += " " + _HELP_WORDS          # "kahan complain karun": where to go, not only what the law says
    scores = (ix["matrix"] @ ix["vectorizer"].transform([words]).T).toarray().ravel()
    out = []
    for i in scores.argsort(kind="stable")[::-1]:
        s = ix["sections"][i]
        if scores[i] < MIN_SCORE or len(out) == k:
            break
        if s.get("category", "law") in kinds and (include_repealed or s["status"] == "in_force"):
            out.append({**s, "score": round(float(scores[i]), 3)})
    return out





def resource(rid):
    """One entry of resources_corpus.json by its id, or None."""
    import json
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources_corpus.json"), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    return next((e for e in (data["entries"] if isinstance(data, dict) else data) if e.get("id") == rid), None)


def resources(query, district=None, k=3):
    """For a complaint: {"law": [...], "department": [...], "helpline": [...], "ngo": [...]} from the one index. Offices
    in the worker's district come first when a district is known; every entry carries its source_url."""
    ix = index()
    q = " ".join([query or "", _HELP_WORDS, district or ""])
    found = retrieve(q, k=len(ix["sections"]), kinds=("resource",))
    near = (lambda r: any((district or "").lower() in d.lower() or d.lower() in (district or "").lower()
                          for d in r.get("district") or []) if district else False)
    out = {"law": retrieve(query or "unpaid wages complaint", k=2)}
    for kind in ("department", "helpline", "ngo", "legal_aid"):
        of_kind = [r for r in found if r["kind"] == kind]
        out[kind] = (sorted(of_kind, key=lambda r: not near(r)))[:k]
    return out


def for_message(text):
    """The top 3 for a message with a wage-dispute signal; [] for any other message (no search is made)."""
    return _safe(retrieve, text, default=[]) if signals(text) else []


# ---------- the one sentence a reply may say about a section ----------

# Each sentence was written from the section's own text (legal_corpus.json), not by a model at run time.
# "hi-roman" is the Roman Hindi on screen before Hindi is chosen. {s} is filled with the retrieved section number.
SAYS = {
    (COW, "5"): {
        "en-mix": "Under Section {s} of the Code on Wages 2019, no employer may pay less than the minimum wage the government has fixed.",
        "hi-roman": "Code on Wages 2019, Section {s} ke tahat, koi maalik sarkar ki tay ki hui nyuntam mazdoori se kam nahi de sakta.",
        "hi": "मज़दूरी संहिता 2019, धारा {s} के तहत, कोई मालिक सरकार की तय की हुई न्यूनतम मज़दूरी से कम नहीं दे सकता।",
        "mr": "वेतन संहिता 2019, कलम {s} नुसार, कोणताही मालक सरकारने ठरवलेल्या किमान वेतनापेक्षा कमी देऊ शकत नाही.",
        "gu": "વેતન સંહિતા 2019, કલમ {s} મુજબ, કોઈ માલિક સરકારે નક્કી કરેલા લઘુત્તમ વેતનથી ઓછું આપી શકે નહીં."},
    (COW, "14"): {
        "en-mix": "Under Section {s} of the Code on Wages 2019, overtime is generally paid at twice the normal rate or more.",
        "hi-roman": "Code on Wages 2019, Section {s} ke tahat, overtime aam taur par normal rate ka kam se kam dugna milta hai.",
        "hi": "मज़दूरी संहिता 2019, धारा {s} के तहत, ओवरटाइम आम तौर पर सामान्य रेट का कम से कम दुगना मिलता है।",
        "mr": "वेतन संहिता 2019, कलम {s} नुसार, ओव्हरटाइम सहसा नेहमीच्या दराच्या किमान दुप्पट मिळतो.",
        "gu": "વેતન સંહિતા 2019, કલમ {s} મુજબ, ઓવરટાઇમ સામાન્ય રીતે સામાન્ય દરથી ઓછામાં ઓછો બમણો મળે છે."},
    (COW, "18"): {
        "en-mix": "Under Section {s} of the Code on Wages 2019, an employer may cut wages only for reasons the law allows, such as an "
                  "advance you already took, and the cuts may not be more than half the wages of one pay period.",
        "hi-roman": "Code on Wages 2019, Section {s} ke tahat, maalik sirf kanoon mein di gayi wajah se paise kaat sakta hai, jaise "
                    "pehle liya advance, aur ek baar ki mazdoori mein se aadhe se zyada nahi.",
        "hi": "मज़दूरी संहिता 2019, धारा {s} के तहत, मालिक सिर्फ़ क़ानून में दी गई वजह से पैसे काट सकता है, जैसे पहले लिया एडवांस, "
              "और एक बार की मज़दूरी में से आधे से ज़्यादा नहीं।",
        "mr": "वेतन संहिता 2019, कलम {s} नुसार, मालक फक्त कायद्याने दिलेल्या कारणासाठी पैसे कापू शकतो, जसे आधी घेतलेला ॲडव्हान्स, "
              "आणि एका वेळच्या मजुरीतून अर्ध्यापेक्षा जास्त नाही.",
        "gu": "વેતન સંહિતા 2019, કલમ {s} મુજબ, માલિક ફક્ત કાયદામાં આપેલા કારણસર પૈસા કાપી શકે છે, જેમ કે પહેલાં લીધેલો એડવાન્સ, "
              "અને એક વખતની મજૂરીમાંથી અડધાથી વધુ નહીં."},
    (COW, "17"): {
        "en-mix": "Under Section {s} of the Code on Wages 2019, daily wages are due at the end of the shift, weekly wages on the last "
                  "working day of the week, and monthly wages before the seventh day of the next month.",
        "hi-roman": "Code on Wages 2019, Section {s} ke tahat, roz ki mazdoori shift khatam hote hi, hafte ki mazdoori hafte ke aakhri "
                    "kaam ke din, aur mahine ki mazdoori agle mahine ki saat tareekh se pehle milni chahiye.",
        "hi": "मज़दूरी संहिता 2019, धारा {s} के तहत, रोज़ की मज़दूरी शिफ़्ट ख़त्म होते ही, हफ़्ते की मज़दूरी हफ़्ते के आख़िरी काम के दिन, "
              "और महीने की मज़दूरी अगले महीने की सात तारीख़ से पहले मिलनी चाहिए।",
        "mr": "वेतन संहिता 2019, कलम {s} नुसार, रोजची मजुरी शिफ्ट संपताच, आठवड्याची मजुरी आठवड्याच्या शेवटच्या कामाच्या दिवशी, "
              "आणि महिन्याची मजुरी पुढच्या महिन्याच्या सात तारखेच्या आधी मिळाली पाहिजे.",
        "gu": "વેતન સંહિતા 2019, કલમ {s} મુજબ, રોજની મજૂરી શિફ્ટ પૂરી થતાં જ, અઠવાડિયાની મજૂરી અઠવાડિયાના છેલ્લા કામના દિવસે, "
              "અને મહિનાની મજૂરી પછીના મહિનાની સાત તારીખ પહેલાં મળવી જોઈએ."},
    (COW, "45"): {
        "en-mix": "Under Section {s} of the Code on Wages 2019, you can file a claim for unpaid wages within three years.",
        "hi-roman": "Code on Wages 2019, Section {s} ke tahat, aap baaki mazdoori ka daava teen saal ke andar kar sakte hain.",
        "hi": "मज़दूरी संहिता 2019, धारा {s} के तहत, आप बाकी मज़दूरी का दावा तीन साल के अंदर कर सकते हैं।",
        "mr": "वेतन संहिता 2019, कलम {s} नुसार, तुम्ही थकलेल्या मजुरीचा दावा तीन वर्षांच्या आत करू शकता.",
        "gu": "વેતન સંહિતા 2019, કલમ {s} મુજબ, તમે બાકી મજૂરીનો દાવો ત્રણ વર્ષની અંદર કરી શકો છો."},
    (COW, "59"): {
        "en-mix": "Under Section {s} of the Code on Wages 2019, once you file a claim, the employer has to prove that you were paid.",
        "hi-roman": "Code on Wages 2019, Section {s} ke tahat, aapke daava karne par maalik ko saabit karna hota hai ki usne paise diye.",
        "hi": "मज़दूरी संहिता 2019, धारा {s} के तहत, आपके दावा करने पर मालिक को साबित करना होता है कि उसने पैसे दिए।",
        "mr": "वेतन संहिता 2019, कलम {s} नुसार, तुम्ही दावा केल्यावर मालकाला सिद्ध करावे लागते की त्याने पैसे दिले.",
        "gu": "વેતન સંહિતા 2019, કલમ {s} મુજબ, તમે દાવો કરો ત્યારે માલિકે સાબિત કરવું પડે કે તેણે પૈસા આપ્યા."},
}
# a checked answer's subject (worker_help.TOPICS) -> the search that finds its section
TOPIC_QUERY = {"minimum": "minimum wage", "overtime": "overtime", "deduction": "deduct", "complaint": "complaint", "proof": "proof",
               "payday": "time limit for payment of wages"}


def sentence(topic, lang):
    """The cited sentence for a checked answer's subject: its best retrieved section that has one, else None."""
    for hit in _safe(retrieve, TOPIC_QUERY.get(topic, ""), default=[]) or []:
        words = SAYS.get((hit["act"], hit["section"]))
        if words:
            return words.get(lang, words["en-mix"]).format(s=hit["section"])
    return None


# ---------- the check on every finished reply ----------

_DIGITS = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")
_NUM = r"(\d{1,3}(?:-?[A-Z]{1,2})?\b(?:\s?\(\w{1,3}\))*)"
_SECTION = re.compile(rf"(?:\bsections?|\bsec\b\.?|\bs\.|§|\bdhaa?ra|\bkalam|धारा|कलम|કલમ|ધારા)\s*(?:no\.?|number|नंबर|क्रमांक)?\s*{_NUM}"
                      r"(?:\s*(?:,|and|or|aur|ya|और|या|व|आणि|અને)\s*(\d{1,3}[A-Z]{0,2})\b(?=\s*(?:of\b|ke\b|ka\b|के|का|नुसार|મુજબ|,|\.|।|$)))?", re.I)
# any named statute: "... Act 1948", "... Code, 2019", "अधिनियम", "संहिता", "सहिंता", "કાયદો, 1948"
_STATUTE = re.compile(r"(?i:\bcode on (?:wages|social security)\b(?:,?\s*\d{4})?)|"
                      r"\b(?:[A-Z][\w&()-]*\s+(?:(?:of|on|and|the|for)\s+)?){1,8}(?:Act|Code|Rules)\b(?:,?\s*(?:of\s+)?\d{4})?|"
                      r"[ऀ-ॿ઀-૿]+\s+(?:(?:अधिनियम|संहिता|સંહિતા|અધિનિયમ)(?:\s*,?\s*(?:\d{4}|[०-९૦-૯]{4}))?|(?:क़ानून|कानून|कायदा|કાયદો)\s*,?\s*(?:\d{4}|[०-९૦-૯]{4}))|"
                      r"(?i:\b(?:wages?|labou?r|abolition\)|factories|bonus|gratuity)\s+act\b)")
_NAMES = {COW: ("code on wages", "मज़दूरी संहिता", "मजदूरी संहिता", "वेतन संहिता", "વેતન સંહિતા"),
          "Occupational Safety, Health and Working Conditions Code 2020": (
              "osh code", "occupational safety", "सुरक्षा संहिता", "સુરક્ષા સંહિતા")}


def _act_of(mention):
    low = mention.lower()
    return next((act for act, names in _NAMES.items() if any(n in low for n in names)), None)


def mentions(text):
    """(sections, acts) a reply names: {"14"}, {"Code on Wages 2019" or the unknown name as written}."""
    secs = set()
    for m in _SECTION.finditer((text or "").translate(_DIGITS)):
        secs |= {re.match(r"\d+(?:-?[A-Z]{1,2}\b)?", g, re.I).group().replace("-", "").upper() for g in m.groups() if g}
    return secs, {_act_of(m.group()) or m.group().strip() for m in _STATUTE.finditer(text or "")}


def _sentences(text):
    return [s for s in re.split(r"(?<=[.!?।])\s+", (text or "").strip()) if s]


def _checked(reply):
    """Sections named by SAYS sentences that are in this reply word for word: {(act, section)}."""
    return {key for key, words in SAYS.items() for w in words.values() if w.format(s=key[1]) in (reply or "")}


def check(reply, found):
    """(safe reply, cited keys, removed sentences). A sentence that names a section or an act is kept only if every
    one it names was retrieved, with the section belonging to that act. A named section needs its act named too."""
    ok = {(c["act"], c["section"]) for c in found}
    keep, cited, removed = [], set(), []
    for s in _sentences(reply):
        secs, acts = mentions(s)
        if not secs and not acts:
            keep.append(s)
            continue
        pairs = {(a, n) for a in acts for n in secs}
        if secs and acts and pairs <= ok and len(pairs) == 1:
            keep.append(s)
            cited |= pairs
        else:
            removed.append(s)
    return " ".join(keep), cited, removed


def ground(found, *replies):
    """For one finished turn. `found` is what for_message() returned for it; `replies` the shown and the spoken line.
    Returns ([safe replies], citations, removed): citations are the retrieved sections without their text, and
    `cited` is true on the one the reply really names."""
    found = list(found or [])
    for key in set().union(*(_checked(r) for r in replies)) if replies else ():
        # a checked line chosen by its subject ("can he pay me so little?" -> minimum wage) brings its own search
        if key not in {(c["act"], c["section"]) for c in found}:
            topic = next((t for t, q in TOPIC_QUERY.items() if any((h["act"], h["section"]) == key for h in (_safe(retrieve, q, default=[]) or []))), None)
            hit = next((h for h in _safe(retrieve, TOPIC_QUERY[topic], default=[]) if (h["act"], h["section"]) == key), None) if topic else None
            if hit:
                found = ([hit] + found)[:3]
    out, cited, removed = [], set(), []
    for r in replies:
        text, c, bad = check(r, found)
        out.append(text)
        cited |= c
        removed += bad
    return out, [{"act": c["act"], "section": c["section"], "title": c["title"], "source_url": c["source_url"],
                  "score": c["score"], "cited": (c["act"], c["section"]) in cited} for c in found], removed


def for_case(session):
    """The citations sealed with a case: the time limit for paying wages when money is owed, then every section a
    reply named during the conversation. Without the search score, which is not a fact about the case."""
    out = []
    owing = (session.get("case") or {}).get("outstanding") and session.get("intent", "wage_dispute") == "wage_dispute"
    for c in ([owed()] if owing else []) + list(session.get("cited_so_far") or []):
        if c and not any((c["act"], c["section"]) == (o["act"], o["section"]) for o in out):
            out.append({k: c[k] for k in ("act", "section", "title", "source_url")})
    return out


def owed():
    """The section behind a result with money still owed: when wages must be paid. Shown as a chip on the result."""
    hit = next((h for h in _safe(retrieve, "unpaid", default=[]) or [] if (h["act"], h["section"]) == (COW, "17")), None)
    return hit and {**{k: hit[k] for k in ("act", "section", "title", "source_url", "score")}, "cited": True}
