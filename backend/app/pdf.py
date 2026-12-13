"""WeasyPrint HTML -> PDF rendering for the complete report."""

from __future__ import annotations


def safe_fetcher():
    """A URL fetcher limited to inline ``data:`` URLs.

    Report HTML carries client-supplied values, so the renderer must never reach
    the network or the local filesystem.
    """
    from weasyprint.urls import URLFetcher

    return URLFetcher(allowed_protocols={"data"}, allow_redirects=False)


def render_pdf(html_str: str) -> bytes:
    # Imported lazily so the rest of the service runs even if WeasyPrint's
    # system libraries are missing in a given environment.
    from weasyprint import HTML

    return HTML(string=html_str, url_fetcher=safe_fetcher()).write_pdf()
