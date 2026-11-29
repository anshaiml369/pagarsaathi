"""Phase 24 gate: every line of PITCH_DECK.md that states a number carries a label.
Headings, URLs and code spans are not claims and are skipped."""
import re, sys
bad = []
for i, line in enumerate(open(sys.argv[1] if len(sys.argv) > 1 else "PITCH_DECK.md"), 1):
    if line.startswith("#"):
        continue
    text = re.sub(r"https?://\S+|`[^`]*`", "", line)
    if re.search(r"\d", text) and not re.search(r"\[(SOURCED|UNVERIFIED|TARGET)", text):
        bad.append(f"{i}: {line.rstrip()}")
print("\n".join(bad) or "no unlabelled numbers")
sys.exit(1 if bad else 0)
