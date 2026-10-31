"""Service-layer authorization regression tests across account boundaries."""
import pytest

from core import auth, router_baseline
from core.attachment import get_attachments
from core.db import insert_public_submission
from core.intake import process
from core.ledger import history, log_event
from core.portal import get_own_complaint, list_own_complaints, request_own_review
from core.reviews import submit_review


def _resident(email):
    return auth.register_user(email, "Synthetic Resident", "Secure!River72",
                              password_confirm="Secure!River72")


def _complaint(case_id, text, owner):
    rec = process(text, channel="portal", location_hint="Ward 12 Park")
    rec["case_id"] = case_id
    return insert_public_submission(rec, router_baseline.route(text), submitted_by=owner["id"])


def test_public_read_and_review_requests_are_limited_to_own_cases(db):
    resident_a = _resident("resident-a@example.test")
    resident_b = _resident("resident-b@example.test")
    own_id = _complaint("AUTHZ-OWN", "Streetlight is broken on Ward 12 Park Road", resident_a)
    foreign_id = _complaint("AUTHZ-OTHER", "Drain is blocked on Ward 12 Park Road", resident_b)

    assert [case["id"] for case in list_own_complaints(resident_a["id"])] == [own_id]
    assert get_own_complaint(resident_a["id"], foreign_id) is None
    with pytest.raises(ValueError, match="not available"):
        request_own_review(resident_a["id"], foreign_id, "Please review this case",
                           resident_a["email"])


def test_public_cannot_read_staff_ledger_or_attachments(db):
    resident = _resident("resident-ledger@example.test")
    case_id = _complaint("AUTHZ-LEDGER", "Streetlight is broken on Ward 12 Park Road", resident)

    with pytest.raises(PermissionError):
        history(case_id, actor_user=resident)
    with pytest.raises(PermissionError):
        get_attachments(case_id, actor_role="public", actor_user=resident)


def test_forged_staff_snapshot_cannot_read_or_change_cases(db):
    resident = _resident("resident-forged@example.test")
    case_id = _complaint("AUTHZ-FORGE", "Streetlight is broken on Ward 12 Park Road", resident)
    forged_staff = {**resident, "role": "reviewer"}

    with pytest.raises(PermissionError):
        history(case_id, actor_user=forged_staff)
    with pytest.raises(PermissionError):
        submit_review(case_id, "reviewer", "accept", final_dept="Electricity Dept",
                      actor_user=forged_staff)


def test_staff_ledger_mutation_requires_a_verified_actor(db):
    resident = _resident("resident-write@example.test")
    case_id = _complaint("AUTHZ-WRITE", "Streetlight is broken on Ward 12 Park Road", resident)

    with pytest.raises(PermissionError):
        log_event(case_id, "transfer", "reviewer", final_dept="Electricity Dept",
                  reason="Reviewed", reason_code="other")
    with pytest.raises(PermissionError):
        log_event(case_id, "transfer", "reviewer", final_dept="Electricity Dept",
                  reason="Reviewed", reason_code="other", actor_user=resident)


def test_resident_review_requests_are_rate_limited_across_the_account(db, monkeypatch):
    monkeypatch.setenv("NAGRIKSETU_REVIEW_REQUESTS_PER_HOUR", "1")
    resident = _resident("resident-review-limit@example.test")
    first = _complaint("AUTHZ-REQUEST-1", "Streetlight is broken on Ward 12 Park Road", resident)
    second = _complaint("AUTHZ-REQUEST-2", "Drain is blocked on Ward 12 Park Road", resident)

    request_own_review(resident["id"], first, "Please review the routing", resident["email"])
    with pytest.raises(ValueError, match="review-request limit"):
        request_own_review(resident["id"], second, "Please review this case too", resident["email"])
