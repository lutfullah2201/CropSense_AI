"""Crop information guide."""
from __future__ import annotations

import streamlit as st

from src.recommendations.guides import CROP_CATEGORIES, CROP_GUIDE, crop_guide_entry, search_crops
from views import components as ui


def _render_crop(crop: str, expanded: bool = False) -> None:
    guide = crop_guide_entry(crop)
    with st.expander(
        f"{crop.capitalize()} · {guide.get('category', '')}",
        expanded=expanded,
        icon=guide.get("emoji", "🌱"),
    ):
        st.markdown(f"**Description.** {guide.get('description', '')}")
        cols = st.columns(2)
        rows = [
            ("Suitable soil", guide.get("soil", "")),
            ("Temperature", guide.get("temperature", "")),
            ("Water requirement", guide.get("water", "")),
            ("Rainfall", guide.get("rainfall", "")),
            ("Growing season", guide.get("season", "")),
            ("Cultivation duration", guide.get("duration", "")),
        ]
        for index, (label, value) in enumerate(rows):
            with cols[index % 2]:
                st.markdown(f"**{label}**  \n{value}")
        st.markdown(f"**Cultivation guidance.** {guide.get('guidance', '')}")
        st.markdown(f"**Common problems.** {guide.get('problems', '')}")
        st.markdown(f"**Harvesting.** {guide.get('harvest', '')}")


def render(user: dict) -> None:
    ui.section_title(
        "Crop guide",
        f"Reference information for all {len(CROP_GUIDE)} crops supported by the prediction model.",
    )

    focus = st.session_state.pop("crop_guide_focus", None)
    cols = st.columns([2, 1])
    with cols[0]:
        query = st.text_input("Search crops", placeholder="Search by name or description")
    with cols[1]:
        category = st.selectbox("Category", ["All"] + CROP_CATEGORIES)

    crops = search_crops(query, category)
    st.caption(f"{len(crops)} crop(s)")
    if not crops:
        ui.empty_state("No crops found", "Try a different search term or category.", "🔍")
        ui.footer()
        return

    if focus and focus in CROP_GUIDE:
        _render_crop(focus, expanded=True)

    for crop in crops:
        if crop == focus:
            continue
        _render_crop(crop)

    ui.footer()
