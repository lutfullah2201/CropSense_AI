"""Settings view: preferences, notifications, system status and logout."""
from __future__ import annotations

import streamlit as st

from src.authentication.auth import logout_session
from src.database.repository import database_status, get_repository, is_using_mongodb
from src.prediction.pipeline import load_metadata, model_ready
from src.recommendations.guides import INDIAN_STATES, SEASONS
from views import components as ui


def render(user: dict) -> None:
    ui.section_title("Settings", "Manage your preferences and review system status.")

    repository = get_repository()
    preferences = repository.get_preferences(user["id"]) or {}

    pref_tab, system_tab = st.tabs(["Preferences", "System & account"])

    with pref_tab:
        with st.form("preferences_form"):
            st.markdown("**Location preferences**")
            location = preferences.get("preferred_location", {}) or {}
            cols = st.columns(2)
            with cols[0]:
                state = st.selectbox(
                    "Preferred state", INDIAN_STATES,
                    index=INDIAN_STATES.index(location.get("state")) if location.get("state") in INDIAN_STATES else 0,
                )
            with cols[1]:
                district = st.text_input("Preferred district", value=location.get("district", ""))

            st.markdown("**Display preferences**")
            cols2 = st.columns(2)
            with cols2[0]:
                language = st.selectbox(
                    "Preferred language",
                    ["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"],
                    index=["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"].index(
                        preferences.get("preferred_language", "English")
                    ) if preferences.get("preferred_language") in ["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Kannada"] else 0,
                )
            with cols2[1]:
                default_season = st.selectbox(
                    "Default season", SEASONS,
                    index=SEASONS.index((preferences.get("dashboard", {}) or {}).get("default_season", "Kharif"))
                    if (preferences.get("dashboard", {}) or {}).get("default_season", "Kharif") in SEASONS else 0,
                )

            notify = st.checkbox(
                "Show weather notifications on the dashboard",
                value=(preferences.get("settings", {}) or {}).get("weather_notifications", True),
            )
            submitted = st.form_submit_button("Save preferences", use_container_width=True)
        if submitted:
            repository.upsert_preferences(
                user["id"],
                {
                    "preferred_location": {"state": state, "district": district.strip()},
                    "preferred_language": language,
                    "dashboard": {"default_season": default_season},
                    "settings": {"weather_notifications": notify},
                },
            )
            st.success("Preferences saved.")
            st.rerun()

    with system_tab:
        database = database_status()
        ready, model_message = model_ready()
        metadata = load_metadata()

        st.markdown("**System status**")
        st.markdown(f"- Database backend: {'MongoDB Atlas' if is_using_mongodb() else 'Local fallback store'}")
        st.write(database["message"])
        st.markdown(f"- AI model: {model_message}")

        if metadata.get("metrics"):
            metrics = metadata["metrics"]
            cols = st.columns(3)
            cols[0].metric("Algorithm", metadata.get("algorithm", "—"))
            cols[1].metric("Test accuracy", f"{metrics.get('test_accuracy', 0):.2%}")
            cols[2].metric("CV accuracy", f"{metrics.get('cv_mean_accuracy', 0):.2%}")
            st.caption(
                f"Trained (UTC): {metadata.get('trained_at', '—')} · "
                f"Features: {', '.join(metadata.get('features', []))} · "
                f"Crops: {len(metadata.get('classes', []))}"
            )

        st.divider()
        st.markdown("**Account**")
        st.write(f"Signed in as **{user.get('username')}** ({user.get('email')})")
        if st.button("Log out", use_container_width=True):
            logout_session()
            st.rerun()

        st.divider()
        st.markdown("**Data & privacy**")
        st.markdown(
            "- Your predictions and reports are visible only to your account.\n"
            "- Passwords are stored as bcrypt hashes, never in plain text.\n"
            "- Weather data is provided by Open-Meteo."
        )

    ui.footer()
