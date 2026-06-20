"""
aadhaar.py
----------
OCR extraction tool for Aadhaar cards (front and back).
Extracts: name, DOB, gender, Aadhaar number, address, pincode.
"""

import re
import pytesseract
from pathlib import Path
from typing import Optional

from utils.image_preprocess import preprocess_to_pil
from utils.validators import AadhaarResult, ExtractionMeta
from utils.privacy import apply_privacy


# ── Regex patterns ──────────────────────────────────────────────────────────

AADHAAR_NUMBER_RE = re.compile(r"\b(\d{4}\s\d{4}\s\d{4}|\d{12})\b")
DOB_RE = re.compile(r"\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b")
GENDER_RE = re.compile(r"\b(male|female|पुरुष|महिला|ম\u09be\u09b2\u09c7|পুরুষ)\b", re.IGNORECASE)
PINCODE_RE = re.compile(r"\b(\d{6})\b")


def _extract_aadhaar_number(text: str) -> Optional[str]:
    match = AADHAAR_NUMBER_RE.search(text)
    if match:
        num = re.sub(r"\s+", " ", match.group(1))
        # normalize to spaced format
        digits = num.replace(" ", "")
        return f"{digits[:4]} {digits[4:8]} {digits[8:]}"
    return None


def _extract_dob(text: str) -> Optional[str]:
    # Look for "DOB:" or "Date of Birth" followed by date
    dob_label = re.search(r"(?:dob|date of birth|जन्म तिथि)[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})", text, re.IGNORECASE)
    if dob_label:
        return dob_label.group(1)
    match = DOB_RE.search(text)
    return match.group(1) if match else None


def _extract_gender(text: str) -> Optional[str]:
    match = GENDER_RE.search(text)
    if match:
        val = match.group(1).lower()
        if val in ("male", "पुरुष", "পুরুষ"):
            return "Male"
        if val in ("female", "महिला", "মালে"):
            return "Female"
        return match.group(1).title()
    return None


def _extract_name(text: str) -> Optional[str]:
    """
    Heuristic: On Aadhaar, name usually appears after 'Government of India'
    on the first or second line of content.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    skip_keywords = {
        "government of india", "भारत सरकार", "aadhaar", "आधार",
        "unique identification", "uidai", "vid", "enrollment"
    }
    for line in lines:
        if any(kw in line.lower() for kw in skip_keywords):
            continue
        if len(line) > 3 and re.match(r"^[A-Za-z\s\.]+$", line):
            return line.strip()
    return None


def _extract_address(text: str) -> Optional[str]:
    """Extract address block — usually after 'Address:' or 'S/O', 'D/O', 'W/O'."""
    addr_match = re.search(
        r"(?:address|पता)[:\s]+(.+?)(?:\n\n|\Z)",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if addr_match:
        addr = addr_match.group(1).replace("\n", ", ").strip()
        return re.sub(r",\s*,", ",", addr)

    # Fallback: look for S/O D/O W/O pattern
    rel_match = re.search(
        r"(?:[SDW]/O|C/O)[:\s]*(.+?)(?:\d{6}|\Z)",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if rel_match:
        return rel_match.group(1).replace("\n", ", ").strip()

    return None


def _extract_pincode(text: str) -> Optional[str]:
    matches = PINCODE_RE.findall(text)
    # Filter out likely Aadhaar digit groups (already extracted separately)
    for pin in matches:
        if not AADHAAR_NUMBER_RE.search(pin):
            return pin
    return None


def extract_aadhaar_fields(image_path: str, **_) -> dict:
    """
    Core extraction logic for Aadhaar card.

    Args:
        image_path: Absolute path to the Aadhaar card image.

    Returns:
        Dictionary with all extracted fields in full (no masking).
    """
    # Try standard preprocessing first
    pil_img = preprocess_to_pil(image_path, aggressive=False)
    text = pytesseract.image_to_string(pil_img, lang="eng+hin", config="--psm 6")

    # If very little text extracted, try aggressive mode
    if len(text.strip()) < 50:
        pil_img = preprocess_to_pil(image_path, aggressive=True)
        text = pytesseract.image_to_string(pil_img, lang="eng+hin", config="--psm 6")

    raw_data = {
        "name": _extract_name(text),
        "dob": _extract_dob(text),
        "gender": _extract_gender(text),
        "aadhaar_number": _extract_aadhaar_number(text),
        "address": _extract_address(text),
        "pincode": _extract_pincode(text),
    }

    masked_data = apply_privacy(raw_data, "aadhaar")

    warnings = []
    if not raw_data.get("name"):
        warnings.append("Could not extract name — image quality may be too low")
    if not raw_data.get("aadhaar_number"):
        warnings.append("Could not detect Aadhaar number pattern")

    return {
        **raw_data,
        "document_type": "aadhaar",
        "meta": {
            "engine": "pytesseract",
            "confidence": None,
            "warnings": warnings,
        }
    }
