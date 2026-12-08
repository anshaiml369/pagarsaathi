"""The tool-using agent: open-ended turns, corrections, other people, and Python's guards.
The model is scripted (tests/agent_script.py); the tools, memory and guards are the real code."""
import pytest

import agent
import amount_model
import conversation as c
from tests.agent_script import ScriptedModel, fact, say


def fresh():
    s = c.new_session()
    c.opening(s)
    return s


def test_two_plus_two_mid_conversation_is_answered_by_the_calculator():
    s = fresh()
    agent.turn(s, "6 din kaam kiya", chat=ScriptedModel([[[fact("regular_days", 6, "6 din kaam kiya")],
                                                          [say("Theek hai, 6 din. Roz ke kitne milte the?")]]]))
    m = ScriptedModel([[[("calculate", {"expression": "2+2"})],
                        [say("2 + 2 = 4. Ab bataiye, roz ke kitne milte the?")]]])
    r = agent.turn(s, "waise 2 + 2 kitna hota hai?", chat=m)
    assert {"ok": True, "result": 4} in m.seen
    assert "4" in r["agent_text"] and r["state"] == c.ASK_RATE and s["facts"] == {"days": 6}


def test_a_larger_sum_may_be_said_only_after_the_calculator_returns_it():
    s = fresh()
    m = ScriptedModel([[[say("250 × 4 = 1000.")], [("calculate", {"expression": "250*4"})],
                        [say("250 × 4 = 1000. Ab apne kaam ke din bataiye?")]]])
    r = agent.turn(s, "250 ko 4 se guna karo", chat=m)
    assert any("were not said" in x.get("error", "") for x in m.seen)      # first try refused
    assert "1000" in r["agent_text"]


def test_general_question_gets_a_checked_answer_not_a_wage_form():
    s = fresh()
    m = ScriptedModel([[[("explain_term", {"term": "advance"})],
                        [say("Advance woh paisa hai jo kaam ke beech liya, mazdoori se ek baar ghatta hai. "
                             "Kya aapka koi hisaab baaki hai?")]]])
    r = agent.turn(s, "advance ka matlab kya hota hai?", chat=m)
    assert m.seen[0]["ok"] and "subtracted from wages once" in m.seen[0]["text"]
    assert r["action"] == "agent" and s["facts"] == {}


def test_correction_refiles_a_rate_and_keeps_the_old_record():
    s = fresh()
    agent.turn(s, "roz 700 milte the", chat=ScriptedModel([[[fact("daily_rate", 700, "roz 700")],
                                                           [say("Theek hai. Kitne din kaam kiya?")]]]))
    text = "galti ho gayi, 700 overtime ke ghante ka tha, roz ke 600 the"
    m = ScriptedModel([[[("correct_fact", {"kind": "daily_rate", "new_kind": "overtime_rate_per_hour",
                                           "quote": "700 overtime ke ghante ka", "reason": "worker corrected"}),
                         fact("daily_rate", 600, "roz ke 600")],
                        [say("Samajh gaya: roz 600, overtime 700 ghanta. Overtime kitne ghante hua?")]]])
    agent.turn(s, text, chat=m)
    assert s["facts"]["rate"] == 600
    old = [e for e in s["ledger"] if e["value"] == 700]
    assert [e["status"] for e in old] == ["superseded", "active"] and old[1]["kind"] == "overtime_rate_per_hour"
    assert old[1]["supersedes"] == old[0]["id"]


def test_a_second_worker_and_a_second_contractor_stay_out_of_this_hisaab():
    s = fresh()
    m = ScriptedModel([[[fact("daily_rate", 800, "bhai ko 800 roz", entity="brother"),
                         fact("daily_rate", 600, "mujhe 600 roz"),
                         ("note_unclassified", {"words": "doosre thekedar ka 2000 baaki",
                                                "reason": "a second contractor"})],
                        [("review_settlement", {})],
                        [say("Aapka roz 600 likha; bhai ka hisaab alag. Doosre thekedar wala alag case hai. "
                             "Aapne kitne din kaam kiya?")]]])
    agent.turn(s, "mujhe 600 roz, bhai ko 800 roz, aur doosre thekedar ka 2000 baaki", chat=m)
    assert s["facts"] == {"rate": 600}
    review = m.seen[-1] if "complete" in m.seen[-1] else next(x for x in m.seen if "complete" in x)
    assert review["other_people_mentioned"] == ["brother"] and review["unclassified"] == ["doosre thekedar ka 2000 baaki"]


@pytest.mark.parametrize("kind,value,quote,why", [
    ("daily_rate", 833, "hafte ka 5000", "not a number in that quote"),           # a conversion, not what was said
    ("daily_rate", 10_000_000, "1 crore roz", "outside a believable range"),       # "₹1 crore a day"
    ("advance", 3000, "kisi ne nahi kaha", "not in the worker's words"),          # invented quote
    ("regular_days", 0, "0 din", "0 is only for"),
])
def test_python_refuses_facts_the_worker_did_not_say(kind, value, quote, why):
    s = fresh()
    text = "hafte ka 5000, 1 crore roz, 0 din"
    m = ScriptedModel([[[fact(kind, value, quote)], [say("Ek baar phir bataiye?")]]])
    agent.turn(s, text, chat=m)
    assert why in m.seen[0]["error"] and not s["ledger"]


def test_readback_is_refused_while_something_is_missing():
    s = fresh()
    m = ScriptedModel([[[fact("regular_days", 4, "4 din")], [say("Theek hai.", ready=True)],
                        [say("4 din. Roz ke kitne milte the?")]]])
    r = agent.turn(s, "4 din", chat=m)
    assert any("not ready" in x.get("error", "") for x in m.seen) and r["state"] != c.CONFIRM


def test_what_if_comparison_comes_from_wage_math():
    s = fresh()
    agent.turn(s, "4 din, roz 800, 3000 advance, 3000 mile", chat=ScriptedModel([[[
        fact("regular_days", 4, "4 din"), fact("daily_rate", 800, "roz 800"), fact("advance", 3000, "3000 advance"),
        fact("payment", 3000, "3000 mile")], [say("Samajh gaya.", ready=True)]]]))
    m = ScriptedModel([[[("compare_scenarios", {"scenarios": [{"label": "same 3000", "set": {"payments": 0}}]})],
                        [say("Agar woh ek hi 3000 the, to baaki 200 hota. Kya woh ek hi the?")]]])
    agent.turn(s, "agar woh 3000 ek hi the to kitna banega?", chat=m)
    sc = m.seen[0]["scenarios"][0]
    assert sc["earned"] == 3200 and sc["outstanding"] == 200 and "formula" in sc


def test_agent_failure_hands_the_turn_to_the_rules_path_with_its_facts():
    s = fresh()
    agent.turn(s, "6 din", chat=ScriptedModel([[[fact("regular_days", 6, "6 din")], [say("Roz ke kitne?")]]]))

    def broken(messages):
        raise TimeoutError("slow")
    assert agent.turn(s, "700 roz", chat=broken) is None
    assert s["llm_error"] == "agent TimeoutError" and s["turns"][-1]["worker"] == "6 din"
    r = c.step(s, "700 roz", c.local_extract)
    assert s["facts"]["days"] == 6 and s["facts"]["rate"] == 700 and r["state"] == c.ASK_ADVANCE


def test_the_loop_is_bounded():
    s = fresh()
    m = ScriptedModel([[[("review_settlement", {})]] * (agent.MAX_STEPS + 2)])
    assert agent.turn(s, "hello", chat=m) is None and m.calls == agent.MAX_STEPS


@pytest.mark.parametrize("expr", ["__import__('os').system('ls')", "open('x')", "2**999999", "a+1", ""])
def test_calculator_runs_arithmetic_only(expr):
    with pytest.raises(ValueError):
        agent.calculate(expr)


def test_classifier_is_loaded_and_only_hints():
    assert amount_model.available()
    label, p = amount_model.predict("roz 700 milte the", 700)
    assert label in amount_model.GROUPS and 0 < p <= 1
    hint = amount_model.second_opinion("hafte ka 5000 milta hai", 5000, "daily_rate")
    assert hint is None or (hint["model_reads_as"] != "daily_rate" and hint["probability"] >= 0.85)


def test_failures_go_to_the_review_queue_without_worker_words():
    import feedback
    s = fresh()
    agent.turn(s, "mera naam Ramesh, 1 crore roz", chat=ScriptedModel([[[fact("daily_rate", 10_000_000, "1 crore roz")],
                                                                      [say("Ek baar check karke bataiye?")]]]))
    rows = feedback.read()
    assert rows and rows[-1]["event"] == "tool_rejected" and rows[-1]["kind"] == "daily_rate"
    assert "Ramesh" not in str(rows) and "crore" not in str(rows)


def test_facts_the_rules_path_stored_while_the_agent_was_down_are_not_asked_again():
    """Live run 2: the rules path stored "₹3,000 मिले" during an agent failure; the agent then asked
    for the payment again. It now adopts it into memory with its provenance."""
    s = fresh()
    agent.turn(s, "4 din", chat=ScriptedModel([[[fact("regular_days", 4, "4 din")], [say("Roz ke kitne?")]]]))
    s["state"] = c.ASK_PAYMENTS
    c.step(s, "कहा ना, ₹3,000 मिले।", c.local_extract)
    assert s["facts"]["payments"] == 3000
    m = ScriptedModel([[[("review_settlement", {})], [say("Theek hai. Roz ke kitne tay the?")]]])
    agent.turn(s, "pata nahi", chat=m)
    adopted = [e for e in s["ledger"] if e["kind"] == "payment"]
    assert adopted and adopted[0]["source"] == "rules_path" and adopted[0]["value"] == 3000
    assert "payment" not in m.seen[0]["missing"]


def test_a_refused_provider_hands_over_to_the_next(monkeypatch):
    """OpenAI key refused (401, as in this repo's .env) → OpenRouter is tried in the same turn."""
    import httpx
    import agent_llm
    monkeypatch.setattr(agent_llm, "providers", lambda: [("https://api.openai.com/v1/chat/completions", "k", "m"),
                                                         ("https://openrouter.ai/api/v1/chat/completions", "k", "m")])
    used = []

    def post(url, key, model, messages, timeout, final=False):
        used.append((url.split("/")[2], model))
        if "openai.com" in url:
            raise httpx.HTTPStatusError("401", request=httpx.Request("POST", url),
                                        response=httpx.Response(401, request=httpx.Request("POST", url)))
        return {"role": "assistant", "tool_calls": [{"id": "x", "type": "function", "function": {
            "name": "respond", "arguments": '{"reply": "Namaste, bataiye?", "ready_for_readback": false, '
                                            '"summary": "greet"}'}}]}, {}
    monkeypatch.setattr(agent, "_post", post)
    import time
    final, _ = agent.think(fresh(), "hello", chat=agent._provider_chat(time.monotonic() + 10))
    assert final["reply"] == "Namaste, bataiye?"
    assert used == [("api.openai.com", "gpt-4.1"), ("openrouter.ai", "openai/gpt-4.1")]


def test_overtime_survives_a_hand_over_to_the_rules_path():
    """Live open-ended run: the agent stored ₹700/hour overtime, then the model hit a rate limit and
    the rules path read "overtime 3 ghante kiya tha" at the advance question as advance ₹3, and the
    overtime never reached the maths. Now: no advance from hours, and 3 × 700 is in the result."""
    s = fresh()
    agent.turn(s, "6 din, roz 600, overtime 700 ghanta", chat=ScriptedModel([[[
        fact("regular_days", 6, "6 din"), fact("daily_rate", 600, "roz 600"),
        fact("overtime_rate_per_hour", 700, "overtime 700 ghanta")], [say("Overtime kitne ghante?")]]]))
    s["state"] = c.ASK_ADVANCE
    c.step(s, "overtime 3 ghante kiya tha", c.local_extract)
    assert s["facts"].get("advance") != 3
    assert s["extras"]["overtime_hours"] == 3 and s["extras"]["overtime_rate"] == 700
    for t in ("advance nahi liya", "2000 mile", "haan", "haan"):
        c.step(s, t, c.local_extract)
        if s["case"]:
            break
    assert s["case"]["overtime"] == 2100 and s["case"]["outstanding"] == 6 * 600 + 2100 - 2000


@pytest.mark.parametrize("quote,ok", [("पूरे पैसे नहीं दिए", False), ("poore paise nahi diye", False),
                                      ("kuch nahi mila", True), ("advance nahi", True), ("no advance", True)])
def test_zero_needs_the_worker_to_say_nothing(quote, ok):
    """Live smoke test d3b936d stored payments ₹0 from "ठेकेदार ने इस हफ्ते पूरे पैसे नहीं दिए"
    (not paid IN FULL). ₹0 now needs a plain "got nothing"."""
    s = fresh()
    agent.memory(s)
    out = agent.record_fact(s, quote, {"kind": "payment" if "advance" not in quote else "advance", "value": 0,
                                       "quote": quote})
    assert out["ok"] is ok
    if not ok:
        assert "not paid IN FULL" in out["error"] and not s["ledger"]


def test_the_last_step_forces_a_reply_so_the_turn_finishes():
    s = fresh()
    rounds = [[("review_settlement", {})]] * (agent.MAX_STEPS - 1) + [[say("Kitne din kaam kiya?")]]
    m = ScriptedModel([rounds])
    r = agent.turn(s, "hello", chat=m)
    assert r is not None and m.final_calls == 1 and m.calls == agent.MAX_STEPS


def test_a_turn_that_does_not_finish_says_why():
    s = fresh()
    m = ScriptedModel([[[say("Aapne 6832 kamaaye.")]] * agent.MAX_STEPS])
    assert agent.turn(s, "hello", chat=m) is None
    assert s["agent_failure"][-2]["tool"] == "respond"
    assert "not said by the worker" in s["agent_failure"][-2]["error"]
    assert s["agent_failure"][-1] == {"tool": "rounds", "error": " | ".join(["respond"] * agent.MAX_STEPS)}


def test_the_same_advance_is_never_counted_twice():
    """Live smoke test c4e1678: after "हाँ, मैंने बीच में कुछ 3,000 रुपये लिए थे उनसे।" the agent recorded the
    3,000 again on "ये पैसे मेरी मजदूरी से काटे गए।" (quoting another piece of the earlier sentence): advance
    6,000, outstanding 0 instead of 832."""
    s = fresh()
    agent.turn(s, "हाँ, मैंने बीच में कुछ 3,000 रुपये लिए थे उनसे।", chat=ScriptedModel([[[
        fact("advance", 3000, "3,000 रुपये लिए थे")], [say("Kya yeh mazdoori se kaate gaye?")]]]))
    m = ScriptedModel([[[fact("advance", 3000, "कुछ 3,000 रुपये"), fact("advance", 3000, "3,000 रुपये लिए थे")],
                        [say("Theek hai. Ab tak kitne mile?")]]])
    agent.turn(s, "ये पैसे मेरी मजदूरी से काटे गए।", chat=m)
    assert s["facts"]["advance"] == 3000
    assert all("not counted again" in x["note"] for x in m.seen[:2])


def test_a_second_separate_advance_of_the_same_amount_needs_the_worker_to_say_so():
    s = fresh()
    agent.turn(s, "pehle 2000 advance liya", chat=ScriptedModel([[[fact("advance", 2000, "2000 advance liya")],
                                                                 [say("Aur kuch liya tha?")]]]))
    agent.turn(s, "haan, phir alag se 2000 aur liye", chat=ScriptedModel([[[
        fact("advance", 2000, "alag se 2000 aur liye", separate=True)], [say("Theek hai, do baar 2000.")]]]))
    assert s["facts"]["advance"] == 4000


LIVE_MANY = [  # replies from live smoke test 78b6a4f, each asking several things
    "रोज़ की मज़दूरी कितनी थी? आपको इस हफ्ते कितने पैसे मिले और कोई एडवांस लिया था क्या?",
    "समझ गया, आपने 4 दिन काम किया और 2 दिन ओवरटाइम किया। ओवरटाइम कुल कितने घंटे किया था और ओवरटाइम का कितना रेट मिलता है?",
    "आपको इस हफ्ते कितने पैसे मिले? और कितने दिन काम किया था, और कितने रुपये मिलते हैं रोज़?",
    # live 16fb765, first reply: the second sentence asks two things with no question mark
    "आपको इस हफ्ते कितने पैसे मिले? कृपया बताएं कि कुल कितने दिन काम किया और रोज़ का कितना मिलता था।",
    "Kripya bataiye ki kitne din kaam kiya aur roz kitna milta tha.",
]


@pytest.mark.parametrize("line", LIVE_MANY)
def test_several_questions_are_counted_and_trimmed_to_one(line):
    assert len(agent._asks(line)) > 1
    assert len(agent._asks(agent.one_question(line))) == 1


@pytest.mark.parametrize("line", ["धन्यवाद, ओवरटाइम का रेट मिल गया। ओवरटाइम कुल कितने घंटे किया था?",
                                  "Theek hai. Kya yeh 3000 aapki mazdoori se kaate gaye?",
                                  "2 + 2 = 4 hota hai. Ab bataiye, roz kitne rupaye milte hain?",
                                  "6 din ya 7 din?",
                                  "कृपया बताएं कि कुल कितने दिन काम किया।",
                                  "मैं अभी बताता हूँ कि कितना बनता है। रोज़ का कितना मिलता था?"])
def test_one_question_is_left_alone(line):
    assert len(agent._asks(line)) == 1


def test_agent_is_asked_once_to_ask_one_thing_then_python_trims():
    s = fresh()
    m = ScriptedModel([[[say(LIVE_MANY[0])], [say(LIVE_MANY[0])]]])
    r = agent.turn(s, "pata nahi", chat=m)
    assert "ONE question" in m.seen[0]["error"]
    # the trimmed question asked a daily rate with no wage known: Python asks the wage type instead (rate-type fix)
    assert r["agent_text"] == "Mazdoori kaise tay hui thi — mahine ka, hafte ka, ya roz ka?"
    assert "roz" not in r["agent_text"].split("—")[0]


def test_a_reworded_single_question_passes_first_time():
    s = fresh()
    m = ScriptedModel([[[say(LIVE_MANY[0])], [say("Theek hai. Kitne din kaam kiya tha?")]]])
    r = agent.turn(s, "pata nahi", chat=m)
    assert r["agent_text"] == "Theek hai. Kitne din kaam kiya tha?" and "guarded" not in s["turns"][-1]


def _stall(n):
    return [[("review_settlement", {})]] * n


def test_last_reply_repeating_the_question_is_accepted():
    """Live b78992d turn 7: a repeated question was rejected and no accepted reply followed."""
    s = fresh()
    s["last_agent_text"] = "Roz ke kitne paise milte the?"
    m = ScriptedModel([_stall(agent.MAX_STEPS - 1) + [[say("Roz ke kitne paise milte the?")]]])
    r = agent.turn(s, "pata nahi", chat=m)
    assert r is not None and m.final_calls == 1


def test_last_reply_with_two_questions_is_trimmed_not_rejected():
    """Live b78992d turn 1: a two-question reply was rejected and the turn never finished."""
    s = fresh()
    m = ScriptedModel([_stall(agent.MAX_STEPS - 1) + [[say("Kitne din kaam kiya? Roz kitna milta tha?")]]])
    r = agent.turn(s, "hello", chat=m)
    assert r is not None and r["agent_text"].count("?") == 1
    assert s["turns"][-1]["guarded"] == "one question (trimmed)"


def test_last_reply_marked_ready_too_early_is_sent_as_a_question():
    s = fresh()
    m = ScriptedModel([_stall(agent.MAX_STEPS - 1) + [[say("Kitne din kaam kiya?", ready=True)]]])
    r = agent.turn(s, "hello", chat=m)
    assert r is not None and s["state"] != c.CONFIRM and "?" in r["agent_text"]


def test_tool_budget_used_up_still_lets_respond_through():
    s = fresh()
    first = [[("review_settlement", {})] * agent.MAX_TOOL_CALLS]
    m = ScriptedModel([first + [[say("Kitne din kaam kiya?")]]])
    r = agent.turn(s, "hello", chat=m)
    assert r is not None and m.final_calls == 1 and m.calls == 2


def test_little_time_left_makes_the_next_call_the_last():
    import time
    s = fresh()
    m = ScriptedModel([[[say("Kitne din kaam kiya?")]]])      # forced respond, as tool_choice makes the API do
    m.deadline = time.monotonic() + agent.LAST_CALL_S - 1
    r = agent.turn(s, "hello", chat=m)
    assert r is not None and m.final_calls == 1 and m.calls == 1


def test_invented_numbers_are_still_refused_on_the_last_step():
    s = fresh()
    m = ScriptedModel([_stall(agent.MAX_STEPS - 1) + [[say("Aapke 6832 bante hain.")]]])
    assert agent.turn(s, "hello", chat=m) is None
