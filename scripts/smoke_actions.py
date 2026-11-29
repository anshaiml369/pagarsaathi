"""Browser smoke test of the three actions (Playwright, Chromium).

python3 scripts/smoke_actions.py <base_url> <out.json> [--lines en-overtime|en]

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
    "en": ["I worked 5-6 months, 5 days a week.", "700 per day.", "No advance.", "90,300 received.", "Yes."],
}


def main(base, out_path, which="en-overtime"):
    log = {"base": base, "lines": which, "turns": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        page.goto(base + "/", wait_until="domcontentloaded")
        page.click('.lang-pick[data-lang="en-mix"]')
        page.wait_for_function("document.getElementById('agent-text').textContent.trim().length > 0")
        pending = list(LINES[which])
        guard = 0
        while guard < 14:
            guard += 1
            if page.is_visible("#actions"):
                break
            if not pending:
                # the read-back: say yes once (never resend a worker line)
                text = "Yes."
            else:
                text = pending.pop(0)
            page.fill("#answer", text)
            with page.expect_response(lambda r: r.url.endswith("/turn"), timeout=60000) as resp:
                page.click("#continue")
            data = resp.value.json()
            time.sleep(0.6)
            log["turns"].append({"worker": text, "agent": data.get("agent_text"), "state": data.get("state"),
                                 "outstanding": (data.get("case_data") or {}).get("outstanding")})
            if text == "Yes." and not pending and page.is_visible("#actions"):
                break
        log["outstanding_on_card"] = page.inner_text("#outstanding")
        log["message_box"] = page.input_value("#act-text")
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
    json.dump(log, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({k: log.get(k) for k in ("outstanding_on_card", "popup_blocked_by_automation", "popup_url",
                                               "status_lines", "cases_refs", "case_page_hash16")},
                     ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "en-overtime")
