"""Voice check for every language in languages.LANGS, run against the LIVE app: the claim is the test.

For each language with a documented Bulbul speaker, call GET <live>/voice-check/<code> once. The
live app (which holds the Sarvam key; this script never sees it) speaks that language's fixed
sentence with its speaker. Pass = HTTP 200 AND more than 2000 bytes of audio AND no error.
Malayalam and Odia have no documented speaker: they are recorded with that reason and not called.

Writes language_status.json, which decides what the language picker offers (languages.offered()).
Speech-to-text is not tested here: the app never receives audio (Wispr Flow types the words).

    python3 verify_languages.py [base_url]
"""
import datetime
import json
import sys
import urllib.error
import urllib.request

from languages import LANGS, STATUS_FILE

LIVE = "https://pagarsaathi.up.railway.app"


def check(base, code):
    try:
        with urllib.request.urlopen(f"{base}/voice-check/{code}", timeout=30) as r:
            status, body = r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return {"pass": False, "http": e.code, "bytes": 0, "error": f"HTTP {e.code}"}
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        return {"pass": False, "http": None, "bytes": 0, "error": type(e).__name__}
    size, err = int(body.get("bytes") or 0), body.get("error")
    return {"pass": status == 200 and size > 2000 and not err, "http": status, "bytes": size,
            "speaker": body.get("speaker"), "language_code": body.get("language_code"), "error": err}


def main():
    base = (sys.argv[1] if len(sys.argv) > 1 else LIVE).rstrip("/")
    try:                                       # live end-to-end results are recorded by hand per run
        old = json.load(open(STATUS_FILE, encoding="utf-8")).get("results", {})
    except (OSError, ValueError):
        old = {}
    results = {}
    for code, lang in LANGS.items():
        if not lang["tts_speaker"]:
            results[code] = {"pass": False, "reason": "no_sarvam_tts_speaker"}
        else:
            results[code] = check(base, code)
        r = results[code]
        r["app_support"] = lang["app_support"]
        if "live_e2e" in old.get(code, {}):
            r["live_e2e"] = old[code]["live_e2e"]
        print(f"{code:6} {lang['name']:10} pass={r['pass']!s:5} http={r.get('http')} "
              f"bytes={r.get('bytes', '-')} {r.get('error') or r.get('reason') or ''}")
    out = {"generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "backend": "live-railway", "base_url": base, "results": results}
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{sum(r['pass'] for r in results.values())} of {len(results)} pass -> language_status.json")


if __name__ == "__main__":
    main()
