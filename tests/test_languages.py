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


def test_offered_needs_a_pass_and_full_support(tmp_path, monkeypatch):
    write_status(tmp_path, monkeypatch, {"hi": {"pass": True}, "mr": {"pass": True},
                                         "gu": {"pass": True}, "bn": {"pass": True}})
    assert [c for c, _ in languages.offered()] == ["hi", "mr"]      # gu: no lines; bn: beta


def test_marathi_dropped_when_its_voice_fails(tmp_path, monkeypatch):
    write_status(tmp_path, monkeypatch, {"hi": {"pass": True}, "mr": {"pass": False}})
    assert [c for c, _ in languages.offered()] == ["hi"]


def test_no_status_file_means_hindi_only(tmp_path, monkeypatch):
    monkeypatch.setattr(languages, "STATUS_FILE", str(tmp_path / "missing.json"))
    assert languages.offered() == [("hi", "हिंदी")]


@pytest.fixture()
def cl(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "t.db"))
    import agent_llm
    import app as app_module
    monkeypatch.setattr(app_module, "env_key", lambda name: None)
    monkeypatch.setattr(agent_llm, "enabled", lambda: False)
    monkeypatch.setattr(app_module, "OFFERED", [("hi", "हिंदी"), ("mr", "मराठी")])
    monkeypatch.setattr(app_module, "OFFERED_CODES", {"hi", "mr"})
    database.init_db()
    return app_module.app.test_client()


def test_picker_shows_only_offered_languages(cl):
    page = cl.get("/").get_data(as_text=True)
    assert 'value="mr"' in page and 'value="bho"' not in page and 'value="bn"' not in page


def test_a_language_not_offered_falls_back_to_hindi(cl):
    r = cl.post("/turn", json={"language": "bn"}).get_json()
    assert r["language"] == "hi"


def test_voice_check_never_calls_without_a_speaker_or_key(cl):
    assert cl.get("/voice-check/ml").get_json()["reason"] == "no_sarvam_tts_speaker"
    assert cl.get("/voice-check/gu").get_json()["error"] == "key not set"
    assert cl.get("/voice-check/xx").status_code == 404
