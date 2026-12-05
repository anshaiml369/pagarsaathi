"""Two law-answer gaps found on 5 December: a law question after the result got the actions question back, and
"kitne din mein paisa milna chahiye" (when wages are due, Code on Wages s.17) got no cited answer."""
import pytest


@pytest.fixture
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    import agent_llm
    import app as A
    monkeypatch.setattr(A, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    database.init_db()
    return A.app.test_client()


CASE = {"en-mix": ["I worked 6 days at 700 a day", "No advance", "Nothing received", "Yes"],
        "hi": ["6 din kaam kiya, 700 roz", "Advance kuch nahi", "Kuch nahi mila", "Haan"]}


def run(cl, lang, lines):
    r = cl.post("/turn", json={"language": lang}).get_json()
    for t in lines:
        r = cl.post("/turn", json={"session_id": r["session_id"], "text": t}).get_json()
    return r


def cited(r):
    return [c["section"] for c in r.get("citations") or [] if c["cited"]]


@pytest.mark.parametrize("lang,question,section", [("en-mix", "what is the law on overtime", "14"),
                                                   ("en-mix", "by when must I be paid?", "17"),
                                                   ("hi", "kitne din mein paisa milna chahiye?", "17")])
def test_a_law_question_after_the_result_is_answered_and_cited(cl, lang, question, section):
    r = run(cl, lang, CASE[lang] + [question])
    assert r["state"] == "ASK_SEND" and cited(r) == [section] and not r.get("actions_checked")


@pytest.mark.parametrize("lang,question", [("hi", "Kitne din mein paisa milna chahiye? kanoon kya kehta hai"),
                                           ("mr", "पगार किती दिवसांत मिळायला हवा?"), ("gu", "પગાર ક્યારે મળવો જોઈએ?")])
def test_when_wages_are_due_cites_section_17(cl, lang, question):
    r = run(cl, lang, [question])
    assert cited(r) == ["17"] and "17" in r["agent_text"]


@pytest.mark.parametrize("words,picked", [("shikayat ka draft banao", ["complaint"]),
                                          ("kya complaint bhi kar sakte hain?", ["complaint"])])
def test_an_action_after_the_result_is_still_an_action(cl, words, picked):
    r = run(cl, "hi", CASE["hi"] + [words])
    assert r["actions_checked"] == picked
