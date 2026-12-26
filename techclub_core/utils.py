"""Shared utility helpers for TechClub core security and formatting."""
from django.conf import settings

_CSV_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def sanitize_csv_cell(value):
    """
    Neutralize CSV / Excel formula injection (DDE / spreadsheet execution).
    Any cell starting with =, +, -, @, tab, or CR is prefixed with a single quote.
    """
    if value is None:
        return ''
    text = str(value)
    if text and text[0] in _CSV_FORMULA_PREFIXES:
        return f"'{text}"
    return text


def sanitize_csv_row(row):
    """Sanitize every cell in an iterable CSV row."""
    return [sanitize_csv_cell(cell) for cell in row]


def get_site_url(request=None):
    """Return canonical site origin without trailing slash."""
    if request is not None:
        return request.build_absolute_uri('/').rstrip('/')
    return getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000').rstrip('/')
