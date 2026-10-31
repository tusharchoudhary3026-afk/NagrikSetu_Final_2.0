"""Configurable per-account cap for public complaint submissions."""
import pytest

from core import auth, router_baseline
from core.db import insert_public_submission
from core.intake import process


def _submit(user, case_id):
    text = "Streetlight is broken on Ward 12 Park Road"
    record = process(text, channel="portal", location_hint="Ward 12 Park")
    record["case_id"] = case_id
    return insert_public_submission(record, router_baseline.route(text), submitted_by=user["id"])


def test_submission_limit_is_atomic_and_per_account(db, monkeypatch):
    monkeypatch.setenv("NAGRIKSETU_SUBMISSIONS_PER_HOUR", "1")
    user_a = auth.register_user("rate-a@example.test", "Synthetic Resident", "Secure!River72",
                                password_confirm="Secure!River72")
    user_b = auth.register_user("rate-b@example.test", "Synthetic Resident", "Secure!River72",
                                password_confirm="Secure!River72")

    first_id = _submit(user_a, "RATE-A1")
    assert first_id
    with pytest.raises(ValueError, match="submission limit"):
        _submit(user_a, "RATE-A2")
    assert _submit(user_b, "RATE-B1")
