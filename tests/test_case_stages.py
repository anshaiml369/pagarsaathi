"""The three stages of a saved case: Stage 1 on save, Stage 2 when Stage Two opens, Stage 3 at the court draft; the
badge on /cases and on the case page, the explainer above the list, and the ?stage= filter (no JavaScript)."""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402
import database  # noqa: E402
import drafts  # noqa: E402

CASE = ["This week I worked 6 days, ₹700 a day, no advance, nothing received", "yes"]
HI = ["is hafte 6 din kaam kiya, 700 roz, advance nahi, kuch nahi mila", "haan"]


@pytest.fixture
def cl(monkeypatch):
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    return app.app.test_client()


def saved(cl, lines=CASE, lang="en-mix"):
    sid = cl.post("/turn", json={"language": lang}).get_json()["session_id"]
    for t in lines:
        r = cl.post("/turn", json={"session_id": sid, "text": t}).get_json()
    assert r["case_data"]["outstanding"] == 4200
    d = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()
    return sid, d


def badge(page, ref):
    m = re.search(r'data-ref="' + re.escape(ref) + r'" data-stage="(\d)"', page)
    return int(m.group(1)) if m else None


def test_a_saved_case_is_stage_1_on_cases_and_its_page(cl):
    sid, d = saved(cl)
    ref = d["reference_id"]
    assert d["ladder"]["case_stage"] == 1 and d["ladder"]["stage_line"].startswith("This case is at Stage 1.")
    assert database.get_case(sid)["escalation_stage"] == 1
    assert badge(cl.get("/cases").get_data(as_text=True), ref) == 1
    page = cl.get(f"/case/{ref}").get_data(as_text=True)
    assert 'id="case-stage" data-stage="1"' in page and ">Stage 1<" in page


def test_stage_two_then_three_move_the_case_up_and_the_filter_follows(cl):
    sid, d = saved(cl)
    ref = d["reference_id"]
    two = cl.post("/ladder", json={"session_id": sid, "stage": 2}).get_json()
    assert two["escalation_stage"] == 2 and two["ladder"]["case_stage"] == 2
    assert two["ladder"]["stage_line"].startswith("This case is at Stage 2.")
    assert badge(cl.get("/cases").get_data(as_text=True), ref) == 2
    assert 'data-stage="2"' in cl.get(f"/case/{ref}").get_data(as_text=True)
    assert f'data-ref="{ref}"' in cl.get("/cases?stage=2").get_data(as_text=True)
    assert f'data-ref="{ref}"' not in cl.get("/cases?stage=3").get_data(as_text=True)
    three = cl.post("/ladder", json={"session_id": sid, "stage": 3}).get_json()
    assert three["escalation_stage"] == 3 and three["ladder"]["case_stage"] == 3
    assert badge(cl.get("/cases").get_data(as_text=True), ref) == 3
    assert f'data-ref="{ref}"' in cl.get("/cases?stage=3").get_data(as_text=True)
    # never down: Stage Two asked again keeps Stage 3
    cl.post("/ladder", json={"session_id": sid, "stage": 2})
    assert database.get_case(sid)["escalation_stage"] == 3


def test_the_filter_counts_and_stage_1_shows_every_case(cl):
    sid1, d1 = saved(cl)
    sid2, d2 = saved(cl)
    cl.post("/ladder", json={"session_id": sid2, "stage": 2})
    page = cl.get("/cases?stage=1").get_data(as_text=True)
    assert f'data-ref="{d1["reference_id"]}"' in page and f'data-ref="{d2["reference_id"]}"' in page
    two = cl.get("/cases?stage=2").get_data(as_text=True)
    assert f'data-ref="{d1["reference_id"]}"' not in two and f'data-ref="{d2["reference_id"]}"' in two
    assert re.search(r'data-stage-filter="2">Stage 2 \(\d+\)', two) and 'aria-current="page"' in two
    assert cl.get("/cases?stage=9").status_code == 200        # a bad value is All, not an error


@pytest.mark.parametrize("lang,lines,head,s1", [
    ("en-mix", CASE, "The three stages of a case", "Stage 1 — Calculation and message"),
    ("hi", HI, "केस के तीन स्टेज", "स्टेज 1 — हिसाब और मैसेज")])
def test_the_explainer_row_in_english_and_hindi(cl, lang, lines, head, s1):
    saved(cl, lines, lang)
    page = cl.get(f"/cases?lang={lang}").get_data(as_text=True)
    assert head in page and s1 in page and 'id="stage-explain-3"' in page
    assert drafts.stage_words(lang)["note"] in page


def test_the_beta_five_keep_their_own_script_on_the_result_card():
    assert drafts.stage_session(1, "bn") == {"case_stage": 1}
    assert drafts.stage_words("bn") is drafts.STAGE_WORDS["hi"]          # the pages: Hindi, marked unreviewed
    assert set(drafts.STAGE_WORDS) == {"hi", "en-mix", "mr", "gu"}
