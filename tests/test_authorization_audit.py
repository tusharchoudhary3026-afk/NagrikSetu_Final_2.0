"""Authorization matrix and tenant-isolation audit tests."""
import json
from pathlib import Path

import pytest

from core import auth
from core.attachment import get_attachments, read_attachment
from core.audit import generate_audit_export
from core.db import execute, fetch_all, insert_complaint
from core.geo import require_complaint_area_access, scoped_complaints
from core.portal import get_own_complaint, list_own_complaints, list_own_split_children, request_own_review
from core.reviews import submit_review
from core.challenges import create_challenge, resolve_challenge


ROOT = Path(__file__).resolve().parents[1]
ROLES = {"public", "government", "operator", "reviewer", "auditor"}
PERMISSION_MATRIX = {
    "can_intake": {"public", "government", "operator", "reviewer"},
    "can_review": {"government", "reviewer"},
    "can_audit": {"government", "reviewer", "auditor"},
    "can_view_attachments": {"government", "reviewer"},
    "can_manage_users": {"government", "reviewer"},
    "can_view_security": {"government"},
    "can_view_hotspots": {"government", "operator", "reviewer", "auditor"},
    "can_manage_corrections": {"government", "reviewer"},
    "can_view_model_eval": {"government", "reviewer", "auditor"},
}
PAGE_MATRIX = {
    "0_Home.py": ROLES,
    "1_Intake.py": {"government", "operator", "reviewer"},
    "2_Review.py": {"government", "reviewer"},
    "3_Challenge.py": {"government", "reviewer"},
    "4_Evaluation.py": {"government", "reviewer", "auditor"},
    "5_Relabel.py": {"government", "reviewer"},
    "6_Inbox.py": {"government", "reviewer", "auditor"},
    "7_Replay.py": {"government", "reviewer", "auditor"},
    "8_Request_Review.py": {"public"},
    "9_Duplicates.py": {"government", "reviewer"},
    "9_Security.py": {"government"},
    "10_Public_Portal.py": {"public"},
    "11_Request_Review_Queue.py": {"reviewer"},
    "12_Area_Access_Admin.py": {"government", "reviewer"},
    "13_Hotspots.py": {"government", "operator", "reviewer", "auditor"},
    "14_Correction_Dataset.py": {"government", "reviewer"},
    "15_Model_Evaluation.py": {"government", "reviewer", "auditor"},
    "16_Users_Roles.py": {"government", "reviewer", "auditor"},
    "17_geo_Map.py": {"government", "operator", "reviewer", "auditor"},
}
PAGE_GUARDS = {
    "0_Home.py": "require_login()",
    "1_Intake.py": 'require_permission("can_intake")',
    "2_Review.py": 'require_permission("can_review")',
    "3_Challenge.py": 'require_permission("can_review")',
    "4_Evaluation.py": 'require_permission("can_audit")',
    "5_Relabel.py": 'require_permission("can_review")',
    "6_Inbox.py": 'require_permission("can_audit")',
    "7_Replay.py": 'require_permission("can_audit")',
    "8_Request_Review.py": 'require_role("public")',
    "9_Duplicates.py": 'require_permission("can_review")',
    "9_Security.py": 'require_permission("can_view_security")',
    "10_Public_Portal.py": 'require_role("public")',
    "11_Request_Review_Queue.py": 'require_permission("can_review")',
    "12_Area_Access_Admin.py": 'require_permission("can_review")',
    "13_Hotspots.py": 'require_permission("can_view_hotspots")',
    "14_Correction_Dataset.py": 'require_permission("can_manage_corrections")',
    "15_Model_Evaluation.py": 'require_permission("can_view_model_eval")',
    "16_Users_Roles.py": 'require_permission("can_audit")',
    "17_geo_Map.py": 'require_permission("can_view_hotspots")',
}


def _case(case_id, *, owner_id=None, area="mp-gwalior-morar"):
    return insert_complaint({
        "case_id": case_id,
        "original_text": f"Synthetic case {case_id}",
        "language": "english",
        "normalized_text": f"synthetic case {case_id}".lower(),
        "channel": "portal",
        "location": area,
        "issue": "Road damage",
        "is_synthetic": 1,
        "submitted_by": owner_id,
        "state_code": "mp",
        "state_name": "Madhya Pradesh",
        "city_code": "mp-gwalior",
        "city_name": "Gwalior",
        "area_code": area,
        "area_name": area,
    })


def test_every_permission_is_allow_or_deny_for_each_stored_role():
    assert set(auth.ROLES) == ROLES
    for permission, allowed_roles in PERMISSION_MATRIX.items():
        for role in ROLES:
            assert auth.verify_permission(role, permission) is (role in allowed_roles), (permission, role)
        assert not auth.verify_permission("guest", permission)
        assert not auth.verify_permission("admin", permission)


def test_every_streamlit_page_has_the_expected_server_guard():
    assert {path.name for path in (ROOT / "pages").glob("*.py")} == set(PAGE_MATRIX)
    for page, guard in PAGE_GUARDS.items():
        source = (ROOT / "pages" / page).read_text(encoding="utf-8")
        assert guard in source, page
    assert 'user.get("role") not in {"government", "operator", "reviewer"}' in (
        ROOT / "pages" / "1_Intake.py").read_text(encoding="utf-8")
    queue = (ROOT / "pages" / "11_Request_Review_Queue.py").read_text(encoding="utf-8")
    assert 'user.get("role") != "reviewer"' in queue
    area_admin = (ROOT / "pages" / "12_Area_Access_Admin.py").read_text(encoding="utf-8")
    assert 'user.get("role") not in {"government", "reviewer"}' in area_admin
    assert "is_geography_admin" in area_admin


def test_public_idor_attempts_cannot_read_or_challenge_another_users_case(db):
    user_a = auth.register_user("authz-a@example.test", "Synthetic A", "Secure!River72",
                                password_confirm="Secure!River72")
    user_b = auth.register_user("authz-b@example.test", "Synthetic B", "Secure!River72",
                                password_confirm="Secure!River72")
    own_id = _case("AUTHZ-OWN", owner_id=user_a["id"])
    foreign_id = _case("AUTHZ-FOREIGN", owner_id=user_b["id"])

    assert [row["id"] for row in list_own_complaints(user_a["id"])] == [own_id]
    assert get_own_complaint(user_a["id"], foreign_id) is None
    assert list_own_split_children(user_a["id"], foreign_id) == []
    with pytest.raises(ValueError, match="not available"):
        request_own_review(user_a["id"], foreign_id, "Synthetic IDOR attempt", user_a["email"])
    assert fetch_all("SELECT id FROM challenges WHERE complaint_id=?", (foreign_id,)) == []


def test_role_tampering_is_ignored_and_refresh_uses_database_role(db, staff_user):
    public = auth.register_user("role-tamper@example.test", "Synthetic Public", "Secure!River72",
                                password_confirm="Secure!River72")
    with pytest.raises(ValueError, match="always citizen"):
        auth.register_user("role-escalation@example.test", "Synthetic Public", "Secure!River72",
                           password_confirm="Secure!River72", requested_role="government")
    with pytest.raises(PermissionError):
        auth.authorize_user_action(public["id"], "can_review")

    operator = staff_user("operator", "Roads Dept")
    state = {}
    auth.start_session(state, operator)
    state["authenticated_user"]["role"] = "reviewer"  # Tampered client-visible snapshot.
    assert auth.refresh_session(state)["role"] == "operator"
    with pytest.raises(PermissionError):
        auth.authorize_user_action(operator["id"], "can_review")


def test_role_change_and_account_deactivation_take_effect_on_refresh(db, staff_user):
    user = staff_user("operator", "Roads Dept")
    state = {}
    auth.start_session(state, user)
    execute("UPDATE staff_directory SET role='reviewer' WHERE staff_email=?", (user["email"],))
    execute("UPDATE users SET role='reviewer' WHERE id=?", (user["id"],))
    assert auth.refresh_session(state)["role"] == "reviewer"
    assert auth.authorize_user_action(user["id"], "can_review")["role"] == "reviewer"

    execute("UPDATE users SET active=0 WHERE id=?", (user["id"],))
    assert auth.refresh_session(state) is None


def test_logout_removes_the_current_authorization_context(db):
    user = auth.register_user("logout-authz@example.test", "Synthetic User", "Secure!River72",
                              password_confirm="Secure!River72")
    state = {}
    auth.start_session(state, user)
    assert auth.refresh_session(state)["id"] == user["id"]

    auth.logout_session(state)

    assert not state
    assert auth.refresh_session(state) is None


def test_geographic_scope_prevents_cross_user_reads_and_downloads(db, staff_user):
    reviewer_a = staff_user("reviewer")
    reviewer_b = staff_user("reviewer")
    execute("INSERT INTO staff_selected_areas(user_id,state_code,city_code,area_code,actor_email) VALUES(?,?,?,?,?)",
            (reviewer_a["id"], "mp", "mp-gwalior", "mp-gwalior-morar", reviewer_a["email"]))
    execute("INSERT INTO staff_selected_areas(user_id,state_code,city_code,area_code,actor_email) VALUES(?,?,?,?,?)",
            (reviewer_b["id"], "mp", "mp-gwalior", "mp-gwalior-sirol-road", reviewer_b["email"]))
    case_a = _case("AREA-A", area="mp-gwalior-morar")
    case_b = _case("AREA-B", area="mp-gwalior-sirol-road")
    execute(
        "INSERT INTO attachments(complaint_id,filename,file_path,content_type,byte_size) VALUES(?,?,?,?,?)",
        (case_b, "synthetic.png", "does-not-exist.png", "image/png", 10),
    )
    attachment_id = fetch_all("SELECT id FROM attachments WHERE complaint_id=?", (case_b,))[0]["id"]

    assert [row["id"] for row in scoped_complaints(reviewer_a)] == [case_a]
    assert [row["id"] for row in scoped_complaints(reviewer_b)] == [case_b]
    with pytest.raises(PermissionError, match="outside your assigned area"):
        require_complaint_area_access(reviewer_a, case_b)
    with pytest.raises(PermissionError, match="outside your assigned area"):
        submit_review(case_b, "reviewer", "accept", final_dept="Roads Dept", actor_user=reviewer_a)
    with pytest.raises(PermissionError, match="outside your assigned area"):
        get_attachments(case_b, "reviewer", actor_user=reviewer_a)
    with pytest.raises(PermissionError, match="outside your assigned area"):
        read_attachment(attachment_id, "reviewer", actor_user=reviewer_a)


def test_attachment_services_deny_every_role_without_view_permission(db):
    for role in ("public", "operator", "auditor", "guest"):
        with pytest.raises(PermissionError):
            get_attachments(1, role)
        with pytest.raises(PermissionError):
            read_attachment(1, role)


def test_review_and_challenge_writes_reject_nonreview_roles_and_forged_identity(db):
    resident = auth.register_user("write-guard@example.test", "Synthetic Resident", "Secure!River72",
                                  password_confirm="Secure!River72")
    case_id = _case("WRITE-GUARD", owner_id=resident["id"])
    challenge_id = create_challenge(case_id, "citizen", "Synthetic request",
                                    actor_email=resident["email"], citizen_user_id=resident["id"])

    for role in ("public", "operator", "auditor", "guest"):
        with pytest.raises(PermissionError):
            submit_review(case_id, role, "accept")
    forged_reviewer = {**resident, "role": "reviewer"}
    with pytest.raises(PermissionError):
        submit_review(case_id, "reviewer", "accept", actor_user=forged_reviewer)
    for role in ("government", "operator", "auditor", "public", "guest"):
        with pytest.raises(PermissionError):
            resolve_challenge(challenge_id, role, "Synthetic resolution", "accept")


def test_audit_export_requires_role_and_only_contains_scoped_cases(db, staff_user):
    reviewer = staff_user("reviewer")
    execute("INSERT INTO staff_selected_areas(user_id,state_code,city_code,area_code,actor_email) VALUES(?,?,?,?,?)",
            (reviewer["id"], "mp", "mp-gwalior", "mp-gwalior-morar", reviewer["email"]))
    in_scope = _case("EXPORT-IN-SCOPE", area="mp-gwalior-morar")
    out_scope = _case("EXPORT-OUT-OF-SCOPE", area="mp-gwalior-sirol-road")
    for complaint_id in (in_scope, out_scope):
        execute("INSERT INTO ledger(complaint_id,event_type,actor,reason) VALUES(?,?,?,?)",
                (complaint_id, "accept", reviewer["email"], "Synthetic audit event"))

    with pytest.raises(PermissionError):
        generate_audit_export("operator")
    package = json.loads(generate_audit_export("reviewer", actor_user=reviewer))
    exported_ids = {event["complaint_id"] for event in package["events"]}
    assert in_scope in exported_ids
    assert out_scope not in exported_ids
