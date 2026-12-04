"""CropSense AI - application entry point.

Run with:
    streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from config import settings
from src.authentication.auth import current_user, is_authenticated, logout_session
from views import components as ui

st.set_page_config(
    page_title=f"{settings.APP_NAME} · Crop Recommendation",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------
# Navigation definition
# --------------------------------------------------------------------------
NAV_ITEMS = [
    ("dashboard", "Dashboard", "📊"),
    ("crop_prediction", "Crop Prediction", "🌾"),
    ("history", "Prediction History", "🕘"),
    ("crop_guide", "Crop Guide", "📚"),
    ("fertilizer_guide", "Fertilizer Guide", "🧪"),
    ("reports", "Reports", "📄"),
    ("profile", "My Profile", "👤"),
    ("settings", "Settings", "⚙️"),
]

PAGE_LABELS = {key: label for key, label, _ in NAV_ITEMS}


def _dispatch(key: str, user: dict) -> None:
    if key == "dashboard":
        from views import dashboard
        dashboard.render(user)
    elif key == "crop_prediction":
        from views import crop_prediction
        crop_prediction.render(user)
    elif key == "weather":
        from views import weather
        weather.render(user)
    elif key == "history":
        from views import history
        history.render(user)
    elif key == "crop_guide":
        from views import crop_guide
        crop_guide.render(user)
    elif key == "fertilizer_guide":
        from views import fertilizer_guide
        fertilizer_guide.render(user)
    elif key == "reports":
        from views import reports
        reports.render(user)
    elif key == "profile":
        from views import profile
        profile.render(user)
    elif key == "settings":
        from views import settings as settings_view
        settings_view.render(user)
    else:
        from views import dashboard
        dashboard.render(user)


def _render_sidebar(user: dict) -> str:
    ui.sidebar_brand()
    ui.sidebar_user_card(user)
    ui.sidebar_label("Navigation")

    active = st.session_state.page
    if active not in PAGE_LABELS:
        active = "dashboard"

    for key, label, icon in NAV_ITEMS:
        if st.sidebar.button(label, key=f"nav_{key}", use_container_width=True, icon=icon):
            st.session_state.page = key
            st.session_state.pop("history_detail", None)
            st.rerun()

    st.sidebar.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)
    st.sidebar.markdown("---")
    if st.sidebar.button("Logout", key="nav_logout", use_container_width=True, icon="🚪"):
        logout_session()
        st.rerun()

    # Highlight the active navigation item (uses Streamlit's st-key- classes).
    st.markdown(
        f"""<style>
        .st-key-nav_{active} button {{
            background: linear-gradient(135deg, #35935f, #1f6b45) !important;
            color: #ffffff !important;
            box-shadow: 0 8px 18px rgba(0,0,0,.22) !important;
        }}
        </style>""",
        unsafe_allow_html=True,
    )
    return active


def main() -> None:
    if "page" not in st.session_state:
        st.session_state.page = "dashboard"

    ui.load_css()

    if not is_authenticated():
        from views import auth
        auth.render()
        return

    user = current_user()
    active = _render_sidebar(user)
    ui.topbar(PAGE_LABELS.get(active, "Dashboard"), user)
    _dispatch(active, user)


main()
