"""Authentication view: login, registration and password reset."""
from __future__ import annotations

import streamlit as st

from src.authentication.auth import (
    authenticate_user,
    login_session,
    register_user,
    reset_password,
)
from src.database.mongo import DatabaseUnavailableError
from src.recommendations.guides import INDIAN_STATES
from src.utilities.validators import ValidationError
from views import components as ui


def _go_to_dashboard() -> None:
    st.session_state.page = "dashboard"
    st.rerun()


def _login_form() -> None:
    with st.form("login_form"):
        login = st.text_input("Username or email", placeholder="you@example.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", use_container_width=True)
    if submitted:
        try:
            user = authenticate_user(login, password)
        except ValidationError as exc:
            st.error(str(exc))
            return
        except DatabaseUnavailableError as exc:
            st.error(f"Database error: {exc}")
            return
        if user:
            login_session(user)
            _go_to_dashboard()
        else:
            st.error("Invalid username/email or password.")


def _register_form() -> None:
    with st.form("register_form"):
        st.markdown("**Create your account**")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full name *")
            email = st.text_input("Email *")
            username = st.text_input("Username *")
            phone = st.text_input("Phone number (optional)")
        with col2:
            state = st.selectbox("State", INDIAN_STATES, index=INDIAN_STATES.index("Maharashtra"))
            district = st.text_input("District", placeholder="e.g. Pune")
            language = st.selectbox("Preferred language", ["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"])
            password = st.text_input("Password *", type="password", help="At least 8 characters with letters and numbers.")
        confirm_password = st.text_input("Confirm password *", type="password")
        submitted = st.form_submit_button("Create account", use_container_width=True)

    if submitted:
        try:
            user = register_user(
                full_name=full_name, email=email, username=username,
                password=password, confirm_password=confirm_password,
                phone=phone, state=state, district=district, language=language,
            )
        except ValidationError as exc:
            st.error(str(exc))
            return
        except DatabaseUnavailableError as exc:
            st.error(f"Database error: {exc}")
            return
        login_session(user)
        st.success("Account created successfully.")
        _go_to_dashboard()


def _reset_form() -> None:
    st.info("Enter your username or email and choose a new password.")
    with st.form("reset_form"):
        login = st.text_input("Username or email")
        new_password = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Reset password", use_container_width=True)
    if submitted:
        try:
            reset_password(login, new_password, confirm)
        except ValidationError as exc:
            st.error(str(exc))
            return
        except DatabaseUnavailableError as exc:
            st.error(f"Database error: {exc}")
            return
        st.success("Password updated. You can now sign in.")


def render() -> None:
    left, right = st.columns([1.05, 1], gap="large")

    with left:
        st.markdown(
            """
            <div class="cs-auth-hero">
              <span class="kicker">✦ AI-POWERED AGRICULTURE</span>
              <h1>Grow smarter,<br>harvest better.</h1>
              <p>CropSense AI turns your soil and climate readings into a clear,
              data-driven crop recommendation with confidence scores, alternative
              crops and a downloadable report.</p>
              <ul>
                <li>Real machine learning predictions from your soil &amp; climate data</li>
                <li>Location-aware weather context via Open-Meteo</li>
                <li>Saved prediction history and professional PDF reports</li>
                <li>Crop and fertilizer guides for every supported crop</li>
              </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown('<div class="cs-section-title">Welcome to CropSense AI</div>', unsafe_allow_html=True)
        st.markdown('<div class="cs-section-sub">Sign in or create an account to continue.</div>', unsafe_allow_html=True)
        login_tab, register_tab, reset_tab = st.tabs(["Sign in", "Register", "Reset password"])
        with login_tab:
            _login_form()
        with register_tab:
            _register_form()
        with reset_tab:
            _reset_form()

    ui.footer()
