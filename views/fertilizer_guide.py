"""Fertilizer and soil nutrient guide."""
from __future__ import annotations

import streamlit as st

from src.recommendations.guides import FERTILIZER_GUIDE, FERTILIZER_WARNINGS
from views import components as ui


def render(user: dict) -> None:
    ui.section_title("Fertilizer guide", "Understand soil nutrients and how fertilizers are used responsibly.")

    for warning in FERTILIZER_WARNINGS:
        ui.alert(warning, "warn")

    icons = {
        "nitrogen": "🟢",
        "phosphorus": "🟣",
        "potassium": "🟠",
        "ph": "🧪",
        "organic": "🍃",
        "application": "💧",
    }
    for key in ("nitrogen", "phosphorus", "potassium", "ph", "organic", "application"):
        entry = FERTILIZER_GUIDE[key]
        with st.expander(
            entry["title"],
            expanded=key in ("nitrogen", "application"),
            icon=icons.get(key, "🌿"),
        ):
            st.markdown(f"**Role.** {entry['role']}")
            st.markdown(f"**Deficiency signs.** {entry['deficiency']}")
            st.markdown(f"**Excess / risks.** {entry['excess']}")
            st.markdown(f"**Common sources.** {entry['sources']}")
            st.markdown(f"**Application principles.** {entry['principles']}")

    st.divider()
    st.markdown("### Next steps")
    st.markdown(
        "- Get a soil test before planning fertilizer applications.\n"
        "- Match nutrient rates to the crop stage and local recommendations.\n"
        "- Follow product labels and official extension advisories.\n"
        "- This guide is educational and does not calculate dosages."
    )
    ui.footer()
