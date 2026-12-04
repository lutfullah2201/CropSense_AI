"""Dashboard view with real, user-specific statistics."""
from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.prediction.service import user_statistics
from src.recommendations.guides import crop_guide_entry
from src.weather.service import WeatherUnavailableError, get_weather, geocode
from views import components as ui

_GREEN_SEQUENCE = ["#123c2b", "#24794b", "#36a66a", "#6cbb8b", "#a8d7b8"]


def _dashboard_weather(user: dict):
    place = ", ".join(part for part in [user.get("district"), user.get("state"), "India"] if part)
    if not place:
        return None
    cached = st.session_state.get("dash_weather")
    if cached and cached.get("place") == place:
        return cached.get("data")
    try:
        geo = geocode(place)
        data = get_weather(geo["latitude"], geo["longitude"], geo["label"])
        st.session_state["dash_weather"] = {"place": place, "data": data}
        return data
    except WeatherUnavailableError:
        st.session_state["dash_weather"] = {"place": place, "data": None}
        return None


def _open_prediction(prediction_id: str) -> None:
    st.session_state["history_detail"] = prediction_id
    st.session_state.page = "history"
    st.rerun()


def render(user: dict) -> None:
    ui.section_title(
        f"Welcome back, {user.get('full_name', user.get('username'))}",
        "Your farm intelligence at a glance.",
    )

    stats = user_statistics(user["id"])
    weather = _dashboard_weather(user)
    latest = stats["latest"]
    location_label = ", ".join(part for part in [user.get("district"), user.get("state")] if part) or "Not set"

    row = st.columns(3)
    with row[0]:
        st.markdown(ui.stat_card("Total predictions", str(stats["total_predictions"]), "Saved in your history", "🌾"), unsafe_allow_html=True)
    with row[1]:
        st.markdown(ui.stat_card("Most recommended crop",
                                 str(stats["most_recommended"]).capitalize() if stats["most_recommended"] else "—",
                                 "Based on your predictions", "🏆"), unsafe_allow_html=True)
    with row[2]:
        latest_text = ui.format_datetime(latest.get("created_at")) if latest else "—"
        st.markdown(ui.stat_card("Latest prediction", latest_text,
                                 str(latest.get("predicted_crop", "")).capitalize() if latest else "No predictions yet", "🕒"), unsafe_allow_html=True)

    row2 = st.columns(3)
    with row2[0]:
        if weather:
            st.markdown(ui.stat_card("Current weather", f"{weather['current'].get('temperature', '-')} °C",
                                     str(weather["current"].get("condition", "")), "☁️"), unsafe_allow_html=True)
        else:
            st.markdown(ui.stat_card("Current weather", "Unavailable", "Weather service offline", "☁️"), unsafe_allow_html=True)
    with row2[1]:
        st.markdown(ui.stat_card("Saved reports", str(stats["total_reports"]), "PDF reports generated", "📄"), unsafe_allow_html=True)
    with row2[2]:
        st.markdown(ui.stat_card("Selected location", location_label, "Change it in Profile", "📍"), unsafe_allow_html=True)

    st.write("")
    if st.button("➕ Start a new crop prediction", use_container_width=False):
        st.session_state.page = "crop_prediction"
        st.rerun()

    st.divider()

    if stats["total_predictions"] == 0:
        ui.empty_state(
            "No predictions yet",
            "Run your first crop prediction to see distribution and activity charts here.",
        )
        ui.footer()
        return

    chart_row = st.columns(2)
    with chart_row[0]:
        with ui.card():
            st.markdown("### Crop prediction distribution")
            figures = [[crop.capitalize(), count] for crop, count in stats["crop_counts"].items()]
            figure = px.bar(x=[f[0] for f in figures], y=[f[1] for f in figures],
                            labels={"x": "Crop", "y": "Predictions"}, color=[f[1] for f in figures],
                            color_continuous_scale="Greens")
            figure.update_layout(showlegend=False, coloraxis_showscale=False, margin=dict(l=10, r=10, t=10, b=10), height=320)
            st.plotly_chart(figure, use_container_width=True)

    with chart_row[1]:
        with ui.card():
            st.markdown("### Prediction activity over time")
            months = list(stats["monthly"].keys())
            values = list(stats["monthly"].values())
            figure = px.line(x=months, y=values, markers=True, labels={"x": "Month", "y": "Predictions"})
            figure.update_traces(line_color="#24794b")
            figure.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320)
            st.plotly_chart(figure, use_container_width=True)

    chart_row2 = st.columns(2)
    with chart_row2[0]:
        with ui.card():
            st.markdown("### Most recommended crops")
            top = list(stats["crop_counts"].items())[:6][::-1]
            figure = px.bar(x=[c[1] for c in top], y=[c[0].capitalize() for c in top], orientation="h",
                            labels={"x": "Predictions", "y": ""}, color=[c[1] for c in top],
                            color_continuous_scale="Greens")
            figure.update_layout(showlegend=False, coloraxis_showscale=False, margin=dict(l=10, r=10, t=10, b=10), height=300)
            st.plotly_chart(figure, use_container_width=True)

    with chart_row2[1]:
        with ui.card():
            st.markdown("### Seasonal prediction overview")
            seasons = list(stats["seasonal"].keys())
            figure = px.pie(names=seasons, values=list(stats["seasonal"].values()), hole=0.55,
                            color_discrete_sequence=_GREEN_SEQUENCE)
            figure.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=300)
            st.plotly_chart(figure, use_container_width=True)

    st.divider()
    ui.section_title("Recent activity", "Your five most recent predictions")
    recent = sorted(stats["predictions"], key=lambda p: str(p.get("created_at", "")), reverse=True)[:5]
    for prediction in recent:
        cols = st.columns([2, 2, 2, 1.2, 1.3, 1.3])
        crop = str(prediction.get("predicted_crop", "")).capitalize()
        cols[0].markdown(f"**{crop}**  \n{crop_guide_entry(prediction.get('predicted_crop', '')).get('emoji', '🌱')} crop")
        cols[1].markdown(f"**Date**  \n{ui.format_datetime(prediction.get('created_at'))}")
        cols[2].markdown(f"**Location**  \n{prediction.get('location', {}).get('label') or '—'}")
        cols[3].markdown(f"**Status**  \n{'✓ Saved' if prediction.get('prediction_id') else '—'}")
        with cols[4]:
            if st.button("View details", key=f"dash_view_{prediction.get('prediction_id')}", use_container_width=True):
                _open_prediction(prediction.get("prediction_id"))
        with cols[5]:
            if st.button("Reports", key=f"dash_rep_{prediction.get('prediction_id')}", use_container_width=True):
                st.session_state.page = "reports"
                st.rerun()

    ui.footer()
