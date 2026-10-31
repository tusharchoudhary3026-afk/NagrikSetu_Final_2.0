"""Append-only decision ledger. Corrections ADD rows; old rows are never changed."""
import json
from .config import REASON_REQUIRED
from .db import execute, fetch_all
from .auth import authorize_user_action
from .geo import authorize_staff_complaint
from .geo import STAFF_ROLES

PROHIBITED_FINAL_ACTION_EVENTS = {
    "close", "closed", "closure", "reject", "rejected", "rejection",
    "deprioritize", "deprioritise", "auto_close", "auto_reject",
    "auto_deprioritize", "auto_deprioritise", "auto_merge", "merge",
    "duplicate_merge", "auto_duplicate_merge",
}
_SYSTEM_LEDGER_EVENTS = {"suggested", "safety_assessment_generated"}


def log_event(complaint_id, event_type, actor, suggested_dept=None, final_dept=None,
              reason=None, reason_code=None, details=None, actor_user=None):
    if str(event_type or "").strip().casefold() in PROHIBITED_FINAL_ACTION_EVENTS:
        raise ValueError("Automatic closure, rejection, deprioritization, and duplicate merging are prohibited.")
    if actor_user:
        permission = "can_review" if actor_user.get("role") in STAFF_ROLES else "can_intake"
        identity = authorize_user_action(actor_user.get("id"), permission)
        if identity.get("role") in STAFF_ROLES:
            authorize_staff_complaint(identity["role"], complaint_id, identity)
        else:
            raise PermissionError("Public users must use the review-request flow; direct ledger writes are staff-only.")
        actor = identity.get("email") or actor
    elif actor != "system" or event_type not in _SYSTEM_LEDGER_EVENTS:
        raise PermissionError("An authenticated account is required to add this ledger event.")
    if event_type in REASON_REQUIRED and not (reason or "").strip():
        raise ValueError(f"A reason is mandatory for '{event_type}'.")
    if event_type in {"edit", "escalate", "transfer"} and reason_code not in {
        "wrong_category", "missing_info", "overlapping_ownership", "duplicate_report", "other"
    }:
        raise ValueError(f"A valid reason code is mandatory for '{event_type}'.")
    execute(
        "INSERT INTO ledger (complaint_id, event_type, actor, suggested_dept, final_dept, "
        "reason, reason_code, details) VALUES (?,?,?,?,?,?,?,?)",
        (complaint_id, event_type, actor, suggested_dept, final_dept, reason, reason_code,
         json.dumps(details) if details else None))


def history(complaint_id, actor_user=None):
    if not actor_user:
        raise PermissionError("An authenticated staff account is required to read the case ledger.")
    identity = authorize_user_action(actor_user.get("id"), "can_audit")
    if identity.get("role") not in STAFF_ROLES:
        raise PermissionError("Only authorized staff may read the case ledger.")
    authorize_staff_complaint(identity["role"], complaint_id, identity)
    return fetch_all("SELECT * FROM ledger WHERE complaint_id=? ORDER BY id", (complaint_id,))


def save_correction(complaint_id, text, wrong_dept, correct_dept,
                    reason=None, reason_code=None, label_source="reviewer_correction"):
    """Append a provenance-tagged training candidate. It is unverified and never trains automatically."""
    execute("INSERT INTO corrections (complaint_id,text,wrong_dept,correct_dept,suggested_dept,reason,reason_code,label_source) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (complaint_id, text, wrong_dept, correct_dept, wrong_dept, reason, reason_code, label_source))
