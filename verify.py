"""Public, read-only check of a saved case: is the stored record still the one that was sealed?

/verify/<reference_id> recomputes SHA-256 over the stored canonical JSON and compares it with the stored hash.
Reference ids are sequential, so the details (amounts, dates, actions, hashes) are shown only with ?k=<the first
12 characters of the case hash>, which the QR code on the case page and the PDF carries. Without it, the page
shows the verdict, the reference, the stage and the date only. Nothing here writes to the database.
"""
import base64
import hashlib
import hmac
import io
import os

KEY_LEN = 12


def base_url():
    return (os.getenv("PUBLIC_URL") or "https://pagarsaathi.up.railway.app").rstrip("/")


def url(row):
    return f"{base_url()}/verify/{row['reference_id']}?k={(row.get('case_hash') or '')[:KEY_LEN]}"


def check(row):
    """(authentic, stored_hash, recomputed_hash)."""
    stored = row.get("case_hash") or ""
    text = row.get("case_json") or ""
    recomputed = hashlib.sha256(text.encode("utf-8")).hexdigest() if text else ""
    return bool(text and stored and hmac.compare_digest(recomputed, stored)), stored, recomputed


def key_ok(row, k):
    stored = (row.get("case_hash") or "")[:KEY_LEN]
    return bool(k and stored) and hmac.compare_digest(str(k)[:KEY_LEN], stored)


def qr_png(text):
    import qrcode
    img = qrcode.make(text, box_size=6, border=2)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def qr_data_uri(text):
    return "data:image/png;base64," + base64.b64encode(qr_png(text)).decode()


# the case page's button, in the case's language (the page is held to one script, lock.py)
BUTTON = {"hi": "यह रिकॉर्ड जाँचें", "mr": "हा रेकॉर्ड तपासा", "gu": "આ રેકોર્ડ ચકાસો"}


def button(lang):
    return BUTTON.get(lang, "Verify this record")
