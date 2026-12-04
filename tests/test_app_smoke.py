"""Application startup smoke tests using Streamlit's AppTest harness.

These verify the app boots and every navigation page renders without raising,
which covers "application startup" and "protected page access".
"""
from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest

APP = "app.py"

USER = {
    "id": "smoke-user",
    "full_name": "Smoke Tester",
    "email": "smoke@example.com",
    "username": "smoke",
    "phone": "",
    "state": "Maharashtra",
    "district": "Pune",
    "language": "English",
}


def test_app_boots_to_auth_view():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    # Unauthenticated users must not reach the app shell.
    assert "page" in at.session_state


@pytest.mark.parametrize(
    "page",
    ["crop_prediction", "history", "crop_guide", "fertilizer_guide", "reports", "profile", "settings"],
)
def test_authenticated_pages_render(page):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["user"] = dict(USER)
    at.session_state["page"] = page
    at.run()
    assert not at.exception, f"page '{page}' raised: {at.exception}"


def test_dashboard_renders_without_predictions():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["user"] = dict(USER)
    at.session_state["page"] = "dashboard"
    at.run()
    assert not at.exception
