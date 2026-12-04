"""Reusable UI building blocks shared across views."""
from __future__ import annotations

from datetime import datetime

import streamlit as st

from config import settings
from src.database.repository import database_status
from src.prediction.pipeline import load_metadata, model_ready
from src.recommendations.guides import crop_guide_entry


def load_css() -> None:
    if settings.CSS_PATH.exists():
        st.markdown(f"<style>{settings.CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def card():
    """Return a bordered container that the theme CSS renders as a card.

    A plain ``<div class="cs-card">`` cannot wrap other Streamlit widgets because
    each ``st.markdown`` call is rendered in its own container. ``st.container``
    with ``border=True`` gives us a real wrapper element to style.
    """
    return st.container(border=True)


def topbar(page_label: str, user: dict) -> None:
    ready, message = model_ready()
    status_chip = (
        f'<span class="cs-chip ok"><span class="dot"></span>AI model ready</span>'
        if ready
        else f'<span class="cs-chip warn"><span class="dot"></span>Model unavailable</span>'
    )
    db = database_status()
    db_chip = (
        '<span class="cs-chip info">MongoDB Atlas</span>'
        if db["mode"] == "mongodb"
        else '<span class="cs-chip warn">Local fallback store</span>'
    )
    name = (user.get("full_name") or user.get("username") or "").strip()
    st.markdown(
        f"""
        <div class="cs-topbar">
          <div class="left">
            <div class="mark">🌿</div>
            <div>
              <div class="title">CropSense <span>AI</span></div>
              <div class="crumbs">Home / {page_label}</div>
            </div>
          </div>
          <div class="right">
            {status_chip}
            {db_chip}
            <span class="cs-chip user">{name}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not ready:
        alert(message, "warn")


def sidebar_brand() -> None:
    st.sidebar.markdown(
        '<div class="cs-sidebar-brand"><div class="mark">🌿</div>'
        '<div class="name">CropSense <span>AI</span></div></div>',
        unsafe_allow_html=True,
    )


def sidebar_user_card(user: dict) -> None:
    st.sidebar.markdown(
        f"""<div class="cs-user-card">
              <div class="who">{user.get('full_name') or user.get('username')}</div>
              <div class="sub">{user.get('email')} · {user.get('state') or 'Location not set'}</div>
            </div>""",
        unsafe_allow_html=True,
    )


def sidebar_label(text: str) -> None:
    st.sidebar.markdown(f'<div class="cs-sidebar-label">{text}</div>', unsafe_allow_html=True)


def section_title(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="cs-section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="cs-section-sub">{subtitle}</div>', unsafe_allow_html=True)


def stat_card(label: str, value: str, foot: str = "", icon: str = "📊") -> str:
    return f"""
    <div class="cs-card"><div class="cs-stat">
      <div class="icon">{icon}</div>
      <div class="label">{label}</div>
      <div class="value">{value}</div>
      <div class="foot">{foot}</div>
    </div></div>
    """


def alert(message: str, kind: str = "info") -> None:
    glyph = {"warn": "⚠", "ok": "✓", "info": "ℹ"}.get(kind, "ℹ")
    st.markdown(f'<div class="cs-alert {kind}">{glyph} {message}</div>', unsafe_allow_html=True)


def empty_state(title: str, text: str, glyph: str = "🌾") -> None:
    st.markdown(
        f'<div class="cs-empty"><span class="glyph">{glyph}</span><b>{title}</b><br>{text}</div>',
        unsafe_allow_html=True,
    )


def result_hero(crop: str, confidence, description: str) -> None:
    guide = crop_guide_entry(crop)
    conf = f"{confidence:.1%} model confidence" if isinstance(confidence, (int, float)) else "Confidence not available"
    st.markdown(
        f"""
        <div class="cs-result-hero">
          <div class="eyebrow">Recommended crop · {conf}</div>
          <h2><span class="glyph">{guide.get('emoji', '🌱')}</span> {str(crop).capitalize()}</h2>
          <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def confidence_disclaimer(is_calibrated: bool = False) -> None:
    metadata = load_metadata()
    note = metadata.get("note", "")
    if not is_calibrated:
        alert(
            "Model confidence reflects the agreement of the trained classifier and is not "
            "calibrated. It does not guarantee crop yield or farming success." + (f" {note}" if note else ""),
            "info",
        )


def format_datetime(value) -> str:
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y, %H:%M")
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).strftime("%d %b %Y, %H:%M")
        except ValueError:
            return value
    return "-"


def footer() -> None:
    st.markdown(
        '<div class="cs-footer">CropSense AI · AI-powered crop recommendations · '
        'Guidance is educational and does not replace local soil testing or extension advice.</div>',
        unsafe_allow_html=True,
    )
