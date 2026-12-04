"""Reports view: list, download and delete generated PDF reports."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.database.repository import get_repository
from views import components as ui

MIME = "application/pdf"


def render(user: dict) -> None:
    ui.section_title("Reports", "Download the professional PDF reports generated from your predictions.")

    repository = get_repository()
    reports = repository.list_reports(user["id"])

    if not reports:
        ui.empty_state("No reports yet", "Open a prediction and click 'Download PDF report' to create one.", "📄")
        if st.button("Go to history"):
            st.session_state.page = "history"
            st.rerun()
        ui.footer()
        return

    st.caption(f"{len(reports)} report(s)")
    for report in reports:
        cols = st.columns([3, 2, 1.2, 1.2, 1.2])
        cols[0].markdown(f"**{str(report.get('crop', '')).capitalize()}**  \n{report.get('filename')}")
        cols[1].markdown(f"**Generated**  \n{ui.format_datetime(report.get('created_at'))}")
        cols[2].markdown(f"**Size**  \n{report.get('size_bytes', 0) / 1024:.1f} KB")
        path = Path(report.get("storage_path", ""))
        with cols[3]:
            if path.exists():
                st.download_button(
                    "Download",
                    data=path.read_bytes(),
                    file_name=report.get("filename", "report.pdf"),
                    mime=MIME,
                    key=f"rep_dl_{report.get('report_id')}",
                    use_container_width=True,
                )
            else:
                st.caption("File missing")
        with cols[4]:
            confirm_key = f"rep_del_{report.get('report_id')}"
            if st.session_state.get(confirm_key):
                if st.button("Confirm", key=f"rep_del_yes_{report.get('report_id')}", use_container_width=True):
                    repository.delete_report(report["report_id"], user["id"])
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
            else:
                if st.button("Delete", key=f"rep_del_btn_{report.get('report_id')}", use_container_width=True):
                    st.session_state[confirm_key] = True
                    st.rerun()

    ui.footer()
