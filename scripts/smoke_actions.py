"""Browser smoke test of the three actions (Playwright, Chromium).

python3 scripts/smoke_actions.py <base_url> <out.json> [en-overtime|en] [--rules]

Chooses English, types each worker line (as Wispr Flow would), ticks all three actions, presses
Do it inside page.expect_popup() and records the popup URL, then opens /cases and /case/<ref> and
copies the complaint draft. If the browser blocks the popup the result says
popup_blocked_by_automation=true. Each line is sent once; nothing is retried.
"""
import json
import sys
import time

from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

LINES = {
    # the overtime conversation (tests/test_compound_rate.py), in English
    "en-overtime": ["This week I worked four days, and 2 days of overtime.", "₹500 per hour for overtime.",
                    "In overtime I worked 7 hours in all.", "Yes, I took about 3,000 rupees from them in between.",
                    "That money was cut from my wages.", "I told you, I received ₹3,000.",
                    "They give me about ₹5,000 a week."],
    # the on-camera case (docs/RECORD.md): ₹5,000 (a full week) + 7 × ₹500 − ₹3,000 = ₹5,500
    "en-compound": ["This week I worked 6 days.", "They pay me ₹5,000 a week.",
                    "I also did 7 hours of overtime at ₹500 per hour.",
                    "I took ₹3,000 advance. I got nothing else."],
    "en": ["I worked 5-6 months, 5 days a week.", "700 per day.", "No advance.", "90,300 received.", "Yes."],
}


def dump(log, out_path):
    json.dump(log, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def main(base, out_path, which="en-overtime", rules=False):
    log = {"base": base, "lines": which, "turns": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        if rules:
            # the built-in rules on the live server: no LLM and no Sarvam calls (mode=scripted on /turn)
            def to_rules(route):
                body = json.loads(route.request.post_data or "{}")
                route.continue_(post_data=json.dumps({**body, "mode": "scripted"}))
            page.route("**/turn", to_rules)
        log["path"] = "rules (mode=scripted on /turn)" if rules else "live LLM"
        page.goto(base + "/?mode=text", wait_until="domcontentloaded")
        with page.expect_response(lambda r: r.url.endswith("/turn"), timeout=60000) as first:
            page.click('.lang-pick[data-lang="en-mix"]')
        log["opening"] = first.value.json().get("agent_text")
        time.sleep(0.6)
        pending = list(LINES[which])
        said_yes = said_none = False
        while not page.is_visible("#actions"):
            last_state = log["turns"][-1]["state"] if log["turns"] else None
            if pending:
                text = pending.pop(0)
            elif last_state == "CONFIRM" and not said_yes:
                text, said_yes = "Yes.", True          # the read-back: one yes, never a resent line
            elif which == "en-compound" and not said_none:
                text, said_none = "No, nothing else.", True   # docs/RECORD.md step 6: one extra answer, once
            else:
                log["stopped"] = f"lines used up at state {last_state}; nothing is resent"
                dump(log, out_path)
                raise SystemExit(log["stopped"])
            page.fill("#answer", text)
            with page.expect_response(lambda r: r.url.endswith("/turn"), timeout=60000) as resp:
                page.click("#continue")
            data = resp.value.json()
            log["session_id"] = data.get("session_id")
            time.sleep(0.6)
            log["turns"].append({"worker": text, "agent": data.get("agent_text"), "state": data.get("state"),
                                 "speak_text": data.get("speak_text"), "voice_lang": data.get("voice_lang"),
                                 "text_source": data.get("text_source"), "agent_failure": data.get("agent_failure"),
                                 "facts": data.get("facts"), "extras": data.get("extras"),
                                 "outstanding": (data.get("case_data") or {}).get("outstanding")})
            dump(log, out_path)
        time.sleep(2.0)                                # the card counts up to the amount
        log["outstanding_on_card"] = page.inner_text("#outstanding")
        log["message_box"] = page.input_value("#act-text")
        if "--say-actions" in sys.argv:
            # BUG 4: the worker says which actions, once; the boxes are ticked from that, never a menu
            page.fill("#answer", "Do three of them")
            with page.expect_response(lambda r: r.url.endswith("/turn"), timeout=60000) as resp:
                page.click("#continue")
            data = resp.value.json()
            time.sleep(0.6)
            log["say_actions"] = {"worker": "Do three of them", "agent": data.get("agent_text"),
                                  "speak_text": data.get("speak_text"), "voice_lang": data.get("voice_lang"),
                                  "actions_checked": data.get("actions_checked"),
                                  "ticked_on_page": [b for b in ("message", "complaint", "save")
                                                     if page.is_checked(f"#act-{b}")]}
            dump(log, out_path)
        for box in ("#act-message", "#act-complaint", "#act-save"):
            page.check(box)
        log["popup_blocked_by_automation"] = False
        try:
            with page.expect_popup(timeout=8000) as pop:
                page.click("#do-it")
            popup = pop.value
            log["popup_url"] = popup.url
            log["popup_url_opened"] = popup.url
        except PWTimeout:
            log["popup_blocked_by_automation"] = True
        log["page_popup_record"] = page.evaluate("window.__waPopup || null")
        if log["page_popup_record"] and not log.get("popup_url"):
            log["popup_url"] = log["page_popup_record"]["url"]
        page.wait_for_selector("#act-status li", timeout=30000)
        time.sleep(1.0)
        log["status_lines"] = page.eval_on_selector_all("#act-status li", "els => els.map(e => e.textContent)")
        log["draft_on_page"] = page.inner_text("#draft") if page.is_visible("#draft") else None
        # BUG 1: clipboard, then the worker comes back to the tab: the bar, then "Yes, sent"
        log["clipboard_has_message"] = page.evaluate("() => navigator.clipboard.readText()") == log["message_box"].strip()
        log["toast"] = page.inner_text("#toast-text")
        page.evaluate("""() => { Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
                                 document.dispatchEvent(new Event('visibilitychange')); }""")
        page.wait_for_selector("#sent-bar", timeout=5000)
        log["sent_bar"] = page.inner_text("#sent-bar")
        with page.expect_response(lambda r: r.url.endswith("/mark-sent"), timeout=30000) as m:
            page.click("#sent-yes")
        log["mark_sent_status"] = m.value.status
        page.wait_for_selector("#sent-marked", timeout=10000)
        log["sent_marked"] = page.inner_text("#sent-marked")
        page.screenshot(path=out_path.replace(".json", ".png"), full_page=True)
        page.goto(base + "/cases", wait_until="domcontentloaded")
        refs = page.eval_on_selector_all("article.case-row", "els => els.map(e => e.dataset.ref)")
        log["cases_refs"] = refs
        ref = refs[0] if refs else None
        if ref:
            page.goto(f"{base}/case/{ref}", wait_until="domcontentloaded")
            log["case_ref"] = ref
            log["case_page_hash16"] = page.inner_text("#case-hash")
            log["case_page_draft"] = page.inner_text("#case-draft")
            log["case_page_outstanding"] = page.inner_text("dl.nums").split("\n")[-1]
        browser.close()
    dump(log, out_path)
    print(json.dumps({k: log.get(k) for k in ("outstanding_on_card", "say_actions", "popup_blocked_by_automation",
                                               "status_lines", "clipboard_has_message", "sent_bar", "sent_marked",
                                               "cases_refs", "case_page_hash16")},
                     ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "en-overtime", "--rules" in sys.argv)
