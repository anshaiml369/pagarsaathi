"""The browser demo /?mode=scripted plays the SCRIPT array in static/app.js through POST /turn with mode
"scripted" (built-in rules, no LLM). It must end at the compound case's ₹5,500 in each of the four chosen
languages, and scripts/make_demo_audio.py must hold the same lines."""
import json
import os
import re

import pytest

import app as A
from scripts import make_demo_audio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def page_script():
    js = open(os.path.join(ROOT, "static", "app.js"), encoding="utf-8").read()
    body = re.search(r"const SCRIPT = \[(.*?)\];", js, re.S).group(1)
    return [json.loads('"' + s.replace('"', '\\"') + '"') for s in re.findall(r"'([^']*)'", body)]


def test_the_audio_script_matches_the_page():
    assert page_script() == make_demo_audio.WORKER_LINES


@pytest.mark.parametrize("lang", ["hi", "en-mix", "mr", "gu"])
def test_the_scripted_page_ends_at_5500(lang):
    cl = A.app.test_client()
    r = cl.post("/turn", json={"language": lang, "mode": "scripted"}).get_json()
    sid = r["session_id"]
    for line in page_script():
        r = cl.post("/turn", json={"session_id": sid, "text": line, "mode": "scripted"}).get_json()
    assert r["case_data"]["outstanding"] == 5500
