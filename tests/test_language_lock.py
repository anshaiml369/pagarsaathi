"""The language lock: every agent line of a full session is in the chosen language's script.

Scans the turns, the three action status lines, the WhatsApp message, the complaint draft and the
case pages, for hi, en, mr and gu. Fails if more than 5% of a line's letters are in another script
(product names, digits, the case hash and the case reference are allowed)."""
import re

import pytest

import agent
import agent_llm
import lock
from scripts.live_e2e import CASES
from tests.agent_script import ScriptedModel, say

SESSIONS = {"hi": CASES["mirror-hindi"]["lines"], "en-mix": CASES["en"]["lines"],
            "mr": CASES["mr"]["lines"], "gu": CASES["gu"]["lines"]}


@pytest.fixture()
def cl(monkeypatch):
    import app as A
    monkeypatch.setattr(A, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    return A.app.test_client()


def page_lines(html):
    body = re.sub(r"<(script|style|head)\b.*?</\1>", " ", html, flags=re.S)
    return [t.strip() for t in re.sub(r"<[^>]+>", "\n", body).split("\n") if t.strip()]


def full_session(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, out = r["session_id"], [r]
    for text in lines:
        out.append(cl.post("/turn", json={"session_id": sid, "text": text}).get_json())
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save", "message", "complaint"]}).get_json()
    shown = [("turn", x["agent_text"]) for x in out] + [("status", x["status"]) for x in d["results"]]
    shown += [("message", line) for line in d["message"].split("\n")]
    shown += [("draft", line) for line in d["escalation_draft"].split("\n")]
    shown += [("cases", t) for t in page_lines(cl.get("/cases").get_data(as_text=True))]
    # the case page's transcript repeats the worker's own words; only PagarSaathi's lines are scanned
    case = page_lines(cl.get(f"/case/{d['reference_id']}").get_data(as_text=True))
    worker = set(lines)
    shown += [("case", t) for t in case if t not in worker]
    return out, d, shown


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_every_agent_line_is_in_the_chosen_language(cl, lang):
    out, d, shown = full_session(cl, lang, SESSIONS[lang])
    assert d["results"] and all(r["ok"] for r in d["results"])
    bad = [(k, round(lock.foreign_share(t, lang), 2), t) for k, t in shown if lock.violates(t, lang)]
    assert not bad, bad
    assert all(r["language"] == lang for r in out)


def test_hindi_chosen_roman_typed_stays_devanagari_with_one_roman_notice(cl):
    lines = ["meri pagar poori nahi mili", "kuch 5-6 mahine, hafte mein 5 din", "pata nahi", "pata nahi", "haan", "roz 700",
             "advance nahi mila", "90300 mile", "haan"]
    _, d, shown = full_session(cl, "hi", lines)
    assert not [t for _, t in shown if lock.violates(t, "hi")]
    out = [cl]  # noqa: F841 - the notices are read from the turns below
    r = cl.post("/turn", json={"language": "hi"}).get_json()
    notices = []
    for text in lines:
        r = cl.post("/turn", json={"session_id": r["session_id"], "text": text}).get_json()
        notices.append(r["language_notice"])
        assert r["language_notice"] is None or r["language_notice"] not in r["agent_text"]   # never spoken
    shown_notices = [n for n in notices if n]
    assert len(shown_notices) == 1 and shown_notices[0].startswith("(Aap Roman mein likh rahe hain")


def test_a_reply_that_breaks_the_lock_twice_becomes_the_template_line(monkeypatch):
    import app as A
    mixed = "आपने कुल कितने हफ़्ते काम किया था?"            # Hindi, while Gujarati was chosen
    model = ScriptedModel([[[say(mixed)], [say(mixed)]]])
    monkeypatch.setenv("PAGARSAATHI_AGENT", "on")
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    monkeypatch.setattr(agent_llm, "providers", lambda: [("https://scripted.invalid", "k", "m")])
    monkeypatch.setattr(agent_llm, "decide", lambda *a, **k: None)
    monkeypatch.setattr(agent, "_provider_chat", lambda deadline: model)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    monkeypatch.setattr(A, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    cl = A.app.test_client()
    sid = cl.post("/turn", json={"language": "gu"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "મેં છ દિવસ કામ કર્યું."}).get_json()
    assert model.calls == 2                                # rejected once, re-prompted once
    assert any("reply only in Gujarati" in str(s) for s in model.seen)
    assert r["agent_text"] == lock.template_line("gu") and r["speak_text"] == lock.template_line("gu")
    assert mixed not in r["agent_text"]


def test_ui_strings_of_the_four_languages_are_complete_and_locked():
    js = open("static/app.js", encoding="utf-8").read()
    keys = {}
    for lang in ("hi", "mr", "gu", "en"):
        block = re.search(r"\n    %s: \{(.*?)\n    \w+: \{" % lang, js, re.S).group(1)
        extra = re.search(r"Object\.assign\(UI\.%s, \{(.*?)\}\);" % lang, js, re.S).group(1)
        pairs = re.findall(r"(\w+): (?:'((?:[^'\\]|\\.)*)'|\"([^\"]*)\")", block + extra)
        keys[lang] = {k: (a or b) for k, a, b in pairs}
        code = "en-mix" if lang == "en" else lang
        # {time} / {ref} are placeholders filled in by code, not words the worker reads
        bad = {k: v for k, v in keys[lang].items()
               if v and lock.violates(re.sub(r"<[^>]+>|\{\w+\}", " ", v), code)}
        assert not bad, (lang, bad)
    assert set(keys["hi"]) == set(keys["mr"]) == set(keys["gu"]) == set(keys["en"])
    assert keys["en"]["helpline"] == "India Labourline (toll-free)"


def _agent_client(monkeypatch, model):
    import app as A
    monkeypatch.setenv("PAGARSAATHI_AGENT", "on")
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    monkeypatch.setattr(agent_llm, "providers", lambda: [("https://scripted.invalid", "k", "m")])
    monkeypatch.setattr(agent_llm, "decide", lambda *a, **k: None)
    monkeypatch.setattr(agent, "_provider_chat", lambda deadline: model)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    monkeypatch.setattr(A, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    return A.app.test_client()


HINGLISH = "Aapne overtime ke alawa kitne din kaam kiya?"
ENGLISH = "Got it: 4 days of work and 2 days of overtime. How much is your overtime rate?"


def test_a_lock_reprompt_keeps_the_facts_and_the_turn(monkeypatch):
    """A lock re-prompt mid-turn: the rewritten reply ends the turn on the agent path and the facts of the
    turn stay. (A regression guard; the last-step test below is the case live 96a50d5 hit.)"""
    from tests.agent_script import fact
    model = ScriptedModel([[[fact("regular_days", 4, "worked four days"), fact("overtime_days", 2, "2 days of overtime"),
                             say(HINGLISH)], [say(ENGLISH)]]])
    cl = _agent_client(monkeypatch, model)
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "This week I worked four days, and 2 days of overtime."}).get_json()
    assert r["text_source"] == "agent" and r["agent_failure"] is None and r["agent_text"] == ENGLISH
    assert r["facts"].get("days") == 4                                # the facts of the turn are kept


def test_a_lock_rejection_on_the_last_step_gets_one_more_call(monkeypatch):
    from tests.agent_script import fact
    filler = [[fact("daily_rate", 999, "not said")] for _ in range(agent.MAX_STEPS - 1)]   # rejected tool rounds
    model = ScriptedModel([filler + [[say(HINGLISH)], [say(ENGLISH)]]])
    cl = _agent_client(monkeypatch, model)
    sid = cl.post("/turn", json={"language": "en-mix"}).get_json()["session_id"]
    r = cl.post("/turn", json={"session_id": sid, "text": "This week I worked four days."}).get_json()
    assert model.calls == agent.MAX_STEPS + 1                         # the one bonus call, no more
    assert r["text_source"] == "agent" and r["agent_text"] == ENGLISH


@pytest.mark.parametrize("lang,marker", [("hi", "कन्फ़र्म करता हूँ: 130 दिन"), ("en-mix", "Let me confirm: 130 days"),
                                         ("mr", "कन्फर्म करतो: 130 दिवस"), ("gu", "કન્ફર્મ કરું છું: 130 દિવસ")])
def test_a_read_back_that_breaks_the_lock_becomes_pythons_read_back(lang, marker):
    """Live rehearsal, 7 December: the agent's Hindi read-back broke the lock and the worker heard "please say that once
    more" instead of his numbers. At the read-back, the replacement is Python's own read-back in his language."""
    import app as A
    import conversation as c
    s = c.new_session()
    s.update(language=lang, language_locked=True, state=c.CONFIRM,
             facts={"days": 130, "rate": 700, "advance": 12000, "payments": 70000})
    with A.app.test_request_context("/turn"):
        A.g.owner = "t"
        bad = "Got it bhai, aapka hisaab ready hai, confirm karo please" if lang != "en-mix" else "Theek hai bhai, sab sahi hai na?"
        r = A.respond(s, c._reply(s, (bad, bad)), True, heard="x").get_json()
    assert marker in r["agent_text"] and r["state"] == c.CONFIRM
    assert not lock.violates(r["agent_text"], lang)


def test_outside_the_read_back_the_template_line_stays():
    import app as A
    import conversation as c
    s = c.new_session()
    s.update(language="hi", language_locked=True, state=c.ASK_RATE, facts={"days": 130})
    with A.app.test_request_context("/turn"):
        A.g.owner = "t"
        r = A.respond(s, c._reply(s, ("Daily wage kitna tha bro?",) * 2), True, heard="x").get_json()
    assert r["agent_text"] == lock.template_line("hi")
