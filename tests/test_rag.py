"""Legal citations (rag.py): real sections only, today's law only, and no reply keeps a section that was not retrieved."""
import json
import pathlib
import re

import pytest

import agent_llm
import app as A
import conversation
import rag
import worker_help

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORPUS = json.loads((ROOT / "legal_corpus.json").read_text(encoding="utf-8"))
COW = rag.COW


@pytest.fixture()
def cl(monkeypatch):
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "env_key", lambda name: None)
    return A.app.test_client()


def ask(cl, lang, *lines):
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    for line in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": line}).get_json()
    return r


def named(r):
    return [(c["act"], c["section"]) for c in r["citations"] if c["cited"]]


# ---------- the corpus ----------

def test_every_section_has_text_and_an_official_page_link():
    assert len(CORPUS) == 200 and len({(s["act"], s["section"]) for s in CORPUS}) == 200
    for s in CORPUS:
        assert s["title"] and len(s["text"]) >= 40 and s["text"].startswith(s["section"])
        assert re.fullmatch(r"https://indiacode\.gov\.in/server/api/core/bitstreams/[0-9a-f-]{36}/content#page=\d+", s["source_url"])


def test_the_four_acts_asked_for_are_there_and_the_old_ones_are_marked_repealed():
    status = {s["act"]: s["status"] for s in CORPUS}
    assert status == {COW: "in_force", "Occupational Safety, Health and Working Conditions Code 2020": "in_force",
                      "Minimum Wages Act 1948": "repealed", "Payment of Wages Act 1936": "repealed",
                      "Contract Labour (Regulation and Abolition) Act 1970": "repealed"}
    repeal = next(s["text"] for s in CORPUS if s["act"] == COW and s["section"] == "69")
    assert "Payment of Wages Act, 1936" in repeal and "Minimum Wages" in repeal and "are hereby repealed" in repeal


# ---------- the index ----------

def test_the_index_is_built_once_and_reused(tmp_path, monkeypatch):
    monkeypatch.setattr(rag, "INDEX", str(tmp_path / "rag_index.pkl"))
    monkeypatch.setattr(rag, "_cache", {})
    first = rag.retrieve("overtime")
    made = (tmp_path / "rag_index.pkl").stat()
    monkeypatch.setattr(rag, "_cache", {})                       # a new process
    assert rag.retrieve("overtime") == first
    again = (tmp_path / "rag_index.pkl").stat()
    assert (again.st_mtime_ns, again.st_ino) == (made.st_mtime_ns, made.st_ino)      # read, not written again
    (tmp_path / "rag_index.pkl").write_bytes(b"broken")
    monkeypatch.setattr(rag, "_cache", {})
    assert rag.retrieve("overtime") == first                     # a bad file is rebuilt


def test_a_broken_index_never_breaks_a_turn(cl, monkeypatch):
    monkeypatch.setattr(rag, "index", lambda: 1 / 0)
    r = ask(cl, "hi", "minimum wage kya hai")
    assert r["citations"] == [] and "1800-833-9020" in r["agent_text"] and "धारा" not in r["agent_text"]


# ---------- retrieval and the reply ----------

@pytest.mark.parametrize("lang,q,section", [
    ("hi", "minimum wage kya hai", "5"), ("hi", "overtime ka double milta hai kya", "14"),
    ("hi", "advance kata ja sakta hai kya", "18"), ("hi", "mere paas proof nahi hai, kya karun?", "59"),
    ("hi", "शिकायत कैसे करूँ?", "45"), ("en-mix", "Is overtime paid double?", "14"),
    ("en-mix", "Can he cut the advance from my wages?", "18"), ("en-mix", "What is the minimum wage?", "5"),
    ("mr", "ओव्हरटाइम दुप्पट मिळतो का?", "14"), ("gu", "લઘુત્તમ વેતન શું છે?", "5")])
def test_a_law_question_gets_one_real_citation(cl, lang, q, section):
    r = ask(cl, lang, q)
    assert named(r) == [(COW, section)] and len(r["citations"]) <= 3
    assert rag.mentions(r["agent_text"]) == ({section}, {COW})
    assert all(set(c) == {"act", "section", "title", "source_url", "score", "cited"} for c in r["citations"])


@pytest.mark.parametrize("lang,q", [("hi", "aaj mausam kaisa hai?"), ("hi", "6 din kaam kiya"), ("en-mix", "Tell me a joke"),
                                    ("en-mix", "I worked 6 days"), ("mr", "मी सहा दिवस काम केलं")])
def test_no_signal_no_citation(cl, lang, q):
    assert ask(cl, lang, q)["citations"] == []


def test_a_wage_fact_attaches_sections_but_names_none(cl):
    r = ask(cl, "hi", "thekedar ne paise nahi diye")
    assert r["citations"] and not named(r)                        # on the frame, no chip, nothing said


def test_the_result_with_money_owed_points_to_the_time_limit(cl):
    lines = ["6 din kaam kiya", "roz 700", "advance nahi"]
    assert named(ask(cl, "hi", *lines, "3000 mile", "haan")) == [(COW, "17")]
    assert named(ask(cl, "hi", *lines, "4200 mile", "haan")) == []          # nothing owed: nothing to point to


def test_a_repealed_act_is_never_returned_unless_asked_for():
    for q in ("minimum wage", "overtime", "deduct", "contractor wages contract labour", "advance", "unpaid wages"):
        assert all(s["status"] == "in_force" for s in rag.retrieve(q, k=10))
    assert any(s["status"] == "repealed" for s in rag.retrieve("overtime", k=10, include_repealed=True))


def test_every_checked_sentence_names_its_own_section_in_every_language():
    for (act, n), words in rag.SAYS.items():
        assert set(words) == {"en-mix", "hi-roman", "hi", "mr", "gu"}
        assert next(s for s in CORPUS if (s["act"], s["section"]) == (act, n))["status"] == "in_force"
        for w in words.values():
            assert rag.mentions(w.format(s=n)) == ({n}, {act}), w


# ---------- validation ----------

@pytest.mark.parametrize("line", [
    "Under Section 25 of the Minimum Wages Act 1948, you must get double.",          # a repealed act
    "Under Section 99 of the Code on Wages 2019, pay is double.",                    # no such section
    "Section 14 says you get double.",                                               # no act named
    "Under Section 5 of the Code on Wages 2019, pay is double.",                     # real, but not retrieved for this
    "Under Sections 14 and 18 of the Code on Wages 2019, pay is double.",            # one real, one not retrieved
    "The Factories Act protects you.", "Contract Labour Act ke section 21 ke tahat company degi.",
    "धारा १४ के तहत दुगना मिलता है।", "न्यूनतम मज़दूरी अधिनियम के तहत दुगना मिलता है।", "कलम 25 नुसार दुप्पट मिळते.",
    "કલમ 25 મુજબ બમણું મળે."])
def test_an_invented_or_unretrieved_citation_is_removed(line):
    found = [c for c in rag.retrieve("overtime") if c["section"] == "14"]
    text, cited, removed = rag.check(line + " Did you get any advance?", found)
    assert removed == [line] and not cited and text == "Did you get any advance?"


def test_a_model_that_invents_a_section_is_corrected_before_the_worker_sees_it(cl, monkeypatch):
    monkeypatch.setattr(conversation, "step", lambda s, t, e: conversation._reply(
        s, ("Under Section 25 of the Minimum Wages Act 1948, you get ₹900 a day.",) * 2))
    r = ask(cl, "en-mix", "they owe me money")
    assert "Section" not in r["agent_text"] and "1948" not in r["agent_text"] and "₹900" not in r["speak_text"]
    assert "1800-833-9020" in r["agent_text"] and not named(r)


def test_ordinary_lines_are_untouched():
    for line in ("Let me confirm: 6 days, 700 rupees a day. Is that correct?", "कुल कमाई 8500 रुपये। बाकी 5500 रुपये।",
                 "Act fast and keep the message.", worker_help.plain_answer("en-mix", "other")[0]):
        assert rag.check(line, []) == (line, set(), [])


def test_the_page_draws_a_chip_only_for_a_cited_section():
    js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert ".filter((c) => c.cited && " in js and "if (!named.length) return;" in js
    assert re.search(r"(?m)^\.cite \{ font-size: 12px;", (ROOT / "static" / "style.css").read_text(encoding="utf-8"))
