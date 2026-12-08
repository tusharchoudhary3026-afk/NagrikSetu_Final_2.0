"""Backend data-boundary audit tests. All records use the tmp SQLite fixture."""
from concurrent.futures import ThreadPoolExecutor
import sqlite3

import pytest

from core import auth, intake, router_baseline
from core.db import fetch_all, insert_public_submission
from core.portal import list_own_complaints


def _record(text="Streetlight is broken near Ward 12 Park Road", case_id="CASE-AUDIT-1"):
    result = intake.process(text, channel="portal", location_hint="Ward 12 Park")
    result["case_id"] = case_id
    return result


def _route(text="Streetlight is broken near Ward 12 Park Road"):
    return router_baseline.route(text)


@pytest.mark.parametrize("text,channel", [
    ("", "portal"),
    ("   ", "portal"),
    (None, "portal"),
    ("streetlight " * 1001, "portal"),
    ("A valid complaint", "unexpected"),
])
def test_intake_rejects_empty_wrong_type_extreme_or_invalid_values(text, channel):
    with pytest.raises(ValueError):
        intake.process(text, channel=channel)


def test_intake_preserves_unicode_and_special_characters_without_sql_interpretation(db):
    text = "Light '); DROP TABLE complaints; -- नहीं चल रही — Ward 12"
    rec = _record(text, "CASE-SPECIAL-1")
    complaint_id = insert_public_submission(rec, _route(text))

    rows = fetch_all("SELECT original_text FROM complaints WHERE id=?", (complaint_id,))
    assert rows == [{"original_text": text}]
    assert fetch_all("SELECT name FROM sqlite_master WHERE type='table' AND name='complaints'")


@pytest.mark.parametrize("overrides", [
    {"case_id": ""},
    {"original_text": ""},
    {"language": ""},
    {"case_id": "X" * 100_000},
])
def test_persistence_rejects_missing_empty_or_extreme_required_fields(overrides):
    rec = _record()
    rec.update(overrides)
    with pytest.raises((ValueError, TypeError, sqlite3.IntegrityError)):
        insert_public_submission(rec, _route())


def test_double_submission_is_idempotent_for_same_root_case(db):
    rec = _record(case_id="CASE-DOUBLE-SUBMIT")
    first = insert_public_submission(rec, _route())
    second = insert_public_submission(rec, _route())

    roots = fetch_all("SELECT id FROM complaints WHERE case_id=? AND parent_id IS NULL",
                      (rec["case_id"],))
    assert first == second or len(roots) == 1


def test_failed_submission_rolls_back_all_related_rows(db):
    rec = _record(case_id="CASE-ROLLBACK")
    route = _route()
    route["evidence"] = {"not_json_serializable"}

    with pytest.raises(TypeError):
        insert_public_submission(rec, route)

    assert fetch_all("SELECT id FROM complaints WHERE case_id=?", (rec["case_id"],)) == []
    assert fetch_all("SELECT id FROM suggestions WHERE complaint_id NOT IN (SELECT id FROM complaints)") == []
    assert fetch_all("SELECT id FROM ledger WHERE complaint_id NOT IN (SELECT id FROM complaints)") == []


def test_concurrent_submission_limit_allows_only_one_request(db, monkeypatch):
    monkeypatch.setenv("NAGRIKSETU_SUBMISSIONS_PER_HOUR", "1")
    user = auth.register_user("concurrent.audit@example.test", "Synthetic Audit User",
                              "Secure!River72", password_confirm="Secure!River72")

    def submit(index):
        text = f"Streetlight is broken near Ward {index} Park Road"
        return insert_public_submission(_record(text, f"CASE-CONCURRENT-{index}"),
                                        _route(text), submitted_by=user["id"])

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(submit, index) for index in (1, 2)]
        outcomes = []
        for future in futures:
            try:
                outcomes.append(("ok", future.result()))
            except ValueError as exc:
                outcomes.append(("limited", str(exc)))

    assert sorted(kind for kind, _ in outcomes) == ["limited", "ok"]
    assert len(fetch_all("SELECT id FROM complaints WHERE submitted_by=?", (user["id"],))) == 1


def test_foreign_keys_and_append_only_history_block_orphans_and_deletes(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO suggestions(complaint_id,method,top3) VALUES(999999,'baseline','[]')")

    cid = insert_public_submission(_record(case_id="CASE-FK"), _route())
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM ledger WHERE complaint_id=?", (cid,))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM complaints WHERE id=?", (cid,))

    assert fetch_all("SELECT COUNT(*) AS n FROM complaints WHERE id=?", (cid,))[0]["n"] == 1
    assert fetch_all("SELECT COUNT(*) AS n FROM ledger_integrity WHERE ledger_id IN "
                     "(SELECT id FROM ledger WHERE complaint_id=?)", (cid,))[0]["n"] >= 1


def test_resident_listing_is_user_scoped_and_newest_first(db):
    first_user = auth.register_user("listing.one@example.test", "Synthetic One", "Secure!River72",
                                    password_confirm="Secure!River72")
    other_user = auth.register_user("listing.two@example.test", "Synthetic Two", "Secure!River72",
                                    password_confirm="Secure!River72")
    for user, case_id in ((first_user, "CASE-LIST-1"), (other_user, "CASE-LIST-2"),
                          (first_user, "CASE-LIST-3")):
        text = f"Streetlight failure near {case_id}"
        insert_public_submission(_record(text, case_id), _route(text), submitted_by=user["id"])

    own = list_own_complaints(first_user["id"])
    assert [row["case_id"] for row in own] == ["CASE-LIST-3", "CASE-LIST-1"]
    assert all(row["case_id"] != "CASE-LIST-2" for row in own)


def test_large_integer_and_sql_injection_like_lookup_values_are_safe(db):
    assert list_own_complaints("1 OR 1=1") == []
    assert list_own_complaints(10**100) == []
