"""Create synthetic scanner accounts using credentials supplied only by environment."""
from __future__ import annotations

import os
import sys

from core.auth import (begin_staff_registration, get_user_by_email, hash_password,
                       register_user, verify_staff_registration)
from core.db import execute, fetch_all, init_db, insert_public_submission
from core.geo import DEMO_STAFF_ASSIGNMENTS, seed_demo_staff_assignments
from core.intake import process
from core.router_baseline import route


def _required_secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Set {name} before creating scan accounts.")
    return value


def _ensure_public(email: str, password: str) -> dict:
    account = get_user_by_email(email)
    if account:
        if account.get("role") != "public":
            raise RuntimeError("The configured scan public account is not a public account.")
        execute("UPDATE users SET password_hash=?,active=1 WHERE id=?",
                (hash_password(password), account["id"]))
        return account
    return register_user(email, "Synthetic Scan Resident", password,
                         password_confirm=password)


def _ensure_government(email: str, password: str) -> dict:
    if email.casefold() not in DEMO_STAFF_ASSIGNMENTS:
        raise RuntimeError("Use a reserved synthetic staff directory account for the scan.")
    account = get_user_by_email(email)
    if account:
        if account.get("role") != DEMO_STAFF_ASSIGNMENTS[email.casefold()]:
            raise RuntimeError("The configured scan staff account role does not match its directory entry.")
        execute("UPDATE users SET password_hash=?,active=1 WHERE id=?",
                (hash_password(password), account["id"]))
        return account

    directory = fetch_all("SELECT status,registered FROM staff_directory WHERE staff_email=?",
                          (email.casefold(),))
    if not directory or directory[0]["status"] != "active" or directory[0]["registered"]:
        raise RuntimeError("The synthetic staff directory account is unavailable for registration.")
    flow = begin_staff_registration(email, "Synthetic Scan Staff", password, password)
    return verify_staff_registration(email, flow["simulated_code"])


def main() -> int:
    if os.environ.get("NAGRIKSETU_DEMO_MODE", "1").strip().casefold() in {"0", "false", "no", "off"}:
        raise RuntimeError("Scan-account seeding is restricted to DEMO MODE.")
    public_password = _required_secret("NAGRIKSETU_SCAN_PUBLIC_PASSWORD")
    government_password = _required_secret("NAGRIKSETU_SCAN_GOVERNMENT_PASSWORD")
    public_email = os.environ.get("NAGRIKSETU_SCAN_PUBLIC_EMAIL", "scan-resident@example.test").strip().casefold()
    government_email = os.environ.get(
        "NAGRIKSETU_SCAN_GOVERNMENT_EMAIL", "reviewer01@staff.nagriksetu-demo.example").strip().casefold()

    init_db()
    public = _ensure_public(public_email, public_password)
    _ensure_government(government_email, government_password)
    # This is the application's opt-in synthetic assignment mechanism. It only
    # grants the pre-defined demo staff accounts and is disabled by default.
    seed_demo_staff_assignments()
    synthetic_cases = [
        ("SCAN-DEMO-001", "Streetlight is not working near Ward 12 park."),
        ("SCAN-DEMO-002", "Drain is blocked on Station Road after rain."),
    ]
    for case_id, text in synthetic_cases:
        exists = fetch_all("SELECT id FROM complaints WHERE case_id=? AND submitted_by=?",
                           (case_id, public["id"]))
        if exists:
            continue
        record = process(text, channel="portal", location_hint="Gole Ka Mandir")
        record.update({
            "case_id": case_id,
            "state_code": "mp", "state_name": "Madhya Pradesh",
            "city_code": "mp-gwalior", "city_name": "Gwalior",
            "area_code": "mp-gwalior-gole-ka-mandir", "area_name": "Gole Ka Mandir",
        })
        insert_public_submission(record, route(text), submitted_by=public["id"])

    print(f"Synthetic scan accounts ready: {public_email}, {government_email}")
    print("Set NYAYAFLOW_SEED_DEMO_STAFF=1 before running if the staff account needs its demo area assignment.")
    print("Credentials were read from environment variables; no passwords were printed or saved in source.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Scan account seeding failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
