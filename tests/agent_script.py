"""A scripted stand-in for the LLM in agent tests: it returns the tool calls a correct model would
make, one round at a time. Everything after the tool call (validation, memory, derivation, maths,
read-back, repeat guard, voice) is the real code. This mocks the MODEL, not the business logic."""
import json


class ScriptedModel:
    def __init__(self, turns):
        self.turns = [list(t) for t in turns]      # per worker turn: a list of rounds; a round = [(tool, args)]
        self.rounds = None
        self.calls = 0
        self.seen = []                             # every tool result the agent loop sent back

    def next_turn(self):
        self.rounds = self.turns.pop(0)

    def __call__(self, messages, final=False):
        self.final_calls = getattr(self, "final_calls", 0) + bool(final)
        if messages and messages[-1]["role"] == "tool":
            self.seen += [json.loads(m["content"]) for m in messages if m["role"] == "tool"][-8:]
        if self.rounds is None or not self.rounds:
            self.next_turn()
        rnd = self.rounds.pop(0)
        self.calls += 1
        calls = [{"id": f"c{self.calls}_{i}", "type": "function",
                  "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}
                 for i, (name, args) in enumerate(rnd)]
        if not self.rounds:
            self.rounds = None
        return {"role": "assistant", "content": None, "tool_calls": calls}, {"prompt_tokens": 100,
                                                                             "completion_tokens": 20}


def say(reply, ready=False, hi=None, summary="next step"):
    return ("respond", {"reply": reply, "reply_devanagari": hi or reply, "ready_for_readback": ready,
                        "summary": summary})


def fact(kind, value, quote, **kw):
    return ("record_fact", {"kind": kind, "value": value, "quote": quote, **kw})
