"""The spoken flow in a real browser, with no keyboard (Playwright, Chromium).

python3 scripts/voice_check.py <base_url> <out_dir> [hi|en-mix] [--rules]

Each clip in tests/audio/ is played into the page's own microphone code (getUserMedia returns the clip as a
live stream), so the recorder, the silence detector, the upload, POST /voice and the spoken reply all run.
Only taps are used. Each clip is sent once. --rules sends mode=scripted: real speech-to-text, then the
built-in rules, with no LLM call and no new voice clip.
"""
import base64
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

AUDIO = pathlib.Path(__file__).resolve().parent.parent / "tests" / "audio"
MIC = """
navigator.mediaDevices.getUserMedia = async () => {
  const ctx = new AudioContext();
  const bytes = Uint8Array.from(atob(window.__clip), (c) => c.charCodeAt(0));
  const src = ctx.createBufferSource();
  src.buffer = await ctx.decodeAudioData(bytes.buffer);
  const out = ctx.createMediaStreamDestination();
  src.connect(out);
  src.start(ctx.currentTime + 0.4);
  return out.stream;
};
window.__spoken = [];
const play = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () {
  if (!this.src.startsWith('data:audio/wav')) window.__spoken.push(this.src.slice(0, 22));
  return play.call(this);
};
"""
RULES = """
const send = window.fetch;
window.fetch = (url, o) => {
  if (o && o.body instanceof FormData) o.body.append('mode', 'scripted');
  else if (String(url).endsWith('/turn')) o = { ...o, body: JSON.stringify({ ...JSON.parse(o.body), mode: 'scripted' }) };
  return send(url, o);
};
"""
FIELDS = """() => [...document.querySelectorAll('input, textarea, [contenteditable]')].filter((e) => {
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  return e.type !== 'checkbox' && r.width > 1 && r.height > 1 && s.display !== 'none' && s.visibility !== 'hidden' && s.opacity !== '0';
}).map((e) => e.id)"""


def main(base, out_dir, lang="hi", rules=False):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log = {"base": base, "language": lang, "path": "rules" if rules else "live", "turns": [], "text_fields_seen": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        page = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True).new_page()
        page.add_init_script(MIC + (RULES if rules else ""))
        page.goto(base + "/", wait_until="domcontentloaded")
        log["languages_shown"] = page.eval_on_selector_all(".lang-pick", "b => b.map((x) => x.textContent)")
        page.screenshot(path=str(out / "1_picker.png"))
        with page.expect_response(lambda r: r.url.endswith("/turn"), timeout=60000) as first:
            page.click(f'.lang-pick[data-lang="{lang}"]')
        log["greeting"] = first.value.json()["agent_text"]
        page.wait_for_timeout(800)
        log["button"] = page.eval_on_selector("#bolo", "e => [e.offsetWidth, e.offsetHeight]")
        data = {}
        for i in range(1, 8):
            clip = AUDIO / f"compound_{lang}_{min(i, 5)}.webm"          # after clip 4 the only answer left is "yes"
            page.evaluate("c => { window.__clip = c }", base64.b64encode(clip.read_bytes()).decode())
            log["text_fields_seen"] += page.evaluate(FIELDS)
            with page.expect_response(lambda r: r.url.endswith("/voice"), timeout=90000) as got:
                page.click("#bolo")                                     # one tap; silence ends the answer
                page.wait_for_selector('#bolo[data-state="recording"]')
                page.wait_for_timeout(300)
                if i == 1:
                    page.screenshot(path=str(out / "2_recording.png"))
            data = got.value.json()
            log["turns"].append({"worker": data.get("transcript"), "agent": data.get("agent_text"), "state": data.get("state"),
                                 "by": data.get("text_source"), "voice": data.get("audio_source"),
                                 "clip_in_reply": bool(data.get("agent_audio_b64")), "stopped_by": page.evaluate("window.__pttStop"),
                                 "audio_sha256": (data.get("audio_sha256") or "")[:12], "error": data.get("error")})
            page.wait_for_timeout(700)
            if data.get("error") or data.get("case"):
                break
            if i >= 5 and data.get("state") != "CONFIRM":
                break                                                   # something else was asked: stop, never guess
        page.wait_for_timeout(1500)
        log["text_fields_seen"] += page.evaluate(FIELDS)
        page.screenshot(path=str(out / "3_result.png"), full_page=True)
        log["outstanding"] = (data.get("case") or {}).get("outstanding")
        log["on_screen"] = page.inner_text("#outstanding")
        log["replies_played"] = len(page.evaluate("window.__spoken"))
        log["cost_estimate"] = data.get("cost_estimate")
        browser.close()
    (out / f"voice_check_{lang}.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(*a[:3], rules="--rules" in sys.argv)
