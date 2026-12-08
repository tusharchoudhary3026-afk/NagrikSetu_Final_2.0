"""Focused authentication audit checks using temporary SQLite fixtures."""
from statistics import median
from time import perf_counter

from core import auth
from core.db import execute


def test_wrong_password_and_unknown_identifier_share_failure_result(db):
    account = auth.register_user(
        "audit-resident@example.test", "Synthetic Resident", "River!Garden728",
        password_confirm="River!Garden728",
    )

    assert auth.authenticate_identifier(account["email"], "incorrect-password") is None
    assert auth.authenticate_identifier("unknown-audit@example.test", "incorrect-password") is None
    assert auth.authenticate_identifier(account["email"], "River!Garden728")["id"] == account["id"]


def test_login_unknown_and_known_failure_costs_are_comparable(db):
    account = auth.register_user(
        "timing-resident@example.test", "Synthetic Resident", "River!Garden728",
        password_confirm="River!Garden728",
    )
    samples = {"known": [], "unknown": []}
    for kind in samples:
        for _ in range(5):
            execute("DELETE FROM auth_login_attempts")
            identifier = account["email"] if kind == "known" else "unknown-timing@example.test"
            started = perf_counter()
            assert auth.authenticate_identifier(identifier, "incorrect-password") is None
            samples[kind].append(perf_counter() - started)

    known_median = median(samples["known"])
    unknown_median = median(samples["unknown"])
    ratio = max(known_median, unknown_median) / max(min(known_median, unknown_median), 1e-6)
    print(f"login timing medians: known={known_median:.4f}s unknown={unknown_median:.4f}s ratio={ratio:.2f}")
    assert ratio < 2, "Login timing differs substantially between existing and unknown identifiers."


def test_logout_clears_streamlit_authentication_state(db):
    account = auth.register_user(
        "logout-resident@example.test", "Synthetic Resident", "River!Garden728",
        password_confirm="River!Garden728",
    )
    state = {}
    auth.start_session(state, account)
    assert auth.refresh_session(state)

    auth.logout_session(state)

    assert not state
    assert auth.refresh_session(state) is None


def test_public_email_signup_requires_verified_email(db):
    account = auth.register_user(
        "unverified-resident@example.test", "Synthetic Resident", "River!Garden728",
        password_confirm="River!Garden728",
    )

    assert account.get("email_verified") is True, "Public email signup created an account without verification."
