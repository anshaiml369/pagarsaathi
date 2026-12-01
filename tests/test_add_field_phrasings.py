"""Fix 13 helper: field phrasings go into the holdout corpus in its schema, once, and are checked offline."""
import json
import shutil

import pytest

import scripts.add_field_phrasings as afp

SAMPLE = (["meri pagar poori nahi mili", "6 din kaam kiya", "roz 700", "advance nahi", "kuch nahi mila"], 4200, "W1 test")


def _copy(tmp_path):
    path = tmp_path / "holdout.json"
    shutil.copy(afp.HOLDOUT, path)
    return str(path)


def test_appends_in_the_holdout_schema_once_and_passes_on_the_rules_path(tmp_path):
    path = _copy(tmp_path)
    before = len(json.load(open(path, encoding="utf-8")))
    added = afp.add([SAMPLE], path)
    assert len(added) == 1 and added[0]["id"] == "F1" and set(added[0]) == set(afp.FIELDS)
    assert afp.add([SAMPLE], path) == []                                   # no duplicate
    assert len(json.load(open(path, encoding="utf-8"))) == before + 1
    assert afp.check(added) == [("F1", True, 4200, 4200)]


def test_reads_the_field_log_table(tmp_path):
    log = tmp_path / "log.md"
    log.write_text("## Phrasings to add\n\n| User | Worker's lines | Owed | Notes |\n|---|---|---|---|\n"
                   "| W1 | 6 din kaam kiya / roz 700 | 4,200 | Thane, 4 Dec |\n| W2 | | | |\n", encoding="utf-8")
    assert afp.from_log(str(log)) == [(["6 din kaam kiya", "roz 700"], 4200, "W1 Thane, 4 Dec")]


def test_refuses_a_phone_number_and_a_bad_amount():
    with pytest.raises(ValueError):
        afp.validate(afp.make_case(["mera number 9876543210 hai"], 100, "F1"))
    with pytest.raises(ValueError):
        afp.validate(afp.make_case(["roz 700"], -5, "F1"))
