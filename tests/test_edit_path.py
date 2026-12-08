"""Phase 65: the edit path on the result card. A1 reaches ₹700; days 130 → 120 gives ₹0
(120 × 700 = 84,000 < 90,300); back to 130 gives ₹700. Both edits are in the transcript, in the
sealed case record, in all four offered languages. A "no" at the read-back opens the edit panel."""
import json

import pytest

from scripts.live_e2e import CASES

A1 = {"hi": ["meri pagar poori nahi mili", "kuch 5-6 mahine, hafte mein 5 din", "pata nahi", "pata nahi", "haan", "roz 700",
             "advance nahi mila", "90300 mile", "haan"],
      "en-mix": CASES["en"]["lines"], "mr": CASES["mr"]["lines"], "gu": CASES["gu"]["lines"]}
NO = {"hi": "nahi", "en-mix": "no", "mr": "नाही", "gu": "ના"}


@pytest.fixture()
def cl(tmp_path, monkeypatch):
    import agent_llm
    import app as app_module
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr", "gu", "en-mix"})
    database.init_db()
    return app_module.app.test_client()


def a1(cl, lang):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    for text in A1[lang]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    cl.post("/actions", json={"session_id": sid, "actions": ["save"]})      # the worker ticks "Case save"
    return sid, r


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_edit_recalculate_and_back(cl, lang):
    import app as app_module
    import database
    sid, r = a1(cl, lang)
    assert r["case_data"]["outstanding"] == 700
    first_hash = app_module.SESSIONS[sid]["case_hash"]
    r = cl.post("/edit", json={"session_id": sid, "days": "120", "rate": 700, "advance": 0, "payments": 90300}).get_json()
    assert r["case_data"]["outstanding"] == 0 and r["case_data"]["expected"] == 84000
    assert r["edits"] == [{"field": "days", "old": 130, "new": 120, "turn": r["edits"][0]["turn"]}]
    r = cl.post("/edit", json={"session_id": sid, "days": "130", "rate": 700, "advance": 0, "payments": 90300}).get_json()
    assert r["case_data"]["outstanding"] == 700
    s = app_module.SESSIONS[sid]
    edits = [t["edit"] for t in s["turns"] if t.get("edit")]
    assert [(e["field"], e["old"], e["new"]) for e in edits] == [("days", 130, 120), ("days", 120, 130)]
    assert edits[0]["replaces_hash"] == first_hash
    row = database.get_case(sid)                             # the sealed record holds both edits
    sealed = [t["edit"] for t in json.loads(row["case_json"])["transcript"] if "edit" in t]
    assert [(e["old"], e["new"]) for e in sealed] == [(130, 120), (120, 130)]
    assert row["outstanding"] == 700 and row["case_hash"] == s["case_hash"] != first_hash
    assert r["language"] == lang                             # the recalculated result is in the same language


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_no_at_the_read_back_opens_the_edit_panel(cl, lang):
    r = cl.post("/turn", json={"language": lang}).get_json()
    sid = r["session_id"]
    for text in A1[lang][:-1]:
        r = cl.post("/turn", json={"session_id": sid, "text": text}).get_json()
    assert r["state"] == "CONFIRM"
    r = cl.post("/turn", json={"session_id": sid, "text": NO[lang]}).get_json()
    assert r["edit_open"] and r["state"] == "CONFIRM" and r["facts"]["days"] == 130
    r = cl.post("/edit", json={"session_id": sid, "days": "120", "rate": "700", "advance": "0",
                               "payments": "90300"}).get_json()
    assert r["case_data"]["outstanding"] == 0


def test_spoken_numbers_in_a_field_and_bad_values(cl):
    sid, _ = a1(cl, "hi")
    r = cl.post("/edit", json={"session_id": sid, "days": "ek sau tees", "rate": "saat sau", "advance": "kuch nahi",
                               "payments": "90,300"}).get_json()
    assert r["case_data"]["outstanding"] == 700
    bad = cl.post("/edit", json={"session_id": sid, "days": "abc"})
    assert bad.status_code == 400
    early = cl.post("/turn", json={}).get_json()
    assert cl.post("/edit", json={"session_id": early["session_id"], "days": "5"}).status_code == 400
