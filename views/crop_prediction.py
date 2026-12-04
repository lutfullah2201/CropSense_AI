"""Crop prediction view."""
from __future__ import annotations

import streamlit as st

from src.database.mongo import DatabaseUnavailableError
from src.prediction.pipeline import FEATURE_META, FEATURE_NAMES, predict
from src.prediction.service import save_prediction
from src.recommendations.guides import INDIAN_STATES, SEASONS, SOIL_TYPES, analyze_soil_quality
from src.utilities.validators import FEATURE_RANGES, ValidationError, validate_feature
from src.weather.service import WeatherUnavailableError, get_weather, geocode
from views import components as ui
from views.result import render_prediction_result

_DEFAULT_DISTRICTS = {
    "Maharashtra": ["Pune", "Nashik", "Nagpur", "Aurangabad", "Solapur"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar", "Patiala"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Varanasi", "Agra", "Meerut"],
    "Karnataka": ["Bengaluru", "Mysuru", "Belagavi", "Hubballi"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Salem"],
    "Gujarat": ["Ahmedabad", "Surat", "Rajkot", "Vadodara"],
    "West Bengal": ["Kolkata", "Howrah", "Siliguri", "Durgapur"],
    "Madhya Pradesh": ["Bhopal", "Indore", "Jabalpur", "Gwalior"],
}


def _widget_key(name: str) -> str:
    return f"cp_{name}"


def _reset_inputs() -> None:
    for name in FEATURE_NAMES:
        st.session_state[_widget_key(name)] = FEATURE_META[name]["default"]


def _ensure_defaults(user: dict) -> None:
    for name in FEATURE_NAMES:
        st.session_state.setdefault(_widget_key(name), FEATURE_META[name]["default"])
    st.session_state.setdefault("cp_state", user.get("state") or INDIAN_STATES[0])
    st.session_state.setdefault("cp_district", user.get("district") or "")
    st.session_state.setdefault("cp_season", "Kharif")
    st.session_state.setdefault("cp_soil_type", SOIL_TYPES[0])
    st.session_state.setdefault("cp_fetch_weather", True)


def _render_form(user: dict) -> None:
    _ensure_defaults(user)

    with st.form("prediction_form"):
        st.markdown("#### Soil nutrients")
        cols = st.columns(3)
        for index, name in enumerate(("N", "P", "K")):
            meta = FEATURE_META[name]
            with cols[index]:
                st.number_input(
                    f"{meta['label']} ({meta['unit']})",
                    min_value=float(meta["min"]),
                    max_value=float(meta["max"]),
                    step=float(meta["step"]),
                    key=_widget_key(name),
                    help=meta["help"],
                )

        st.markdown("#### Climate conditions")
        cols = st.columns(4)
        for index, name in enumerate(("temperature", "humidity", "ph", "rainfall")):
            meta = FEATURE_META[name]
            with cols[index]:
                st.number_input(
                    f"{meta['label']} ({meta['unit']})",
                    min_value=float(meta["min"]),
                    max_value=float(meta["max"]),
                    step=float(meta["step"]),
                    key=_widget_key(name),
                    help=meta["help"],
                )

        st.markdown("#### Farm location and season")
        cols = st.columns(3)
        with cols[0]:
            st.selectbox("Soil type", SOIL_TYPES, key="cp_soil_type")
        with cols[1]:
            st.selectbox("State / UT", INDIAN_STATES, key="cp_state")
        with cols[2]:
            st.selectbox("Growing season", SEASONS, key="cp_season")

        district_options = _DEFAULT_DISTRICTS.get(st.session_state.get("cp_state"), [])
        if district_options:
            current = st.session_state.get("cp_district", "")
            options = [""] + district_options
            if current and current not in options:
                options.append(current)
            st.selectbox(
                "District", options,
                index=options.index(current) if current in options else 0,
                key="cp_district_select",
            )
        else:
            st.text_input("District / city", key="cp_district", placeholder="e.g. Nashik")

        st.checkbox(
            "Fetch current weather for this location (optional)",
            key="cp_fetch_weather",
            help="Weather context is added to the result and report when available.",
        )

        submit_col, reset_col = st.columns(2)
        with submit_col:
            submitted = st.form_submit_button("Predict best crop", use_container_width=True)
        with reset_col:
            reset = st.form_submit_button("Reset inputs", use_container_width=True)

    if reset:
        _reset_inputs()
        st.rerun()

    if submitted:
        _run_prediction(user)


def _district(user: dict) -> str:
    return st.session_state.get("cp_district_select") or st.session_state.get("cp_district") or user.get("district", "")


def _run_prediction(user: dict) -> None:
    values: dict[str, float] = {}
    try:
        for name in FEATURE_NAMES:
            values[name] = validate_feature(name, st.session_state[_widget_key(name)])
    except ValidationError as exc:
        st.error(str(exc))
        return

    state = st.session_state.get("cp_state", "")
    district = _district(user)
    season = st.session_state.get("cp_season", "")
    location = {
        "state": state,
        "district": district,
        "soil_type": st.session_state.get("cp_soil_type", ""),
        "label": ", ".join(part for part in [district, state, "India"] if part),
    }

    weather = None
    if st.session_state.get("cp_fetch_weather"):
        place = ", ".join(part for part in [district, state, "India"] if part)
        try:
            geo = geocode(place)
            weather = get_weather(geo["latitude"], geo["longitude"], geo["label"])
            st.session_state["cp_weather_cache"] = weather
        except WeatherUnavailableError as exc:
            st.session_state["cp_weather_cache"] = None
            st.warning(f"Weather unavailable: {exc}")

    try:
        result = predict(values)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Prediction failed: {exc}")
        return

    try:
        document = save_prediction(
            user["id"], result, location=location, season=season, weather=weather
        )
    except DatabaseUnavailableError as exc:
        st.error(f"Could not save the prediction: {exc}")
        return

    st.session_state["last_prediction"] = document
    st.session_state["last_weather"] = weather
    st.rerun()


def render(user: dict) -> None:
    ui.section_title("Crop prediction", "Enter your soil and climate readings to get a real model recommendation.")

    if st.session_state.get("last_prediction"):
        prediction = st.session_state["last_prediction"]
        weather = st.session_state.get("last_weather")
        if st.button("← Start a new prediction", type="secondary"):
            st.session_state.pop("last_prediction", None)
            st.session_state.pop("last_weather", None)
            st.rerun()
        render_prediction_result(prediction, user, weather=weather, key_prefix="new")
        return

    _render_form(user)

    # Live soil quality preview from the current widget values.
    current = {name: st.session_state.get(_widget_key(name), 0.0) for name in FEATURE_NAMES}
    soil = analyze_soil_quality(current["N"], current["P"], current["K"], current["ph"])
    with ui.card():
        st.markdown(f"### Live soil quality: {soil['quality']}")
        st.markdown(f"**pH status:** {soil['ph_status']}")
        for note in soil["recommendations"]:
            st.markdown(f"- {note}")

    with st.expander("Input ranges supported by the model"):
        st.dataframe(
            [{"Feature": FEATURE_META[n]["label"], "Unit": FEATURE_META[n]["unit"],
              "Min": FEATURE_RANGES[n][0], "Max": FEATURE_RANGES[n][1]} for n in FEATURE_NAMES],
            use_container_width=True, hide_index=True,
        )
