"""BUG 1 browser check (Playwright, Chromium), on a local keyless server started in this process (rules
path, no LLM, no Sarvam). For each chosen language: run the A1 case, tick only the WhatsApp message, press
Do it, then read the clipboard, simulate the worker coming back to the tab (visibilitychange) and read the
confirmation bar. In English, also tap "Yes, sent" and read the marked line; screenshot the English bar.

python3 scripts/check_wa_confirm.py <out.json> <screenshot.png>
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATABASE_PATH", "/tmp/ps_wa_confirm.db")
from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

import agent_llm  # noqa: E402
import app as app_module  # noqa: E402

app_module.env_key = lambda name: None          # keyless: rules path and browser voice only
agent_llm.enabled = lambda: False
app_module.database.DB_PATH = os.environ["DATABASE_PATH"]
app_module.database.init_db()
LINES = ["I worked 5-6 months, 5 days a week.", "700 per day.", "No advance.", "90,300 received.", "Yes."]
RETURN = """() => { Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
                    document.dispatchEvent(new Event('visibilitychange')); }"""


def run(page, base, lang, log, shot=None):
    page.goto(base + "/?mode=text", wait_until="domcontentloaded")
    page.click(f'.lang-pick[data-lang="{lang}"]')
    page.wait_for_selector("#answer")
    for text in LINES:
        if page.is_visible("#actions"):
            break
        page.fill("#answer", text)
        with page.expect_response(lambda r: r.url.endswith("/turn")):
            page.click("#continue")
        time.sleep(0.3)
    out = {"reached_actions": page.is_visible("#actions"), "outstanding": page.inner_text("#outstanding")}
    if not out["reached_actions"]:
        log[lang] = out
        return
    page.evaluate("() => { ['act-complaint','act-save'].forEach(i => document.getElementById(i).checked = false);"
                  " document.getElementById('act-message').checked = true; }")
    message = page.input_value("#act-text").strip()
    with page.expect_popup() as pop:
        page.click("#do-it")
    pop.value.close()
    time.sleep(0.5)
    out["clipboard_has_message"] = page.evaluate("() => navigator.clipboard.readText()") == message
    out["toast"] = page.inner_text("#toast-text")
    page.evaluate(RETURN)
    page.wait_for_selector("#sent-bar")
    out["bar"] = page.inner_text("#sent-bar")
    if shot:
        page.locator("#actions").screenshot(path=shot)
        with page.expect_response(lambda r: r.url.endswith("/mark-sent")) as m:
            page.click("#sent-yes")
        out["mark_sent_status"] = m.value.status
        page.wait_for_selector("#sent-marked")
        out["marked"] = page.inner_text("#sent-marked")
    log[lang] = out


def main(out_path, shot):
    server = make_server("127.0.0.1", 5097, app_module.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base, log = "http://127.0.0.1:5097", {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for lang in ("en-mix", "hi", "mr", "gu"):
                ctx = browser.new_context(permissions=["clipboard-read", "clipboard-write"], viewport={"width": 420, "height": 900})
                run(ctx.new_page(), base, lang, log, shot if lang == "en-mix" else None)
                ctx.close()
            browser.close()
    finally:
        server.shutdown()
        json.dump(log, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
