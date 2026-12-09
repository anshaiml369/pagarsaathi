"""The agentic layer (agentic.py through conversation.dispatch), with a scripted model standing in for the LLM: the ten
external cases a judge may try. The model only picks the action; what the worker hears for legal, off-topic and
escalation turns is grounded (curated answer with its section, router.offtopic, resources_corpus.json), and a wage turn
goes on to the existing path, so Python still reads and works out every number.

The same ten lines run against the real model on the live site with scripts/agentic_live.py."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agent_llm  # noqa: E402
import agentic  # noqa: E402
import app  # noqa: E402
import conversation as c  # noqa: E402

# what a well-behaved model answers for each line (the decision only; the reply text comes from Python)
MODEL = {
    "I want medical leave for 5 days": {"action": "answer_legal", "agent_text": "x"},
    "I need an emergency fund of ₹2,000": {"action": "answer_legal", "agent_text": "x", "slots_update": {"advance": 2000}},
    "I want to contact the NGO": {"action": "offer_escalation", "agent_text": "x"},
    "I want to contact the government": {"action": "offer_escalation", "agent_text": "x"},
    "The manager is not giving me leave even though I am sick": {"action": "answer_legal", "agent_text": "x"},
    "My dealer is cutting ₹500 from my wages": {"action": "acknowledge_context", "agent_text": "x",
                                                "slots_update": {"deduction": 500}, "context_note": "Dealer cuts ₹500 from wages"},
    "The contractor is arguing about money and won't pay": {"action": "acknowledge_context", "agent_text": "x",
                                                            "context_note": "Contractor argues and refuses to pay"},
    "2+2": {"action": "answer_offtopic", "agent_text": "x"},
    "Who built you": {"action": "answer_offtopic", "agent_text": "x"},
    "Maine 6 din kaam kiya, 700 roz, advance nahi, 3,500 mila": {"action": "ask_slot", "agent_text": "x",
                                                                "slots_update": {"days": 6, "rate": 700}},
}
CALLS = []


@pytest.fixture
def cl(monkeypatch):
    monkeypatch.setenv("PAGARSAATHI_AGENTIC", "on")
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    monkeypatch.setattr(agent_llm, "decide", lambda *a, **k: None)     # the wage path below: the rules
    monkeypatch.setattr(app, "is_eval_request", lambda: True)           # no voice clip in tests

    def model(frame, transcript, message, language):
        CALLS.append(message)
        return MODEL.get(message, {"action": "ask_slot", "agent_text": "x"})
    monkeypatch.setattr(agentic, "_ask_model", model)
    return app.app.test_client()


def say(cl, sid, text):
    return cl.post("/turn", json={"session_id": sid, "text": text}).get_json()


def first(cl, text, lang="en-mix"):
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    return say(cl, sid, text), sid


def cited(r):
    return [x["section"] for x in r["citations"] if x.get("cited")]


def test_1_medical_leave_is_answered_with_the_law_not_the_advance_question(cl):
    # since the five-case brief, conversation.detect_legal answers it before the model is asked (checked text)
    CALLS.clear()
    r, _ = first(cl, "I want medical leave for 5 days")
    assert r["action"] == "legal_qa" and CALLS == []
    assert "32" in cited(r) and "How much advance" not in r["agent_text"]


def test_2_emergency_fund_gets_the_advance_path_and_its_draft(cl):
    # since the five-case brief: a request with an amount is Python's advance request, with the WhatsApp draft
    r, _ = first(cl, "I need an emergency fund of ₹2,000")
    assert "₹2,000" in r["agent_text"] and "How many days" not in r["agent_text"]
    assert "₹2,000" in r["advance_draft"]


@pytest.mark.parametrize("text", ["I want to contact the NGO", "I want to contact the government"])
def test_3_4_escalation_shows_the_stage_two_contacts(cl, text):
    r, _ = first(cl, text)
    assert r["state"] == c.STAGE_TWO_OFFERED and r["ladder"]["helpline"]["phone"].startswith("1800-833-9020")
    assert "Mumbai headquarters" in r["ladder"]["department"]["name_en"] and r["ladder"]["ngo"]   # no district yet


def test_5_sick_and_refused_leave_gets_the_law_and_the_escalation_offer(cl):
    r, _ = first(cl, "The manager is not giving me leave even though I am sick")
    assert r["action"] == "agentic_answer_legal" and "32" in cited(r)
    assert "NGO or the labour office can help" in r["agent_text"]


def test_6_a_dealer_cut_is_noted_and_the_wage_flow_goes_on(cl):
    r, sid = first(cl, "My dealer is cutting ₹500 from my wages")
    assert "Dealer cuts ₹500 from wages" in r["context_notes"]
    assert r["agent_text"].startswith("I understand. I have noted that in your case.") and r["state"] in c.COLLECT
    say(cl, sid, "6 days, 700 a day, no advance, got 3000")
    r = say(cl, sid, "yes")
    assert r["case_data"]["outstanding"] == 700                    # 4200 - 500 cut - 3000 received, by Python


def test_7_an_arguing_contractor_goes_to_the_wage_flow_without_a_loop(cl):
    r, sid = first(cl, "The contractor is arguing about money and won't pay")
    assert r["state"] in c.COLLECT
    r2 = say(cl, sid, "I don't know")
    assert r2["agent_text"] != r["agent_text"]


def test_8_arithmetic_is_off_topic(cl):
    r, _ = first(cl, "2+2")
    # a fixed answer: Python's line before any model call (tests/test_fixed_answers_first.py)
    assert r["action"] == "offtopic_arithmetic" and "4" in r["agent_text"] and "days" not in r["agent_text"].lower()


def test_9_who_built_you_is_the_identity_line(cl):
    r, _ = first(cl, "Who built you")
    assert r["action"] == "offtopic_identity" and "PagarSaathi" in r["agent_text"]


def test_10_the_a1_case_still_reaches_700(cl):
    r, sid = first(cl, "Maine 6 din kaam kiya, 700 roz, advance nahi, 3,500 mila", "hi")
    assert r["state"] == c.CONFIRM
    r = say(cl, sid, "haan")
    assert r["case_data"]["outstanding"] == 700


def test_a_bad_model_answer_falls_back_to_the_existing_path(cl, monkeypatch):
    monkeypatch.setattr(agentic, "_ask_model", lambda *a: {"action": "transfer_money", "agent_text": "x"})
    r, _ = first(cl, "I want medical leave for 5 days")
    assert r["action"] == "legal_qa" and r["text_source"] == "rules"          # the router's checked answer


def test_numbers_the_worker_did_not_say_are_dropped():
    out = agentic.validate({"action": "ask_slot", "agent_text": "x", "slots_update": {"days": 6, "rate": 900}},
                           "6 din kaam kiya")
    assert out["slots_update"] == {"days": 6}


def test_the_agentic_two_strike_rule_is_one_strike_sooner(cl):
    r, sid = first(cl, "The contractor is arguing about money and won't pay")
    replies = [say(cl, sid, "blue sky") for _ in range(2)]
    assert replies[-1]["action"] == "path_menu"
    assert [o["id"] for o in replies[-1]["options"]] == ["hisaab", "shikayat", "ngo"]


def test_scripted_mode_never_calls_the_model(cl):
    CALLS.clear()
    sid = app.app.test_client().post("/turn", json={"language": "hi", "mode": "scripted"}).get_json()["session_id"]
    cl.post("/turn", json={"session_id": sid, "text": "I want medical leave for 5 days", "mode": "scripted"})
    assert CALLS == []


def test_health_says_agentic_is_on(cl):
    h = cl.get("/health").get_json()
    assert h["agentic"] == "on" and h["legal_qa_entries"] == 25


def test_the_system_prompt_is_the_conversational_one():
    p = agentic.system_prompt("hi")
    for must in ("You speak in Hindi, written in Devanagari script, the language the worker chose", "You are not a form.",
                 "Do not ask for wage amounts.", "Do not ask the action-menu question.", "Ask only one question per turn",
                 "Never calculate. The numbers are computed by Python.", "Never repeat your own last two lines.",
                 '"action": "ask" | "answer" | "offer_escalation" | "conclude"'):
        assert must in p, must


def test_the_model_sees_the_law_and_the_contacts_as_context():
    text, hits = agentic.context("Kya overtime ka double milta hai")
    assert text.startswith("Relevant law: [") and "Section 14" in text and "1800-833-9020" in text
    assert "14" in [h["section"] for h in hits]
    msg = agentic.user_message({"step": "START"}, [], "Kya overtime ka double milta hai", text)
    assert "CONTEXT (reference, use only if relevant): Relevant law:" in msg


def test_an_answer_is_the_models_line_and_a_section_it_was_not_given_is_dropped(cl, monkeypatch):
    # not one of the checked-answer questions ("overtime ka double" is: it keeps the grounded line)
    monkeypatch.setattr(agentic, "_ask_model", lambda *a: {"action": "answer", "agent_text":
                        "हाँ, ओवरटाइम का दोगुना मिलता है (मज़दूरी संहिता 2019, धारा 14)। पैसों की बात करें?"})
    r, _ = first(cl, "Overtime ke liye zyada paisa milta hai kya", "hi")
    assert r["action"] == "agentic_answer" and "14" in cited(r) and "दोगुना" in r["agent_text"]
    monkeypatch.setattr(agentic, "_ask_model", lambda *a: {"action": "answer", "agent_text":
                        "Section 99 of the Factories Act says yes. Shall we talk about the money?"})
    r, _ = first(cl, "Overtime ke liye zyada paisa milta hai kya")
    assert "Section 99" not in r["agent_text"]                        # not retrieved: taken out by the citation check


def test_the_model_is_asked_on_every_turn_including_number_answers(cl):
    CALLS.clear()
    r, sid = first(cl, "The contractor is arguing about money and won't pay")
    say(cl, sid, "6 din")
    assert CALLS == ["The contractor is arguing about money and won't pay", "6 din"]


def test_an_answer_in_the_wrong_script_gets_the_grounded_line_not_say_it_again(cl, monkeypatch):
    # live 57bb336: a Roman-Hindi answer in a Devanagari session became "माफ़ कीजिए, एक बार फिर से बताइए।"
    monkeypatch.setattr(agentic, "_ask_model", lambda *a: {"action": "answer", "agent_text":
                        "Haan, overtime ka double milta hai. Paise ki baat karein?"})
    r, _ = first(cl, "Kya overtime ka double milta hai", "hi")
    assert r["action"] == "general_query" and "एक बार फिर से" not in r["agent_text"] and cited(r)   # fixed, no model


def test_who_built_you_keeps_the_checked_identity_line(cl, monkeypatch):
    monkeypatch.setattr(agentic, "_ask_model", lambda *a: {"action": "answer", "agent_text": "A team made me."})
    r, _ = first(cl, "Who built you")
    assert r["action"] == "offtopic_identity" and "Not a government app" in r["agent_text"]
