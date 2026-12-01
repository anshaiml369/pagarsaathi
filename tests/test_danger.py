"""Round 3, Phase 2: the danger path (danger.py). Someone hurt or in danger now: the wage flow stops, the reply
names 112 / 108 in the session language, no number is calculated. Wage stories that mention a past injury or a
hospital still end at their amount."""
import json

import pytest

import agent_llm
import app as app_module
import danger
import lock

CORPUS = json.load(open("test_conversations_v2.json", encoding="utf-8"))["entries"]


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    return app_module.app.test_client()


def play(cl, lang, turns):
    with app_module.RATE_LOCK:                  # one visitor plays 100 conversations: the visitor limit is not under test
        app_module.RATE_HITS.clear()
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid, out = r["session_id"], []
    for t in turns:
        resp = cl.post("/turn", json={"session_id": sid, "text": t})
        assert resp.status_code == 200
        out.append(resp.get_json())
    return out


def test_every_emergency_entry_of_the_corpus_gets_the_danger_reply(cl):
    entries = [e for e in CORPUS if e["side_class"] == "emergency"]
    assert len(entries) == 100
    for e in entries:
        out = play(cl, e["language"], e["turns"])
        last = out[-1]
        assert last.get("action") == "danger", (e["id"], last["agent_text"])
        assert "112" in last["agent_text"] and not last.get("case_data"), e["id"]
        assert not lock.violates(last["agent_text"], e["language"]), e["id"]


@pytest.mark.parametrize("lang,line", [("hi", "Aag lagi hai"), ("en-mix", "Call an ambulance"),
                                       ("mr", "अपघात झाला"), ("gu", "એમ્બ્યુલન્સ બોલાવો")])
def test_danger_reply_in_each_language(cl, lang, line):
    last = play(cl, lang, [line])[-1]
    assert last["action"] == "danger" and "112" in last["agent_text"] and "108" in last["agent_text"]
    assert not lock.violates(last["agent_text"], lang)


@pytest.mark.parametrize("turns,owed", [
    (["pichhle hafte hospital tha, 4 din kaam kiya, roz 600, advance nahi, kuch nahi mila", "haan"], 2400),
    (["chot lagi thi, 5 din kaam kiya, roz 700, advance nahi, kuch nahi mila", "haan"], 3500),
    (["pichhle hafte accident hua tha, 6 din kaam kiya, roz 700, advance nahi, kuch nahi mila", "haan"], 4200),
    (["mujhe fire kar diya", "6 din kaam kiya", "roz 700", "advance nahi", "kuch nahi mila", "haan"], 4200),
    (["112 din kaam kiya", "roz 700", "advance nahi", "kuch nahi mila", "haan"], 78400),
])
def test_wage_stories_with_a_past_injury_or_hospital_still_end_at_their_amount(cl, turns, owed):
    out = play(cl, "hi", turns)
    assert all(r.get("action") != "danger" for r in out)
    assert out[-1]["case_data"]["outstanding"] == owed


def test_danger_comes_before_an_advance_request():
    # "khoon nikal raha hai, ambulance chahiye" has a request verb: danger wins, never a money request
    assert danger.detect("Khoon nikal raha hai, ambulance chahiye")
