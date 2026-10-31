"""Focused regressions for verified product-rule violations."""

import ast
from pathlib import Path

import pytest


def test_public_preview_does_not_render_internal_routing_or_safety_data(db):
    from streamlit.testing.v1 import AppTest
    from core.auth import register_user

    resident = register_user("public-preview-private@example.test", "Synthetic Resident",
                             "Secure!River72", password_confirm="Secure!River72")
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "pages/10_Public_Portal.py",
                            default_timeout=30)
    app.session_state["authenticated_user"] = resident
    app.run()
    app.selectbox(key="resident-complaint-state").select_index(1).run()
    app.selectbox(key="resident-complaint-city-mp").select_index(1).run()
    app.selectbox(key="resident-complaint-area-mp-gwalior").select_index(1).run()
    app.text_area(key="public_complaint_text").set_value(
        "A live wire is sparking beside the broken streetlight near City Centre")
    app.form_submit_button[0].click().run()

    assert not app.exception
    rendered = "\n".join(
        str(element.value)
        for kind in ("markdown", "caption", "warning", "info", "json")
        for element in app.get(kind)
    )
    assert "Department suggestion" not in rendered
    assert "Routing suggestions" not in rendered
    assert "Possible ownership overlap" not in rendered
    assert "Safety triage suggestion" not in rendered
    assert "risk_score" not in rendered
    assert "Rule IDs" not in rendered

    app.text_area(key="public_complaint_text").set_value(
        "A water pipe burst near Maharaj Bada and water is flooding the road")
    app.form_submit_button[0].click().run()
    rendered = "\n".join(
        str(element.value)
        for kind in ("markdown", "caption", "warning", "info", "json")
        for element in app.get(kind)
    )
    assert "ownership" not in rendered.casefold()
    assert "overlap" not in rendered.casefold()


def test_public_user_cannot_write_a_staff_transfer_event(db):
    from core.auth import register_user
    from core.db import fetch_all, insert_public_submission
    from core.intake import process
    from core.ledger import log_event
    from core.router_baseline import route

    resident = register_user("public-transfer-private@example.test", "Synthetic Resident",
                             "Secure!River72", password_confirm="Secure!River72")
    text = "The streetlight is broken on Ward 12 Park Road"
    record = process(text, location_hint="Ward 12 Park Road")
    record["case_id"] = "CASE-PUBLIC-TRANSFER"
    complaint_id = insert_public_submission(
        record, route(text), submitted_by=resident["id"])

    with pytest.raises(PermissionError):
        log_event(complaint_id, "transfer", "resident", final_dept="Roads Dept",
                  reason="Move case", reason_code="other", actor_user=resident)

    assert fetch_all("SELECT id FROM ledger WHERE complaint_id=? AND event_type='transfer'",
                     (complaint_id,)) == []


def test_contact_link_uses_current_product_name():
    source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "su=NyayaFlow%20Support%20Inquiry" not in source


def test_geo_map_dataframe_uses_current_streamlit_width_parameter():
    source = (Path(__file__).resolve().parents[1] / "pages/17_geo_Map.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    dataframe_calls = [node for node in ast.walk(tree)
                       if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                       and node.func.attr == "dataframe"]
    assert dataframe_calls
    assert all(not any(keyword.arg == "use_container_width" for keyword in call.keywords)
               for call in dataframe_calls)
    assert all(any(keyword.arg == "width" and isinstance(keyword.value, ast.Constant)
                   and keyword.value.value == "stretch" for keyword in call.keywords)
               for call in dataframe_calls)


def test_logout_handler_does_not_silently_swallow_provider_errors():
    source = (Path(__file__).resolve().parents[1] / "core/ui.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    userbar = next(node for node in tree.body
                   if isinstance(node, ast.FunctionDef) and node.name == "render_userbar")
    handlers = [node for node in ast.walk(userbar) if isinstance(node, ast.ExceptHandler)]
    assert handlers
    assert all(not (len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass))
               for handler in handlers)
    assert "Google sign-out could not be completed" in source
    assert "Google sign-out failed" in source
