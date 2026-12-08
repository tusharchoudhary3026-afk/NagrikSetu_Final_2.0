"""Local Playwright E2E coverage using only synthetic accounts and a temp DB.

Run: .venv\\Scripts\\python.exe -m pytest -q tests/e2e/test_user_journeys_playwright.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
from urllib.request import urlopen

import pytest
from playwright.sync_api import Page, expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
BASE_URL = "http://127.0.0.1:8501"
PASSWORD = "Civic!Garden8472"
ROLES = ("public", "operator", "reviewer", "auditor", "government")
STAFF_EMAILS = {
    "operator": "operator01@staff.nagriksetu-demo.example",
    "reviewer": "reviewer01@staff.nagriksetu-demo.example",
    "auditor": "auditor01@staff.nagriksetu-demo.example",
    "government": "government.e2e@staff.nagriksetu-demo.example",
}


@pytest.fixture(scope="session")
def local_app(tmp_path_factory):
    assert PYTHON.is_file(), f"Project Python environment not found: {PYTHON}"
    work = tmp_path_factory.mktemp("nagriksetu-playwright")
    db_path = work / "e2e.sqlite3"
    log_path = work / "streamlit-server.log"
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    global BASE_URL
    BASE_URL = base_url
    env = os.environ.copy()
    env.update({
        "NYAYAFLOW_DB_PATH": str(db_path),
        "NAGRIKSETU_DEMO_MODE": "1",
        "NYAYAFLOW_SEED_DEMO_STAFF": "1",
        "NYAYAFLOW_FEATURE_VOICE": "0",
        "NYAYAFLOW_FEATURE_PHOTOS": "0",
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
    })
    seed = r'''
from core.db import init_db, execute, get_conn
from core.auth import begin_staff_registration, verify_staff_registration, register_user
init_db()
register_user("public.e2e@example.test", "Synthetic E2E Public", "Civic!Garden8472",
             password_confirm="Civic!Garden8472")
roles = {
  "operator01@staff.nagriksetu-demo.example": "operator",
  "reviewer01@staff.nagriksetu-demo.example": "reviewer",
  "auditor01@staff.nagriksetu-demo.example": "auditor",
  "government.e2e@staff.nagriksetu-demo.example": "government",
  "reviewer.signup@staff.nagriksetu-demo.example": "reviewer",
}
for email, role in roles.items():
    conn = get_conn()
    try:
        if role == "government":
            conn.execute("PRAGMA ignore_check_constraints=ON")
        conn.execute("INSERT OR IGNORE INTO staff_directory(staff_email,full_name,role,department,status,registered,tag) "
                     "VALUES(?,?,?,'Grievance Cell','active',0,'SYNTHETIC')",
                     (email, "Synthetic E2E " + role.title(), role))
        conn.commit()
    finally:
        conn.close()
    if email != "reviewer.signup@staff.nagriksetu-demo.example":
        flow = begin_staff_registration(email, "ignored", "Civic!Garden8472",
                                        "Civic!Garden8472", code="271828")
        verify_staff_registration(email, flow["simulated_code"])
'''
    seeded = subprocess.run([str(PYTHON), "-c", seed], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=90)
    if seeded.returncode:
        pytest.fail(f"E2E account seeding failed: {seeded.stderr}")

    output = open(log_path, "w", encoding="utf-8")
    process = subprocess.Popen(
        [str(PYTHON), "-m", "streamlit", "run", "app.py", "--server.address=127.0.0.1",
         f"--server.port={port}", "--server.headless=true"],
        cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT,
    )
    try:
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            if process.poll() is not None:
                details = log_path.read_text(encoding="utf-8", errors="replace")
                raise RuntimeError(f"Streamlit exited early; server log:\n{details}")
            try:
                with urlopen(base_url, timeout=2) as response:
                    if response.status == 200:
                        break
            except Exception:
                time.sleep(0.4)
        else:
            details = log_path.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(f"Streamlit did not become ready; server log:\n{details}")
        yield {"url": base_url, "env": env, "db": db_path, "log": log_path}
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        output.close()


@pytest.fixture(scope="session")
def browser():
    assert EDGE.is_file(), f"Microsoft Edge executable not found: {EDGE}"
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(
            headless=True, executable_path=str(EDGE), args=["--no-sandbox"])
        yield instance
        instance.close()


@pytest.fixture
def page(browser, request, tmp_path, local_app):
    viewport = getattr(request, "param", 1440)
    context = browser.new_context(viewport={"width": viewport, "height": 1000},
                                  reduced_motion="reduce")
    page = context.new_page()
    page.set_default_timeout(15000)
    events = []
    page.on("console", lambda msg: events.append({"kind": "console", "type": msg.type,
                                                    "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: events.append({"kind": "pageerror", "text": str(exc)}))
    page.on("requestfailed", lambda req: events.append({"kind": "requestfailed", "url": req.url,
                                                         "failure": req.failure}))
    page.on("response", lambda resp: events.append({"kind": "http", "status": resp.status,
                                                      "url": resp.url}) if resp.status >= 400 else None)
    page._audit_events = events
    page._audit_dir = ROOT / "tests" / "e2e_artifacts"
    page._audit_dir.mkdir(parents=True, exist_ok=True)
    yield page
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", request.node.name)[:80]
    (page._audit_dir / f"{slug}-browser-errors.json").write_text(
        json.dumps(events, indent=2), encoding="utf-8")
    context.close()


def _shot(page: Page, name: str):
    page.screenshot(path=str(page._audit_dir / f"{name}.png"), full_page=True)


def _login(page: Page, email: str, password: str = PASSWORD):
    page.goto(BASE_URL, wait_until="domcontentloaded")
    sign_in = page.get_by_role("button", name="Sign in", exact=True).first
    sign_in.click()
    page.get_by_label("Email or mobile number").fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Sign in", exact=True).last.click()
    expect(page.get_by_role("button", name="Sign out")).to_be_visible(timeout=20000)


def _role_for_login(role):
    if role == "public":
        return "public.e2e@example.test"
    return STAFF_EMAILS[role]


def test_public_signup_login_submit_review_request_and_logout(local_app, page):
    page.goto(local_app["url"], wait_until="domcontentloaded")
    _shot(page, "public-journey-01-welcome")
    page.get_by_role("button", name="Sign up", exact=True).click()
    page.get_by_label("Your name").fill("Synthetic Playwright Resident")
    page.get_by_label("Email address").fill("public.signup@example.test")
    page.get_by_label("Create password").fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create public account").click()
    expect(page.get_by_role("button", name="Sign out")).to_be_visible(timeout=20000)
    expect(page.get_by_role("heading", name="Home")).to_be_visible(timeout=20000)
    _shot(page, "public-journey-02-signed-up")

    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_role("button", name="Sign up", exact=True)).to_be_visible()
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_label("Email or mobile number").fill("public.signup@example.test")
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_role("button", name="Sign in", exact=True).last.click()
    expect(page.get_by_role("button", name="Sign out")).to_be_visible(timeout=20000)
    _shot(page, "public-journey-03-logged-in")

    page.locator('[data-testid="stSidebarNav"] a').filter(
        has_text=re.compile("Submit complaint", re.I)).click()
    expect(page.get_by_role("heading", name="Submit a civic concern")).to_be_visible()
    # Choose a known location using the cascading service-area selectors.
    page.get_by_role("combobox").nth(0).click()
    page.get_by_role("option", name="Madhya Pradesh").click()
    page.get_by_role("combobox").nth(1).click()
    page.get_by_role("option", name="Gwalior").click()
    page.get_by_role("combobox").nth(2).click()
    page.get_by_role("option", name="Thatipur").click()
    page.get_by_label("What is the problem?").fill(
        "The streetlight is broken near Ward 12 Park Road. Synthetic E2E case.")
    page.get_by_role("button", name="Review extracted details").click()
    expect(page.get_by_role("heading", name="Review extracted details before submission")).to_be_visible()
    _shot(page, "public-journey-04-review-preview")
    page.locator('input[type="checkbox"][aria-label^="I reviewed the extracted details"]').check(force=True)
    page.get_by_role("button", name="Confirm and submit complaint").click()
    expect(page.get_by_text("Your complaint was submitted", exact=False)).to_be_visible(timeout=20000)
    _shot(page, "public-journey-05-submitted")

    page.locator('[data-testid="stSidebarNav"] a').filter(
        has_text=re.compile("My complaints", re.I)).click()
    expect(page.get_by_role("heading", name="My complaints")).to_be_visible()
    page.get_by_label("What should staff review?").fill("Please check the routing for this synthetic report.")
    page.get_by_role("button", name="Request routing review").click()
    expect(page.get_by_text("Status: Review requested", exact=True)).to_be_visible(timeout=20000)
    _shot(page, "public-journey-06-review-requested")

    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_role("button", name="Sign up", exact=True)).to_be_visible()
    _shot(page, "public-journey-07-logged-out")
    assert page._audit_events == [], f"Browser errors: {page._audit_events}"


@pytest.mark.parametrize("width", [360, 768, 1440])
def test_roles_login_and_navigation_permissions(local_app, page, width):
    page.set_viewport_size({"width": width, "height": 1000})
    outcomes = {}
    for role in ROLES:
        context = page.context.browser.new_context(viewport={"width": width, "height": 1000})
        role_page = context.new_page()
        errors = []
        browser_events = []
        role_page.on("pageerror", lambda exc: errors.append(str(exc)))
        role_page.on("console", lambda msg: browser_events.append({"kind": "console", "type": msg.type,
                                                                    "text": msg.text}) if msg.type == "error" else None)
        role_page.on("requestfailed", lambda req: browser_events.append({"kind": "requestfailed",
                                                                          "url": req.url,
                                                                          "failure": req.failure}))
        role_page.on("response", lambda resp: browser_events.append({"kind": "http", "status": resp.status,
                                                                       "url": resp.url}) if resp.status >= 400 else None)
        _login(role_page, _role_for_login(role))
        links = role_page.locator('[data-testid="stSidebarNav"] a')
        labels = [value.strip().splitlines()[-1] for value in links.all_inner_texts() if value.strip()]
        outcomes[role] = labels
        assert "Home" in labels or "Overview" in labels
        if role == "public":
            assert "Submit complaint" in labels and "My complaints" in labels
            assert "Human review" not in labels and "Inbox" not in labels
        elif role == "operator":
            assert "Intake" in labels and "Human review" not in labels
        elif role == "auditor":
            assert "Evaluation" in labels and "Inbox" in labels and "Intake" not in labels
        else:
            assert "Human review" in labels and "Intake" in labels
        link_inventory = []
        for anchor in links.all():
            href = anchor.get_attribute("href")
            assert href, f"Navigation item has no URL for {role}: {anchor.inner_text()}"
            label = anchor.inner_text().strip().splitlines()[-1]
            link_inventory.append((label, href))
        if width == 1440:
            for index, (label, href) in enumerate(link_inventory):
                target = role_page.locator('[data-testid="stSidebarNav"] a').filter(
                    has_text=re.compile(re.escape(label), re.I)).first
                target.click()
                expect(role_page.get_by_role("button", name="Sign out")).to_be_visible(timeout=20000)
                role_page.wait_for_url(href, timeout=15000)
                assert role_page.url.rstrip("/").endswith(href.rstrip("/").split("/")[-1]), (
                    f"{role} nav item did not open its route: {label} -> {role_page.url}")
                role_page.screenshot(path=str(page._audit_dir /
                                              f"role-{role}-{index:02d}-{re.sub(r'[^a-zA-Z0-9_-]+','_',label)}.png"),
                                     full_page=True)
        (page._audit_dir / f"role-{role}-{width}-browser-errors.json").write_text(
            json.dumps(browser_events, indent=2), encoding="utf-8")
        role_page.screenshot(path=str(page._audit_dir / f"role-{role}-{width}-home.png"), full_page=True)
        if width <= 480:
            sidebar = role_page.locator('[data-testid="stSidebar"]')
            if sidebar.get_attribute("data-collapsed") == "false":
                role_page.get_by_role("button", name=re.compile("collapse sidebar", re.I)).click(force=True)
                expect(sidebar).to_have_attribute("data-collapsed", "true", timeout=5000)
        role_page.get_by_role("button", name="Sign out").click()
        expect(role_page.get_by_role("button", name="Sign up", exact=True)).to_be_visible()
        assert errors == [], f"{role} browser errors: {errors}"
        context.close()
    (page._audit_dir / f"role-matrix-{width}.json").write_text(
        json.dumps(outcomes, indent=2), encoding="utf-8")


def test_mobile_sidebar_starts_collapsed(local_app, page):
    page.set_viewport_size({"width": 360, "height": 1000})
    _login(page, "public.e2e@example.test")
    sidebar = page.locator('[data-testid="stSidebar"]')
    state = sidebar.get_attribute("data-collapsed")
    _shot(page, "mobile-sidebar-initial-state")
    (page._audit_dir / "mobile-sidebar-initial-state.json").write_text(
        json.dumps({"viewport": 360, "data-collapsed": state}, indent=2), encoding="utf-8")
    assert state == "true", f"Mobile sidebar loaded expanded (data-collapsed={state!r})."


def test_staff_signup_bad_input_and_core_review_action(local_app, page):
    page.goto(local_app["url"], wait_until="domcontentloaded")
    page.get_by_role("button", name="Sign up", exact=True).click()
    page.get_by_role("combobox", name="Account type").click()
    page.get_by_role("option", name="Government staff").click()
    page.get_by_label("Staff email address").fill("not-allowlisted@staff.example.test")
    page.get_by_label("Create password").fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Send staff verification code").click()
    expect(page.get_by_text("Unable to complete registration", exact=False)).to_be_visible()
    _shot(page, "staff-signup-01-rejected-address")

    page.get_by_label("Staff email address").fill("reviewer.signup@staff.nagriksetu-demo.example")
    page.get_by_role("button", name="Send staff verification code").click()
    expect(page.get_by_text("Code request created", exact=False)).to_be_visible()
    code = None
    for block in page.locator("pre").all_inner_texts():
        digits = re.sub(r"\D", "", block)
        if len(digits) == 6:
            code = digits
            break
    if not code:
        _shot(page, "staff-signup-02-code-missing")
        pytest.fail("Demo verification code missing from local UI. Page text: " +
                    page.locator("body").inner_text()[-1200:])
    page.get_by_label("Six-digit email verification code").fill(code)
    page.get_by_role("button", name="Verify and create staff account").click()
    expect(page.get_by_role("button", name="Sign out")).to_be_visible(timeout=20000)
    _shot(page, "staff-signup-02-verified")
    page.get_by_role("link", name="Human review").click()
    expect(page.get_by_role("heading", name="Human review")).to_be_visible(timeout=20000)
    _shot(page, "staff-signup-03-review-page")


def test_public_page_refresh_back_and_logged_out_deep_link(local_app, page):
    _login(page, "public.e2e@example.test")
    submit_link = page.locator('[data-testid="stSidebarNav"] a').filter(
        has_text=re.compile("Submit complaint", re.I))
    href = submit_link.get_attribute("href")
    assert href
    submit_link.click()
    expect(page.get_by_role("heading", name="Submit a civic concern")).to_be_visible()
    page.go_back(wait_until="domcontentloaded")
    expect(page.get_by_role("button", name="Sign out")).to_be_visible(timeout=15000)
    page.go_forward(wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="Submit a civic concern")).to_be_visible()
    page.reload(wait_until="domcontentloaded")
    session_survived_refresh = page.get_by_role("button", name="Sign out").count() == 1
    page._audit_events.append({"kind": "journey", "step": "refresh_while_logged_in",
                               "result": "signed_in" if session_survived_refresh else "signed_out"})
    _shot(page, "navigation-refresh-result")
    if session_survived_refresh:
        page.go_back(wait_until="domcontentloaded")
        _shot(page, "navigation-back-result")
        page.get_by_role("button", name="Sign out").click()
    deep_link = href if href.startswith("http://") or href.startswith("https://") else BASE_URL + href
    page.goto(deep_link, wait_until="domcontentloaded")
    expect(page.get_by_text("Sign in to open this page.", exact=True)).to_be_visible(timeout=15000)
    _shot(page, "deep-link-logged-out-result")
    assert session_survived_refresh, "Full page refresh discarded the authenticated Streamlit session."


def test_wrong_password_and_simulated_streamlit_network_failure(local_app, page):
    page.goto(local_app["url"], wait_until="domcontentloaded")
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_label("Email or mobile number").fill("public.e2e@example.test")
    page.get_by_label("Password", exact=True).fill("wrong-password")
    page.get_by_role("button", name="Sign in", exact=True).last.click()
    expect(page.get_by_text("Invalid credentials", exact=True)).to_be_visible(timeout=20000)
    _shot(page, "failure-wrong-password")

    failed = []
    page.on("requestfailed", lambda req: failed.append(req.url))
    page.route("**/_stcore/host-config", lambda route: route.abort("failed"))
    page.goto(f"{BASE_URL}/?network-error=simulated", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    _shot(page, "failure-streamlit-network")
    assert failed or page._audit_events, "Expected network failure was not observed."
