"""Fix 1: India Labourline is 1800-833-9020 (tel:18008339020) in the complaint draft and the UI. The old
number (1800 1800 999, Aajeevika Bureau's own Labour Line) and the police number appear nowhere in the app;
the README names the old number once, to say whose it is."""
import pathlib

import audit
import drafts

ROOT = pathlib.Path(__file__).resolve().parent.parent
OLD = ("1800 1800 999", "1800-1800-999", "18001800999", "19" + "16")
APP_FILES = [p for pat in ("*.py", "templates/*", "static/*.js", "static/*.html", "prompts/*") for p in ROOT.glob(pat)
             if p.is_file()]


def test_complaint_draft_names_1800_833_9020_in_every_language():
    case = {"days": 6, "rate": 700, "advance": 0, "payments": 0, "expected": 4200, "received": 0, "outstanding": 4200}
    for lang in ("hi", "en-mix", "mr", "gu"):
        draft = drafts.complaint(case, lang, "ab" * 32, saved=True)
        assert "1800-833-9020" in draft and not any(o in draft for o in OLD)
    assert audit.LABOURLINE == "1800-833-9020"


def test_the_ui_dials_18008339020():
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    assert 'href="tel:18008339020"' in html and "1800-833-9020" in html


def test_no_old_number_anywhere_in_the_app():
    hits = [(p.name, o) for p in APP_FILES for o in OLD if o in p.read_text(encoding="utf-8", errors="ignore")]
    assert not hits, hits


def test_readme_says_whose_the_old_number_is():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "1800-833-9020" in readme and "Aajeevika Bureau's own Labour Line" in readme
