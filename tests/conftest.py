"""Each test starts with an empty rate-limit window: the app allows 120 turns per visitor per
10 minutes, and the whole suite runs as one visitor (127.0.0.1)."""
import pytest


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    import app
    with app.RATE_LOCK:
        app.RATE_HITS.clear()
    yield


@pytest.fixture(autouse=True)
def _feedback_to_tmp(tmp_path, monkeypatch):
    """The failure review queue goes to a temp file in tests, never the real one."""
    monkeypatch.setenv("FEEDBACK_PATH", str(tmp_path / "feedback.jsonl"))
    yield


@pytest.fixture(autouse=True)
def _agent_off_by_default(monkeypatch):
    """No test reaches a real model: the tool-using agent is off unless a test turns it on with a
    scripted model (tests/test_agent.py)."""
    monkeypatch.setenv("PAGARSAATHI_AGENT", "off")
    yield


@pytest.fixture(autouse=True)
def _db_to_tmp(tmp_path, monkeypatch):
    """Every test writes to its own SQLite file, never the repo's pagarsaathi.db."""
    import database
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "auto.db"))
    database.init_db()
    yield


@pytest.fixture(autouse=True)
def _agentic_off_by_default(monkeypatch):
    """The agentic layer (agentic.py) makes a real model call; tests turn it on only with a scripted model
    (tests/test_agentic.py)."""
    monkeypatch.setenv("PAGARSAATHI_AGENTIC", "off")
    yield
