"""Weather and location view."""
from __future__ import annotations

import streamlit as st

from src.recommendations.guides import INDIAN_STATES
from src.weather.service import WeatherUnavailableError, get_weather, geocode
from views import components as ui
from views.result import render_weather_block


def _load(latitude: float, longitude: float, label: str) -> None:
    try:
        st.session_state["weather_view"] = get_weather(latitude, longitude, label)
    except WeatherUnavailableError as exc:
        st.error(str(exc))


def render(user: dict) -> None:
    ui.section_title("Weather & location", "Live conditions and a short forecast for your farm location.")

    saved_label = ", ".join(part for part in [user.get("district"), user.get("state"), "India"] if part)
    location_tab, manual_tab = st.tabs(["Search by place", "Saved location"])

    with location_tab:
        with st.form("weather_search"):
            query = st.text_input("Search any place", placeholder="e.g. Nashik, Maharashtra, India")
            submitted = st.form_submit_button("Get weather", use_container_width=True)
        if submitted and query.strip():
            try:
                location = geocode(query)
            except WeatherUnavailableError as exc:
                st.error(str(exc))
            else:
                _load(location["latitude"], location["longitude"], location["label"])

    with manual_tab:
        with st.form("weather_saved"):
            st.caption(f"Saved location: {saved_label or 'not set'}")
            state = st.selectbox("State", INDIAN_STATES,
                                 index=INDIAN_STATES.index(user["state"]) if user.get("state") in INDIAN_STATES else 0)
            district = st.text_input("District / city", value=user.get("district", ""))
            submitted = st.form_submit_button("Get weather for this location", use_container_width=True)
        if submitted:
            place = ", ".join(part for part in [district, state, "India"] if part)
            try:
                location = geocode(place)
            except WeatherUnavailableError as exc:
                st.error(str(exc))
            else:
                _load(location["latitude"], location["longitude"], location["label"])

    st.divider()
    weather = st.session_state.get("weather_view")
    if not weather:
        ui.empty_state("No weather loaded", "Search for a place or use your saved location above.", "☁️")
        ui.alert(
            "Weather is provided by Open-Meteo and requires an internet connection. "
            "Crop prediction works even when weather is unavailable.",
            "info",
        )
        ui.footer()
        return

    st.markdown(f"### {weather.get('label') or 'Selected location'}")
    st.caption(f"Coordinates: {weather.get('latitude'):.3f}, {weather.get('longitude'):.3f} · "
               f"Last updated: {weather.get('updated_at')}")
    render_weather_block(weather)

    st.divider()
    st.markdown("### Agricultural context")
    for note in weather.get("context", []):
        ui.alert(note, "ok")

    ui.footer()
