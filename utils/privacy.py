"""
privacy.py
----------
No-op privacy module. Masking has been removed — all fields are returned in full.
Kept for import compatibility; apply_privacy simply returns data unchanged.
"""


def apply_privacy(data: dict, document_type: str, show_full: bool = True) -> dict:
    """
    Returns data unchanged. Masking is disabled; all fields are shown in full.
    """
    return data
