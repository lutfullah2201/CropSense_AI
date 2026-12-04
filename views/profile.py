"""My profile view: view and update account details, change password."""
from __future__ import annotations

import streamlit as st

from src.authentication.auth import current_user
from src.authentication.security import hash_password, verify_password
from src.database.repository import get_repository
from src.recommendations.guides import INDIAN_STATES
from src.utilities.validators import ValidationError, validate_password
from views import components as ui


def _refresh_session(user_id: str) -> None:
    document = get_repository().get_user_by_id(user_id)
    if document:
        st.session_state["user"] = {
            "id": document.get("id"),
            "full_name": document.get("full_name", ""),
            "email": document.get("email", ""),
            "username": document.get("username", ""),
            "phone": document.get("phone", ""),
            "state": document.get("state", ""),
            "district": document.get("district", ""),
            "language": document.get("language", "English"),
        }


def render(user: dict) -> None:
    ui.section_title("My profile", "Keep your account details up to date.")

    document = get_repository().get_user_by_id(user["id"]) or {}

    info = st.columns(3)
    info[0].metric("Username", document.get("username", user.get("username", "")))
    info[1].metric("Email", document.get("email", user.get("email", "")))
    info[2].metric("Member since", ui.format_datetime(document.get("created_at")))

    detail_tab, password_tab = st.tabs(["Profile details", "Change password"])

    with detail_tab:
        with st.form("profile_form"):
            cols = st.columns(2)
            with cols[0]:
                full_name = st.text_input("Full name", value=document.get("full_name", ""))
                phone = st.text_input("Phone number", value=document.get("phone", "") or "")
                state = st.selectbox(
                    "State", INDIAN_STATES,
                    index=INDIAN_STATES.index(document.get("state")) if document.get("state") in INDIAN_STATES else 0,
                )
            with cols[1]:
                district = st.text_input("District", value=document.get("district", "") or "")
                language = st.selectbox(
                    "Preferred language",
                    ["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"],
                    index=["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"].index(
                        document.get("language", "English")
                    ) if document.get("language") in ["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"] else 0,
                )
            submitted = st.form_submit_button("Save changes", use_container_width=True)
        if submitted:
            changes = {
                "full_name": full_name.strip(),
                "phone": phone.strip(),
                "state": state,
                "district": district.strip(),
                "language": language,
            }
            get_repository().update_user(user["id"], changes)
            _refresh_session(user["id"])
            st.success("Profile updated.")
            st.rerun()

    with password_tab:
        with st.form("password_form"):
            current_password = st.text_input("Current password", type="password")
            new_password = st.text_input("New password", type="password")
            confirm_password = st.text_input("Confirm new password", type="password")
            submitted = st.form_submit_button("Update password", use_container_width=True)
        if submitted:
            if not verify_password(current_password, document.get("password_hash", "")):
                st.error("Your current password is incorrect.")
            else:
                try:
                    validate_password(new_password)
                    if new_password != confirm_password:
                        raise ValidationError("New passwords do not match.")
                except ValidationError as exc:
                    st.error(str(exc))
                else:
                    get_repository().update_user(user["id"], {"password_hash": hash_password(new_password)})
                    st.success("Password updated successfully.")

    ui.footer()
