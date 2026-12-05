"""The spoken flow: one button, POST /voice, no keyboard. Saaras itself is not called here: each clip in
tests/audio/ is paired with the words the live server's Saaras v4 returned for it (transcripts.json)."""
import hashlib
import io
import json
import pathlib
import re

import pytest

import agent_llm
import app as A
import database
import languages
import providers
import sarvam_tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIO = ROOT / "tests" / "audio"
HEARD = json.loads((AUDIO / "transcripts.json").read_text(encoding="utf-8"))
BY_HASH = {hashlib.sha256((AUDIO / name).read_bytes()).hexdigest(): words for name, words in HEARD.items()}


@pytest.fixture()
def cl(monkeypatch):
    sent = []

    def transcribe(self, audio, mime, language_code, api_key=None):
        sent.append((mime, language_code))
        return BY_HASH[hashlib.sha256(audio).hexdigest()]

    monkeypatch.setattr(providers.SarvamSTT, "transcribe", transcribe)
    monkeypatch.setattr(sarvam_tts, "synthesize", lambda *a, **k: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(A, "env_key", lambda name: "test" if name == "SARVAM_API_KEY" else None)
    client = A.app.test_client()
    client.sent = sent
    return client


def say(client, name, sid="", lang="hi"):
    return client.post("/voice", data={"audio": (io.BytesIO((AUDIO / name).read_bytes()), name, "audio/webm;codecs=opus"),
                                       "session_id": sid, "language": lang, "seconds": "3.0"})


def test_a_hindi_clip_returns_a_transcript_and_moves_on(cl):
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    r = say(cl, "compound_hi_1.webm", sid).get_json()
    assert r["transcript"] == HEARD["compound_hi_1.webm"] and "6" in r["transcript"]
    assert r["facts"]["days"] == 6 and r["state"] == "ASK_RATE" and r["input_source"] == "voice"
    assert {"transcript", "agent_text", "agent_audio_b64", "state", "done", "case"} <= set(r)
    assert cl.sent == [("audio/webm", "hi-IN")]
    sha = hashlib.sha256((AUDIO / "compound_hi_1.webm").read_bytes()).hexdigest()
    assert cl.get("/state?session_id=" + sid).get_json()["turns"][-1]["audio_sha256"] == sha


def test_b_without_a_microphone_the_typing_page_still_works(cl, monkeypatch):
    monkeypatch.setattr(A, "env_key", lambda name: None)
    r = say(cl, "compound_hi_1.webm")                        # no speech-to-text: says so, and the page shows its link
    assert r.status_code == 503 and r.get_json()["voice_error"] == "off"
    page = cl.get("/?mode=text").get_data(as_text=True)
    assert 'id="answer"' in page and 'id="type-link" href="/?mode=text"' in page
    sid = cl.post("/turn", json={"language": "hi"}).get_json()["session_id"]
    assert cl.post("/turn", json={"session_id": sid, "text": "6 din"}).get_json()["facts"]["days"] == 6
    js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "micHelp('mic_blocked')" in js and "const voiceMode = !scripted && !textMode" in js


def test_c_the_picker_shows_exactly_the_verified_languages(cl):
    """Nine voices speak and nine languages have every line translated and a recorded full conversation
    (language_status.json: a live LLM run for four, the built-in rules for the other five). The picker follows the evidence."""
    page = cl.get("/").get_data(as_text=True)
    shown = re.findall(r'class="lang-pick" data-lang="([^"]+)">([^<]+)<', page)
    verified = {v["app_code"]: v["native_name"] for v in providers.LANGUAGE_MAP.values() if v["verified"]}
    assert dict(shown) == verified == {"hi": "हिन्दी", "en-mix": "English", "mr": "मराठी", "gu": "ગુજરાતી", "bn": "বাংলা",
                                       "kn": "ಕನ್ನಡ", "pa": "ਪੰਜਾਬੀ", "ta": "தமிழ்", "te": "తెలుగు"}
    assert "മലയാളം" not in page and "ଓଡ଼ିଆ" not in page and "9 भाषाएँ" in page
    assert [k for k, v in providers.LANGUAGE_MAP.items() if v["reason"] == "no_bulbul_v4_flash_speaker"] == ["ml", "or"]


def test_d_health_counts_come_from_the_evidence(cl):
    h = cl.get("/health").get_json()
    offered = [k for k, v in languages.LANGS.items() if languages.offerable(languages.status().get(k, {}), v)]
    assert h["languages_verified"] == len(offered) == 9
    assert h["languages_voice_checked"] == 9 and h["languages_supported"] == 11
    assert h["stt_providers"] == ["sarvam"] and h["tts_providers"] == ["sarvam"]        # no empty slot is listed
    assert len(providers.BHASHINI_LANGUAGES) == 22
    assert not any(v["verified"] or v["provider"] for v in providers.BHASHINI_LANGUAGES.values())


@pytest.mark.parametrize("lang", ["hi", "en-mix"])
def test_e_the_compound_case_entirely_by_voice(cl, lang):
    sid, r = "", None
    for i in range(1, 6):
        r = say(cl, f"compound_{lang}_{i}.webm", sid, lang).get_json()
        sid = r["session_id"]
    assert r["case"]["expected"] == 8498 and r["case"]["outstanding"] == 5498
    case_hash = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()["case_hash"]
    sealed = json.loads(database.get_case(sid)["case_json"])
    assert case_hash and [bool(t.get("audio_sha256")) for t in sealed["transcript"] if t["worker"]] == [True] * 5
