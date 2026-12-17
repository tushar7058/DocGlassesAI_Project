"""Formatted PDF consultation report generator using PyMuPDF."""

from __future__ import annotations

import textwrap

import pymupdf

from app.schemas.encounter import EncounterResponse
from app.schemas.evidence import EvidenceResponse
from app.schemas.note import NoteResponse


class ReportService:
    """Renders structured consultation summary PDFs for synthetic encounters."""

    def generate_pdf(
        self,
        encounter: EncounterResponse,
        note: NoteResponse,
        evidence_items: list[EvidenceResponse] | None = None,
    ) -> bytes:
        """Generate a multi-section A4 PDF report and return its bytes."""
        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        y = 50.0
        left = 48.0
        max_y = 785.0

        def write_lines(
            lines: list[str],
            *,
            fontsize: float = 10.5,
            line_height: float = 14.5,
            color: tuple[float, float, float] = (0.12, 0.14, 0.18),
        ) -> None:
            nonlocal page, y
            for line in lines:
                if y > max_y:
                    page = doc.new_page(width=595, height=842)
                    y = 50.0
                page.insert_text(
                    (left, y),
                    line,
                    fontsize=fontsize,
                    color=color,
                )
                y += line_height

        def write_heading(title: str) -> None:
            nonlocal y
            y += 6.0
            write_lines(
                [title],
                fontsize=12.0,
                line_height=17.0,
                color=(0.06, 0.25, 0.48),
            )

        def write_wrapped(text: str, prefix: str = "") -> None:
            wrapped = textwrap.wrap(text, width=82) or [""]
            if prefix:
                wrapped[0] = f"{prefix}{wrapped[0]}"
            write_lines(wrapped)

        # Header
        write_lines(
            ["DocLens AI — Clinical Consultation Summary Report"],
            fontsize=15.0,
            line_height=21.0,
            color=(0.05, 0.18, 0.36),
        )
        write_lines(
            ["SYNTHETIC DEMO ONLY — NOT FOR MEDICAL DIAGNOSIS OR TREATMENT"],
            fontsize=9.0,
            line_height=14.0,
            color=(0.65, 0.15, 0.15),
        )
        y += 4.0

        # Encounter & Doctor Metadata
        doctor_label = (
            f"{encounter.doctor_name} ({encounter.doctor_email})"
            if encounter.doctor_email
            else "Demo Clinician (Unauthenticated)"
        )
        write_lines(
            [
                f"Patient ID (Synthetic): {encounter.patient_id}",
                f"Encounter ID: {encounter.encounter_id}",
                f"Clinician: {doctor_label}",
                f"Started: {encounter.created_at.isoformat()}",
                f"Completed: {encounter.ended_at.isoformat() if encounter.ended_at else 'In progress'}",
                f"Note Status: {note.status} (Provider: {note.provider})",
            ],
            fontsize=10.0,
            line_height=14.0,
        )

        sections = note.sections
        write_heading("Chief Complaint")
        write_wrapped(sections.chief_complaint or "Not documented")

        write_heading("History of Present Illness")
        write_wrapped(sections.history_of_present_illness or "Not documented")

        write_heading("Reported Symptoms")
        if sections.reported_symptoms:
            for item in sections.reported_symptoms:
                write_wrapped(item, prefix="- ")
        else:
            write_wrapped("None recorded")

        write_heading("Visual Observations")
        if sections.visual_observations:
            for item in sections.visual_observations:
                write_wrapped(item, prefix="- ")
        else:
            write_wrapped("None recorded")

        write_heading("Document / Lab Findings")
        if sections.document_findings:
            for item in sections.document_findings:
                write_wrapped(item, prefix="- ")
        else:
            write_wrapped("None recorded")

        write_heading("Assessment Summary")
        write_wrapped(sections.assessment or "Pending clinician review")

        write_heading("Plan & Follow-Up")
        write_wrapped(sections.plan or "Pending clinician review")

        if sections.missing_information:
            write_heading("Missing Information")
            for item in sections.missing_information:
                write_wrapped(item, prefix="- ")

        if evidence_items:
            write_heading("Evidence References")
            for ev in evidence_items:
                write_wrapped(
                    f"[{ev.source_type.value}] {ev.provider} ({ev.evidence_id}) @ {ev.captured_at.isoformat()}",
                    prefix="- ",
                )

        y += 8.0
        write_lines(
            [f"Disclaimer: {note.disclaimer}"],
            fontsize=9.0,
            line_height=13.0,
            color=(0.35, 0.38, 0.42),
        )

        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes
