"""The CA / union view (/compliance): a demo of the checking side of PagarSaathi.

The sign-in is for the demo only: its password is in the README. So the page must never show a worker's case to whoever
signs in. It lists two kinds of case: samples made here, and cases saved in this same browser (the owner cookie), as
/cases does. A real service would need real accounts and the worker's consent for each case it shares."""
import hashlib
import hmac
import secrets

import audit
import conversation
import database
import drafts
import rag

EMAIL, PASSWORD, COOKIE = "ca@example.com", "demo1234", "ps_ca"
_KEY = secrets.token_bytes(32)              # new at every start: a restart signs everyone out
SAMPLES = "sample-cases"                    # the owner value of the samples; no browser token looks like this
STATEMENT = ("This is the worker-confirmed record. Under Section 55(3) of the Occupational Safety, Health and Working Conditions Code "
             "2020, the principal employer must pay contract labour when the contractor does not; that part of the Code covers "
             "places with 50 or more contract workers. The record puts the worker's claim in a form that can be checked. It is not "
             "proof by itself.")
_SAMPLE_TALKS = (
    ("hi", ("इस हफ़्ते मैंने 6 दिन काम किया।", "हफ़्ते का ₹5000 मिलता है।", "7 घंटे ओवरटाइम किया, ₹500 घंटा।",
            "₹3000 एडवांस लिया था, और कुछ नहीं मिला।", "हाँ"), ("save", "message", "complaint")),
    ("en-mix", ("I get ₹20,000 a month. I worked the full month.", "12 hours of overtime in all, ₹100 an hour", "no advance", "I received ₹15,000", "Yes"),
     ("save", "message")),
    ("mr", ("सहा दिवस काम केलं", "रोज 700", "500 ॲडव्हान्स", "3000 मिळाले", "हो"), ("save",)),
)


def check(email, password):
    return hmac.compare_digest((email or "").strip().lower().encode(), EMAIL.encode()) & \
        hmac.compare_digest((password or "").encode(), PASSWORD.encode())


def token():
    return hmac.new(_KEY, b"ca-demo", hashlib.sha256).hexdigest()


def signed_in(cookie):
    return hmac.compare_digest((cookie or "").encode(), token().encode())


def make_samples(wage_basis):
    """Three invented conversations through the real rules path, sealed like any case. Made once."""
    if database.list_cases(SAMPLES):
        return
    for n, (lang, lines, actions) in enumerate(_SAMPLE_TALKS, 1):
        s = conversation.new_session()
        s["id"] = f"sample-{n}"
        s["language"], s["language_locked"], s["hi_script"] = lang, True, "deva"
        conversation.opening(s)
        for line in lines:
            reply = conversation.step(s, line, conversation.local_extract)
            if s["turns"] and lang == "hi":
                s["last_agent_text"] = reply["speak_text"]              # Hindi is shown in Devanagari, as in the app
        if not s["case"]:
            raise RuntimeError(f"sample {n} did not finish")            # never a half-made sample
        s["case"].update(wage_basis(s))
        s["case_citations"] = rag.for_case(s)
        text, digest = audit.seal(s, "fallback")
        database.save_case(s["id"], s["case"], text, digest, lang)
        database.claim_case(s["id"], SAMPLES)
        database.set_reference(s["id"], f"SAMPLE-{n}")
        database.record_actions(s["id"], list(actions), drafts.whatsapp_message(s["case"], lang, digest) if "message" in actions else None)


def cases(owner):
    """[(row, is_sample)], this browser's cases first."""
    return [(r, False) for r in database.list_cases(owner)] + [(r, True) for r in database.list_cases(SAMPLES)]


def case(ref, owner):
    return database.get_by_reference(ref, owner) or database.get_by_reference(ref, SAMPLES)
