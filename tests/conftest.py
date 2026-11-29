"""Each test starts with an empty rate-limit window: the app allows 120 turns per visitor per
10 minutes, and the whole suite runs as one visitor (127.0.0.1)."""
import pytest


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    import app
    with app.RATE_LOCK:
        app.RATE_HITS.clear()
    yield
