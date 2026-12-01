"""Fix 4: the SQLite path. DB_PATH (or DATABASE_PATH) wins; else /data when it is a writable volume;
else ./pagarsaathi.db. A saved case survives a restart (the module re-initialised on the same file)."""
import importlib
import os

import database


def test_explicit_db_path_wins_then_the_older_name():
    assert database.resolve_db_path({"DB_PATH": "/x/a.db", "DATABASE_PATH": "/y/b.db"}) == "/x/a.db"
    assert database.resolve_db_path({"DATABASE_PATH": "/y/b.db"}) == "/y/b.db"


def test_writable_volume_is_the_default(tmp_path):
    assert database.resolve_db_path({}, volume_dir=str(tmp_path)) == os.path.join(str(tmp_path), "pagarsaathi.db")


def test_no_volume_falls_back_to_the_local_file(tmp_path):
    missing = str(tmp_path / "no-such-volume")
    assert database.resolve_db_path({}, volume_dir=missing) == os.path.join(database.BASE_DIR, "pagarsaathi.db")


def test_a_saved_case_survives_a_restart(tmp_path, monkeypatch):
    path = str(tmp_path / "volume" / "cases.db")
    os.makedirs(os.path.dirname(path))
    monkeypatch.setenv("DB_PATH", path)
    db = importlib.reload(database)                       # first boot
    try:
        assert db.DB_PATH == path
        db.init_db()
        case = {"days": 6, "rate": 700, "advance": 0, "payments": 0, "expected": 4200, "received": 0,
                "outstanding": 4200}
        db.save_case("restart-test", case, case_json="{}", case_hash="ab" * 32, language="hi")
        ref = db.claim_case("restart-test", "f" * 32)
        db = importlib.reload(database)                   # the app restarts (a redeploy) on the same volume
        db.init_db()
        row = db.get_by_reference(ref, "f" * 32)
        assert row and row["outstanding"] == 4200 and row["case_hash"] == "ab" * 32 and row["reference_id"] == ref
    finally:
        monkeypatch.delenv("DB_PATH")
        importlib.reload(database)
