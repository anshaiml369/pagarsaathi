"""The language gate: the picker, the toggle and detection only use languages that passed the
live voice check (language_status.json) and that the app fully supports."""
import json

import pytest

import languages


def write_status(tmp_path, monkeypatch, results):
    f = tmp_path / "language_status.json"
    f.write_text(json.dumps({"results": results}))
    monkeypatch.setattr(languages, "STATUS_FILE", str(f))


def test_eleven_languages_and_two_without_a_speaker():
    assert len(languages.LANGS) == 11
    assert [k for k, v in languages.LANGS.items() if not v["tts_speaker"]] == ["ml", "or"]
    assert languages.LANGS["or"]["stt"] == "od-IN"


E2E = {"live_e2e": {"pass": True}}


def test_offered_needs_voice_full_support_and_live_e2e(tmp_path, monkeypatch):
    write_status(tmp_path, monkeypatch, {"hi": {"pass": True, **E2E}, "mr": {"pass": True, **E2E},
                                         "gu": {"pass": True, **E2E}, "bn": {"pass": True}})
    assert [c for c, _ in languages.offered()] == ["hi", "mr", "gu"]   # bn: beta, no live e2e


def test_marathi_dropped_without_a_live_e2e_pass(tmp_path, monkeypatch):
    write_status(tmp_path, monkeypatch, {"hi": {"pass": True, **E2E}, "mr": {"pass": True,
                                         "live_e2e": {"pass": False}}})
    assert [c for c, _ in languages.offered()] == ["hi"]


def test_marathi_dropped_when_its_voice_fails(tmp_path, monkeypatch):
    write_status(tmp_path, monkeypatch, {"hi": {"pass": True, **E2E}, "mr": {"pass": False, **E2E}})
    assert [c for c, _ in languages.offered()] == ["hi"]


def test_no_status_file_means_hindi_only(tmp_path, monkeypatch):
    monkeypatch.setattr(languages, "STATUS_FILE", str(tmp_path / "missing.json"))
    assert languages.offered() == [("hi", "हिन्दी")]


@pytest.fixture()
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    import agent_llm
    import app as app_module
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED", [("hi", "हिन्दी"), ("mr", "मराठी")])
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr"})
    database.init_db()
    return app_module.app.test_client()


def test_picker_shows_only_offered_languages(cl):
    page = cl.get("/").get_data(as_text=True)
    assert 'data-lang="mr"' in page and 'data-lang="bho"' not in page and 'data-lang="bn"' not in page


def test_a_language_not_offered_falls_back_to_hindi(cl):
    r = cl.post("/turn", json={"language": "ml"}).get_json()          # Malayalam: no voice, not offered
    assert r["language"] == "hi"


def test_voice_check_never_calls_without_a_speaker_or_key(cl):
    assert cl.get("/voice-check/ml").get_json()["reason"] == "no_sarvam_tts_speaker"
    assert cl.get("/voice-check/gu").get_json()["error"] == "key not set"
    assert cl.get("/voice-check/xx").status_code == 404


def test_awaiting_e2e_language_is_not_in_picker_and_not_auto_detected(tmp_path, monkeypatch):
    """A language with (a) and (b) but no live pass is reachable only by an explicit language
    on /turn, for its live run: never in the picker, never picked by first-message detection."""
    import agent_llm
    import app as app_module
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED", [("hi", "हिन्दी")])
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi"})
    monkeypatch.setattr(app_module, "E2E_CODES", {"hi", "gu"})
    database.init_db()
    c = app_module.app.test_client()
    assert "ગુજરાતી" not in c.get("/").get_data(as_text=True)
    r = c.post("/turn", json={}).get_json()
    r = c.post("/turn", json={"session_id": r["session_id"], "text": "મારા પગાર પૂરા મળ્યા નથી."}).get_json()
    assert r["language"] == "hi"
    r = c.post("/turn", json={"language": "gu"}).get_json()
    assert r["language"] == "gu"
