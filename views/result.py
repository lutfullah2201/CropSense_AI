"""Shared renderer for a saved prediction result."""
from __future__ import annotations

import streamlit as st

from src.database.mongo import DatabaseUnavailableError
from src.prediction.service import create_report
from src.recommendations.guides import crop_guide_entry
from src.utilities.logger import get_logger
from views import components as ui

logger = get_logger("views.result")


def render_weather_block(weather: dict) -> None:
    current = weather.get("current", {})
    cols = st.columns(4)
    cols[0].metric("Temperature", f"{current.get('temperature', '-')} °C")
    cols[1].metric("Humidity", f"{current.get('humidity', '-')} %")
    cols[2].metric("Rainfall", f"{current.get('precipitation', '-')} mm")
    cols[3].metric("Wind speed", f"{current.get('wind_speed', '-')} km/h")
    st.caption(f"Conditions: {current.get('condition', '-')} · Updated {weather.get('updated_at', '-')}")

    forecast = weather.get("forecast") or []
    if forecast:
        st.markdown("**5-day forecast**")
        st.dataframe(
            [
                {
                    "Date": day.get("date"),
                    "Max °C": day.get("temp_max"),
                    "Min °C": day.get("temp_min"),
                    "Rain mm": day.get("precipitation"),
                    "Conditions": day.get("condition"),
                }
                for day in forecast
            ],
            use_container_width=True,
            hide_index=True,
        )
    for note in weather.get("context", []):
        ui.alert(note, "info")


def _download_report(user: dict, prediction: dict, weather, key_prefix: str) -> None:
    try:
        record = create_report(user, prediction, weather=weather)
    except DatabaseUnavailableError as exc:
        st.error(f"Could not save report metadata: {exc}")
        return
    try:
        with open(record["storage_path"], "rb") as handle:
            data = handle.read()
    except OSError as exc:
        st.error(f"Report generated but could not be read: {exc}")
        return
    st.download_button(
        "Download PDF report",
        data=data,
        file_name=record["filename"],
        mime="application/pdf",
        use_container_width=True,
        key=f"{key_prefix}_dl_{record['report_id']}",
    )


def render_prediction_result(
    prediction: dict,
    user: dict,
    *,
    weather=None,
    key_prefix: str = "res",
    allow_delete: bool = False,
) -> None:
    crop = prediction.get("predicted_crop", "")
    guide = crop_guide_entry(crop)
    ui.result_hero(crop, prediction.get("confidence"), guide.get("description", ""))

    if prediction.get("out_of_range"):
        ui.alert(
            "Some inputs fall outside the range seen during training "
            f"({', '.join(prediction['out_of_range'])}). Treat this recommendation with extra caution.",
            "warn",
        )
    ui.confidence_disclaimer()

    left, right = st.columns([1.15, 1], gap="large")

    labels = {
        "N": "Nitrogen (N)", "P": "Phosphorus (P)", "K": "Potassium (K)",
        "temperature": "Temperature", "humidity": "Humidity", "ph": "Soil pH", "rainfall": "Rainfall",
    }
    units = {"N": "kg/ha", "P": "kg/ha", "K": "kg/ha", "temperature": "°C", "humidity": "%", "ph": "pH", "rainfall": "mm"}

    with left:
        with ui.card():
            st.markdown("### Input parameters")
            inputs = prediction.get("inputs", {})
            fields = "".join(
                f'<div class="cs-field"><span class="k">{labels.get(k, k)}</span>'
                f'<span class="v">{inputs[k]:.2f} {units.get(k, "")}</span></div>'
                for k in inputs
            )
            st.markdown(f'<div class="cs-fields">{fields}</div>', unsafe_allow_html=True)

            meta = [
                ("Location", prediction.get("location", {}).get("label") or "Not specified"),
                ("Season", prediction.get("season") or "Not specified"),
                ("Model version", prediction.get("model_version", "unknown")),
                ("Predicted at", ui.format_datetime(prediction.get("created_at"))),
            ]
            meta_fields = "".join(
                f'<div class="cs-field"><span class="k">{key}</span><span class="v">{value}</span></div>'
                for key, value in meta
            )
            st.markdown(f'<div class="cs-fields meta">{meta_fields}</div>', unsafe_allow_html=True)

        soil = prediction.get("soil_analysis") or {}
        if soil:
            with ui.card():
                st.markdown("### Soil quality analysis")
                st.markdown(
                    f"**Overall:** {soil.get('quality', '-')} · **pH status:** {soil.get('ph_status', '-')}"
                )
                for note in soil.get("recommendations", []):
                    st.markdown(f"- {note}")

    with right:
        with ui.card():
            st.markdown("### Why this crop?")
            st.write(prediction.get("explanation", "The model selected this crop from the supplied conditions."))

        alternatives = prediction.get("alternatives") or []
        if alternatives:
            with ui.card():
                st.markdown("### Alternative crops")
                for item in alternatives:
                    st.markdown(
                        f"{crop_guide_entry(item.get('crop', '')).get('emoji', '🌱')} "
                        f"**{str(item.get('crop', '')).capitalize()}** — {item.get('probability', 0):.1%}"
                    )

        if weather:
            with ui.card():
                st.markdown("### Weather at prediction time")
                st.write(weather.get("label") or weather.get("location", {}).get("label", ""))
                st.write(f"{weather.get('current', {}).get('temperature', '-')} °C · "
                         f"{weather.get('current', {}).get('condition', '-')}")

    st.markdown("### Cultivation guidance")
    gcols = st.columns(3)
    guidance = [
        ("Suitable soil", guide.get("soil", "")),
        ("Temperature", guide.get("temperature", "")),
        ("Water requirement", guide.get("water", "")),
        ("Rainfall", guide.get("rainfall", "")),
        ("Growing season", guide.get("season", "")),
        ("Duration", guide.get("duration", "")),
    ]
    for index, (label, value) in enumerate(guidance):
        with gcols[index % 3]:
            st.markdown(f"**{label}**  \n{value}")
    st.markdown(f"**Cultivation guidance.** {guide.get('guidance', '')}")
    st.markdown(f"**Common problems.** {guide.get('problems', '')}")
    st.markdown(f"**Harvesting.** {guide.get('harvest', '')}")

    st.divider()
    action_left, action_mid, action_right = st.columns(3)
    with action_left:
        _download_report(user, prediction, weather, key_prefix)
    with action_mid:
        if st.button("Open crop guide", use_container_width=True, key=f"{key_prefix}_guide"):
            st.session_state.page = "crop_guide"
            st.session_state.crop_guide_focus = crop
            st.rerun()
    with action_right:
        if st.button("Open fertilizer guide", use_container_width=True, key=f"{key_prefix}_fert"):
            st.session_state.page = "fertilizer_guide"
            st.rerun()

    if allow_delete:
        st.divider()
        confirm_key = f"{key_prefix}_confirm_delete"
        if st.session_state.get(confirm_key):
            st.warning("Delete this prediction permanently? This cannot be undone.")
            yes, no = st.columns(2)
            with yes:
                if st.button("Yes, delete", use_container_width=True, key=f"{key_prefix}_yes"):
                    from src.database.repository import get_repository

                    get_repository().delete_prediction(prediction["prediction_id"], user["id"])
                    st.session_state.pop(confirm_key, None)
                    st.session_state.pop("history_detail", None)
                    st.success("Prediction deleted.")
                    st.rerun()
            with no:
                if st.button("Cancel", use_container_width=True, key=f"{key_prefix}_no"):
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
        else:
            if st.button("Delete this prediction", use_container_width=True, key=f"{key_prefix}_del"):
                st.session_state[confirm_key] = True
                st.rerun()
