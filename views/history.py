"""Prediction history view with search, filters, sorting and pagination."""
from __future__ import annotations

from datetime import datetime, time, timezone

import streamlit as st

from src.database.repository import get_repository
from src.prediction.service import user_statistics
from src.recommendations.guides import crop_guide_entry
from views import components as ui
from views.result import render_prediction_result


def _detail(user: dict) -> None:
    prediction = get_repository().get_prediction(st.session_state["history_detail"], user["id"])
    if not prediction:
        st.session_state.pop("history_detail", None)
        st.warning("That prediction could not be found.")
        return
    if st.button("← Back to history", type="secondary"):
        st.session_state.pop("history_detail", None)
        st.rerun()
    render_prediction_result(prediction, user, weather=prediction.get("weather"), key_prefix="hist", allow_delete=True)


def render(user: dict) -> None:
    ui.section_title("Prediction history", "Every prediction you save is stored securely to your account.")

    if st.session_state.get("history_detail"):
        _detail(user)
        ui.footer()
        return

    stats = user_statistics(user["id"])
    if stats["total_predictions"] == 0:
        ui.empty_state("No history yet", "Your saved predictions will appear here after you run a prediction.")
        if st.button("Start a new prediction"):
            st.session_state.page = "crop_prediction"
            st.rerun()
        ui.footer()
        return

    crops = [""] + sorted(stats["crop_counts"].keys())

    with st.expander("Filters and sorting", expanded=True):
        cols = st.columns(4)
        with cols[0]:
            search = st.text_input("Search", placeholder="Crop or location")
        with cols[1]:
            crop = st.selectbox("Crop", crops, format_func=lambda c: c.capitalize() if c else "All crops")
        with cols[2]:
            location = st.text_input("Location contains", placeholder="e.g. Maharashtra")
        with cols[3]:
            sort_desc = st.selectbox("Sort by date", ["Newest first", "Oldest first"]) == "Newest first"

        date_cols = st.columns(3)
        with date_cols[0]:
            start_date = st.date_input("From date", value=None)
        with date_cols[1]:
            end_date = st.date_input("To date", value=None)
        with date_cols[2]:
            page_size = st.selectbox("Rows per page", [5, 10, 20, 50], index=1)

    start = datetime.combine(start_date, time.min, tzinfo=timezone.utc) if start_date else None
    end = datetime.combine(end_date, time.max, tzinfo=timezone.utc) if end_date else None

    page = st.session_state.get("history_page", 1)
    records, total = get_repository().list_predictions(
        user["id"], search=search, crop=crop, location=location,
        start=start, end=end, sort_desc=sort_desc, page=page, page_size=page_size,
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    st.caption(f"{total} prediction(s) found · page {page} of {total_pages}")

    if not records:
        ui.empty_state("No matching predictions", "Try clearing or changing the filters.")
    else:
        st.dataframe(
            [
                {
                    "Date": ui.format_datetime(r.get("created_at")),
                    "Crop": str(r.get("predicted_crop", "")).capitalize(),
                    "Confidence": f"{r['confidence']:.1%}" if isinstance(r.get("confidence"), (int, float)) else "—",
                    "Location": r.get("location", {}).get("label") or "—",
                    "Season": r.get("season") or "—",
                    "Model": r.get("model_version", "—"),
                    "Prediction ID": r.get("prediction_id"),
                }
                for r in records
            ],
            use_container_width=True,
            hide_index=True,
        )
        for record in records:
            cols = st.columns([4, 1])
            cols[0].markdown(
                f"{crop_guide_entry(record.get('predicted_crop', '')).get('emoji', '🌱')} "
                f"**{str(record.get('predicted_crop', '')).capitalize()}** · "
                f"{ui.format_datetime(record.get('created_at'))} · "
                f"{record.get('location', {}).get('label') or '—'}"
            )
            with cols[1]:
                if st.button("Open", key=f"open_{record.get('prediction_id')}", use_container_width=True):
                    st.session_state["history_detail"] = record.get("prediction_id")
                    st.rerun()

        nav = st.columns([1, 1, 6, 1, 1])
        with nav[0]:
            if st.button("« First", disabled=page <= 1, key="hist_first"):
                st.session_state["history_page"] = 1
                st.rerun()
        with nav[1]:
            if st.button("‹ Prev", disabled=page <= 1, key="hist_prev"):
                st.session_state["history_page"] = page - 1
                st.rerun()
        with nav[3]:
            if st.button("Next ›", disabled=page >= total_pages, key="hist_next"):
                st.session_state["history_page"] = page + 1
                st.rerun()
        with nav[4]:
            if st.button("Last »", disabled=page >= total_pages, key="hist_last"):
                st.session_state["history_page"] = total_pages
                st.rerun()

    ui.footer()
