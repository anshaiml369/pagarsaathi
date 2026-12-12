"""/verify/<ref>: public, read-only hash check of a saved case; the QR on the case page and the PDF."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: E402
import database  # noqa: E402
import verify  # noqa: E402

LINES = ["This week I worked 6 days", "They pay me ₹5,000 a week", "6", "7 hours overtime at ₹500 per hour",
         "I took ₹3,000 advance, I got nothing else", "Yes"]


@pytest.fixture
def saved(monkeypatch):
    monkeypatch.setattr(app, "is_eval_request", lambda: True)
    cl = app.app.test_client()
    sid = cl.post("/turn", json={"language": "en-mix", "mode": "scripted"}).get_json()["session_id"]
    for t in LINES:
        cl.post("/turn", json={"session_id": sid, "text": t, "mode": "scripted"})
    ref = cl.post("/actions", json={"session_id": sid, "actions": ["save"]}).get_json()["reference_id"]
    return cl, ref, database.get_by_reference_public(ref)


def test_untouched_record_is_authentic_with_both_hashes(saved):
    cl, ref, row = saved
    page = cl.get(f"/verify/{ref}?k={row['case_hash'][:12]}").get_data(as_text=True)
    assert "Record authentic and untampered" in page and "₹5,498" in page
    assert f"Stored hash: {row['case_hash']}" in page and f"Recomputed: {row['case_hash']}" in page


def test_without_the_key_no_amounts_or_hashes(saved):
    cl, ref, row = saved
    page = cl.get(f"/verify/{ref}").get_data(as_text=True)
    assert "Record authentic and untampered" in page and ref in page
    assert "₹5,498" not in page and row["case_hash"] not in page
    assert "₹5,498" not in cl.get(f"/verify/{ref}?k=000000000000").get_data(as_text=True)


def test_a_changed_amount_is_a_mismatch(saved):
    cl, ref, row = saved
    tampered = row["case_json"].replace("5498", "3498")
    assert tampered != row["case_json"]
    with database.connect() as conn:           # the test's own temporary database
        conn.execute("UPDATE wage_cases SET case_json = ? WHERE reference_id = ?", (tampered, ref))
    page = cl.get(f"/verify/{ref}?k={row['case_hash'][:12]}").get_data(as_text=True)
    assert "Hash mismatch — record has been altered" in page
    assert verify.check(database.get_by_reference_public(ref))[1] != verify.check(database.get_by_reference_public(ref))[2]


def test_unknown_reference_is_a_clean_404():
    r = app.app.test_client().get("/verify/PS-2099-9999")
    assert r.status_code == 404 and "No saved case" in r.get_data(as_text=True)


def test_case_page_has_button_and_qr(saved):
    cl, ref, row = saved
    page = cl.get(f"/case/{ref}").get_data(as_text=True)
    assert 'id="verify-link"' in page and 'target="_blank"' in page and "Verify this record" in page
    assert 'id="verify-qr" src="data:image/png;base64,' in page
    assert f"https://pagarsaathi.up.railway.app/verify/{ref}?k={row['case_hash'][:12]}" in page


def test_pdf_has_the_qr_above_the_case_id(saved):
    cl, ref, row = saved
    pdf = cl.get(f"/case/{ref}/portfolio.pdf").data
    import pymupdf
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    page = doc[0]
    assert page.get_images()
    text = page.get_text()
    assert text.index("Scan to verify") < text.index("Case ID:")
    img_y = page.get_image_rects(page.get_images()[0][0])[0].y0
    assert img_y < page.search_for("Case ID:")[0].y0
