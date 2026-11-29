"""One repeat guard for every path (conversation.guard_repeat, called in app.respond)."""
import conversation as c

Q = ("Overtime ke ek ghante ka kitna milna tha?", "ओवरटाइम के एक घंटे का कितना मिलना था?")


def _session_after(agent_line, worker, state=c.ASK_RATE):
    s = c.new_session()
    s["state"] = state
    s["last_agent_text"] = agent_line
    c.record_turn(s, worker, state)
    return s


def _reply(s, line, state):
    s["state"] = state
    return c._reply(s, line)


def test_llm_question_then_identical_rules_question_is_replaced():
    s = _session_after(Q[1], "₹500", state=c.ASK_EXTRAS)          # LLM asked it (Devanagari shown)
    r = c.guard_repeat(s, _reply(s, Q, c.ASK_EXTRAS), "rules")
    assert r["repeat_suppressed"] and not c.same_question(r["agent_text"], Q[1])
    assert s["turns"][-1]["guarded"] == "cross-path repeat (rules)"


def test_rules_question_then_identical_llm_question_is_replaced():
    q = c.STATES[c.ASK_RATE]["question_hi"]
    s = _session_after(q[0], "pata nahi")
    r = c.guard_repeat(s, _reply(s, (q[0] + "  ", q[1]), c.ASK_RATE), "llm")   # whitespace / punctuation ignored
    assert r["repeat_suppressed"] and r["agent_text"] != q[0]


def test_a_different_question_is_not_suppressed():
    s = _session_after(c.STATES[c.ASK_DAYS]["question_hi"][0], "6 din")
    q = c.STATES[c.ASK_RATE]["question_hi"]
    r = c.guard_repeat(s, _reply(s, q, c.ASK_RATE), "rules")
    assert "repeat_suppressed" not in r and r["agent_text"] == q[0]


def test_the_agent_gets_one_chance_to_reword_then_the_shared_guard_rewords_it():
    """Live smoke test d3b936d: rejecting every repeat made 4 agent turns fail while the worker still
    had not given the rate. First repeat: the agent is asked to reword. Second: accepted, and
    guard_repeat (the one guard for every path) rewords it before it is spoken."""
    import agent
    from tests.agent_script import ScriptedModel, say
    q = c.STATES[c.ASK_RATE]["question_hi"][0]
    s = _session_after(q, "pata nahi")
    s["turns"].pop()
    m = ScriptedModel([[[say(q)], [say(q)]]])
    r = agent.turn(s, "pata nahi", chat=m)
    assert "repeats" in m.seen[0]["error"] and r is not None      # warned once, then accepted
    r = c.guard_repeat(s, r, "agent")
    assert r["repeat_suppressed"] and not c.same_question(r["agent_text"], q)


def test_mixed_paths_through_the_app_never_repeat(monkeypatch):
    """LLM-policy turn, then the rules path asks the same question: the second is rephrased."""
    import agent_llm
    import app as A
    monkeypatch.setattr(A, "agent_audio", lambda *a: (None, None))
    monkeypatch.setattr(agent_llm, "enabled", lambda: True)
    q = c.STATES[c.ASK_RATE]["question_hi"]
    decision = {"action": "ask_slot", "target_slot": "rate", "agent_text": "6 din, theek hai. " + q[0],
                "agent_text_hi": "6 दिन, ठीक है। " + q[1], "extracted": [{"slot": "days", "value": 6,
                                                                          "confidence": "high"}],
                "context_delta": None, "intent": "other", "observations": []}
    calls = iter([decision, None])
    monkeypatch.setattr(agent_llm, "decide", lambda *a, **k: next(calls))
    cl = A.app.test_client()
    sid = cl.post("/turn", json={}).get_json()["session_id"]
    first = cl.post("/turn", json={"session_id": sid, "text": "6 din kaam kiya"}).get_json()
    second = cl.post("/turn", json={"session_id": sid, "text": "pata nahi"}).get_json()   # LLM fails → rules
    assert first["text_source"] == "llm" and second["text_source"] == "rules"
    assert not c.same_question(second["agent_text"], first["agent_text"])


def test_a_new_readback_ending_in_the_same_short_question_is_not_a_repeat():
    """Live run 1: "…833 रुपये (6 दिन का हफ़्ता)। सही है?" then the read-back "…4 दिन, 833 रुपये रोज़ … सही है?"
    The guard replaced the whole read-back; new numbers are new information."""
    prev = "5000 हफ़्ते के — मतलब रोज़ के क़रीब 833 रुपये (6 दिन का हफ़्ता)। सही है?"
    rb = "कन्फ़र्म करता हूँ: 4 दिन, 833 रुपये रोज़, 3000 रुपये एडवांस, 3000 रुपये मिले, 7 घंटे ओवरटाइम 500 रुपये घंटा। सही है?"
    assert not c.same_question(rb, prev)
    s = _session_after(prev, "हाँ, सही है", state=c.CONFIRM)
    r = c.guard_repeat(s, _reply(s, (rb, rb), c.CONFIRM), "agent")
    assert "repeat_suppressed" not in r and r["agent_text"] == rb
