"""
pan_card.py
-----------
OCR extraction tool for Indian PAN Cards.
Extracts: name, father's name, DOB, PAN number.
"""

import re
import pytesseract
from typing import Optional

from utils.image_preprocess import preprocess_to_pil
from utils.privacy import apply_privacy


# ── Regex patterns ──────────────────────────────────────────────────────────

# PAN format: 5 letters + 4 digits + 1 letter (e.g., ABCDE1234F)
PAN_RE = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")
DOB_RE = re.compile(r"\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b")


def _extract_pan_number(text: str) -> Optional[str]:
    """Extract 10-character PAN number."""
    match = PAN_RE.search(text.upper())
    return match.group(1) if match else None


def _extract_dob(text: str) -> Optional[str]:
    dob_label = re.search(
        r"(?:date of birth|dob|जन्म तिथि)[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})",
        text, re.IGNORECASE
    )
    if dob_label:
        return dob_label.group(1)
    match = DOB_RE.search(text)
    return match.group(1) if match else None


def _extract_name_and_fathers_name(text: str) -> tuple[Optional[str], Optional[str]]:
    """
    On a PAN card, layout is typically:
      Line 1: Income Tax Department header
      Line 2: INCOME TAX DEPARTMENT (GOVT. OF INDIA)
      Line 3: <blank>
      Line 4: Permanent Account Number Card
      Line 5: <Name>
      Line 6: <Father's Name>
      Line 7: Date of Birth  DD/MM/YYYY

    We detect names as ALL-CAPS or Title Case lines of 3+ chars that appear
    before the DOB line.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    skip_keywords = {
        "income tax", "permanent account", "govt", "government",
        "department", "india", "pan", "signature", "date of birth", "dob"
    }

    candidate_names = []
    for line in lines:
        if any(kw in line.lower() for kw in skip_keywords):
            continue
        # Lines likely to be names: 2-4 words, alphabetic
        if re.match(r"^[A-Za-z\s\.]+$", line) and 2 <= len(line.split()) <= 5:
            candidate_names.append(line.strip())

    name = candidate_names[0] if len(candidate_names) > 0 else None
    fathers_name = candidate_names[1] if len(candidate_names) > 1 else None
    return name, fathers_name


def extract_pan_fields(image_path: str, **_) -> dict:
    """
    Core extraction logic for PAN Card.

    Args:
        image_path: Absolute path to the PAN card image.

    Returns:
        Dictionary with all extracted fields in full (no masking).
    """
    pil_img = preprocess_to_pil(image_path, aggressive=False)
    text = pytesseract.image_to_string(pil_img, lang="eng", config="--psm 6")

    if len(text.strip()) < 20:
        pil_img = preprocess_to_pil(image_path, aggressive=True)
        text = pytesseract.image_to_string(pil_img, lang="eng", config="--psm 6")

    name, fathers_name = _extract_name_and_fathers_name(text)

    raw_data = {
        "name": name,
        "fathers_name": fathers_name,
        "dob": _extract_dob(text),
        "pan_number": _extract_pan_number(text),
    }

    warnings = []
    if not raw_data.get("pan_number"):
        warnings.append("PAN number pattern (XXXXX9999X) not detected")
    if not raw_data.get("name"):
        warnings.append("Could not detect name — check image quality")

    return {
        **raw_data,
        "document_type": "pan_card",
        "meta": {
            "engine": "pytesseract",
            "confidence": None,
            "warnings": warnings,
        }
    }
