"""An escalation word after the result opens Stage Two, never the action menu again (fuzz I8: "Are you a government
app?" at the post-result menu got the menu). Only a line that picks drafts from the menu still ticks them."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402
import conversation as c  # noqa: E402

CASE = ["This week I worked 6 days, ₹700 a day, no advance, nothing received", "yes"]


@pytest.fixture
def cl(monkeypatch):
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    return app.app.test_client()


def at_result(cl, lang="en-mix", done=False):
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    for t in CASE:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
    assert r["state"] == c.ASK_SEND and r["case_data"]["outstanding"] == 4200
    if done:
        app.get_session(sid)["state"] = c.DONE
    return sid


def stage_two(r):
    lad = r.get("ladder") or {}
    assert r["state"] == c.STAGE_TWO_OFFERED and r["action"] == "escalate_stage_2"
    assert lad["helpline"]["phone"].startswith("1800-833-9020") and lad["department"] and lad["ngo"]
    assert "Which ones" not in r["agent_text"] and "Ticked" not in r["agent_text"]


@pytest.mark.parametrize("text", ["I want to contact the NGO", "sarkari madad chahiye", "Are you a government app?",
                                  "labour office jaana hai", "shikayat karni hai"])
def test_from_the_post_result_menu(cl, text):
    sid = at_result(cl)
    r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    stage_two(r)
    if "government app" in text:
        assert r["agent_text"].startswith("I am PagarSaathi") and "not a government app" in r["agent_text"]


@pytest.mark.parametrize("text", ["I want to contact the NGO", "sarkari madad chahiye", "Are you a government app?"])
def test_from_done(cl, text):
    sid = at_result(cl, done=True)
    stage_two(cl.post("/turn", json={"session_id": sid, "text": text}).get_json())


@pytest.mark.parametrize("text,acts", [("shikayat ka draft", ["complaint"]), ("escalate karo", ["complaint"]), ("message aur shikayat", ["message", "complaint"])])
def test_a_menu_pick_still_ticks_the_drafts(cl, text, acts):
    sid = at_result(cl)
    r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["state"] == c.ASK_SEND and r["agent_text"].startswith("Ticked") and not r.get("ladder")
    assert all(a in r["agent_text"] for a in acts)
