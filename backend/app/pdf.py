"""WeasyPrint HTML -> PDF rendering for the complete report."""

from __future__ import annotations


def render_pdf(html_str: str) -> bytes:
    # Imported lazily so the rest of the service runs even if WeasyPrint's
    # system libraries are missing in a given environment.
    from weasyprint import HTML

    return HTML(string=html_str).write_pdf()
