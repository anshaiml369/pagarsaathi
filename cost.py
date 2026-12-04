"""Per-conversation cost estimate in rupees (Fix 5, for the viability slide): LLM tokens the agent and
the policy used, plus the characters sent to Sarvam for new voice clips (cached clips cost nothing).

Rates are published list prices; the dollar-rupee rate is an assumption (USD_INR, default 85).
  - OpenAI gpt-4.1: $2.00 per 1M input tokens, $8.00 per 1M output tokens (OpenAI pricing page).
  - Sarvam Saaras v4 speech-to-text: ₹0.49 a minute, billed per second (docs.sarvam.ai pricing, 2026-12-04).
  - Sarvam Bulbul v4 Flash text-to-speech: ₹2 per 1,000 characters, pay-as-you-go (docs.sarvam.ai pricing).
"""
import os

LLM_USD_PER_M = {"input": 2.00, "output": 8.00}      # gpt-4.1
STT_INR_PER_MIN = 0.49
TTS_INR_PER_1K_CHARS = 2.00                          # Bulbul v4 Flash
USD_INR_DEFAULT = 85.0                               # assumption; override with USD_INR


def usd_inr():
    try:
        return float(os.getenv("USD_INR") or USD_INR_DEFAULT)
    except ValueError:
        return USD_INR_DEFAULT


def meter(session):
    return session.setdefault("cost_meter", {"llm_input_tokens": 0, "llm_output_tokens": 0, "tts_chars": 0})


def add_llm(session, input_tokens=0, output_tokens=0):
    m = meter(session)
    m["llm_input_tokens"] += int(input_tokens or 0)
    m["llm_output_tokens"] += int(output_tokens or 0)


def add_tts(session, chars):
    meter(session)["tts_chars"] += int(chars or 0)


def add_stt(session, seconds):
    """Seconds of speech as the page measured them (a recording is at most 30 seconds)."""
    try:
        seconds = min(30.0, max(0.0, float(seconds or 0)))
    except ValueError:
        seconds = 0.0
    m = meter(session)
    m["stt_seconds"] = round(m.get("stt_seconds", 0) + seconds, 1)


def estimate(session):
    """{tokens, characters, ₹ for each part, ₹ total} for this conversation so far."""
    m = dict(meter(session))
    llm_usd = (m["llm_input_tokens"] * LLM_USD_PER_M["input"] + m["llm_output_tokens"] * LLM_USD_PER_M["output"]) / 1e6
    llm_inr = llm_usd * usd_inr()
    tts_inr = m["tts_chars"] / 1000 * TTS_INR_PER_1K_CHARS
    stt_inr = m.get("stt_seconds", 0) / 60 * STT_INR_PER_MIN
    return {**m, **({"stt_inr": round(stt_inr, 2)} if stt_inr else {}), "llm_inr": round(llm_inr, 2), "tts_inr": round(tts_inr, 2), "total_inr": round(llm_inr + tts_inr + stt_inr, 2),
            "usd_inr": usd_inr(), "rates": "gpt-4.1 $2/$8 per 1M tokens; Sarvam ₹2 per 1,000 characters"}
