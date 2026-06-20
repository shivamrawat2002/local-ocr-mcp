"""
passport.py
-----------
OCR extraction tool for Indian Passports.
Extracts: name, DOB, passport number, nationality, expiry, sex, MRZ lines.
Uses MRZ (Machine Readable Zone) parsing for high-accuracy extraction.
"""

import re
import pytesseract
from typing import Optional

from utils.image_preprocess import preprocess_to_pil
from utils.privacy import apply_privacy


# ── MRZ patterns (ICAO 9303 standard) ──────────────────────────────────────

# Passport MRZ: 2 lines of 44 chars each
MRZ_LINE_RE = re.compile(r"[A-Z0-9<]{44}")

PASSPORT_NO_RE = re.compile(r"\b([A-Z]\d{7})\b")
DOB_RE = re.compile(r"\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b")
EXPIRY_RE = re.compile(r"(?:expiry|valid until|date of expiry|validity)[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})", re.IGNORECASE)
NATIONALITY_RE = re.compile(r"(?:nationality|राष्ट्रीयता)[:\s]+([A-Za-z\s]+)", re.IGNORECASE)
SEX_RE = re.compile(r"(?:sex|gender)[:\s]*(M|F|Male|Female)", re.IGNORECASE)


def _parse_mrz(mrz1: str, mrz2: str) -> dict:
    """
    Parse ICAO 9303 standard MRZ for Type P (passport).
    Line 1: P<{country}{surname}<<{given_names}
    Line 2: {passport_no}{check}{nationality}{dob}{check}{sex}{expiry}{check}...
    """
    result = {}
    try:
        # Line 1 parsing
        if len(mrz1) == 44:
            doc_type = mrz1[0]
            country = mrz1[2:5]
            name_field = mrz1[5:44]
            parts = name_field.split("<<", 1)
            surname = parts[0].replace("<", " ").strip() if parts else None
            given_names = parts[1].replace("<", " ").strip() if len(parts) > 1 else None
            result["surname"] = surname
            result["given_names"] = given_names

        # Line 2 parsing
        if len(mrz2) == 44:
            passport_no = mrz2[0:9].replace("<", "").strip()
            nationality = mrz2[10:13].replace("<", "").strip()
            dob_raw = mrz2[13:19]  # YYMMDD
            sex = mrz2[20]
            expiry_raw = mrz2[21:27]  # YYMMDD

            result["passport_number"] = passport_no
            result["nationality"] = nationality
            result["sex"] = "Male" if sex == "M" else ("Female" if sex == "F" else sex)

            # Convert YYMMDD → DD/MM/YYYY
            if dob_raw.isdigit():
                yy, mm, dd = dob_raw[:2], dob_raw[2:4], dob_raw[4:6]
                year = f"19{yy}" if int(yy) > 25 else f"20{yy}"
                result["dob"] = f"{dd}/{mm}/{year}"

            if expiry_raw.isdigit():
                yy, mm, dd = expiry_raw[:2], expiry_raw[2:4], expiry_raw[4:6]
                year = f"20{yy}"
                result["expiry_date"] = f"{dd}/{mm}/{year}"

    except Exception:
        pass  # partial MRZ — fall back to regex extraction

    return result


def _find_mrz_lines(text: str) -> tuple[Optional[str], Optional[str]]:
    """Detect MRZ lines in raw OCR text."""
    # Normalize OCR artifacts in MRZ region
    clean = text.upper().replace(" ", "").replace("\n", "\n")
    lines = [l.strip() for l in clean.splitlines() if len(l.strip()) >= 40]

    mrz_candidates = [l for l in lines if re.match(r"[A-Z0-9<]{40,}", l)]
    if len(mrz_candidates) >= 2:
        return mrz_candidates[-2], mrz_candidates[-1]
    if len(mrz_candidates) == 1:
        return mrz_candidates[0], None
    return None, None


def _extract_name_from_text(text: str) -> tuple[Optional[str], Optional[str]]:
    """Extract surname and given name from text block if MRZ fails."""
    surname_match = re.search(r"surname[:\s]+([A-Za-z\s]+)", text, re.IGNORECASE)
    given_match = re.search(r"given names?[:\s]+([A-Za-z\s]+)", text, re.IGNORECASE)
    surname = surname_match.group(1).strip() if surname_match else None
    given = given_match.group(1).strip() if given_match else None
    return surname, given


def extract_passport_fields(image_path: str, **_) -> dict:
    """
    Core extraction logic for Passport.

    Args:
        image_path: Absolute path to the passport image.

    Returns:
        Dictionary with all extracted fields in full (no masking).
    """
    pil_img = preprocess_to_pil(image_path, aggressive=False)
    # Use --psm 6 for uniform block, psm 4 for single column (passport layout)
    text = pytesseract.image_to_string(pil_img, lang="eng", config="--psm 6")

    if len(text.strip()) < 30:
        pil_img = preprocess_to_pil(image_path, aggressive=True)
        text = pytesseract.image_to_string(pil_img, lang="eng", config="--psm 4")

    mrz1, mrz2 = _find_mrz_lines(text)
    raw_data = {}

    # Primary: Parse from MRZ (most accurate)
    if mrz1 and mrz2:
        raw_data = _parse_mrz(mrz1, mrz2)
        raw_data["mrz_line1"] = mrz1
        raw_data["mrz_line2"] = mrz2

    # Supplement missing fields from text
    if not raw_data.get("passport_number"):
        m = PASSPORT_NO_RE.search(text)
        if m:
            raw_data["passport_number"] = m.group(1)

    if not raw_data.get("dob"):
        m = DOB_RE.search(text)
        if m:
            raw_data["dob"] = m.group(1)

    if not raw_data.get("expiry_date"):
        m = EXPIRY_RE.search(text)
        if m:
            raw_data["expiry_date"] = m.group(1)

    if not raw_data.get("nationality"):
        m = NATIONALITY_RE.search(text)
        if m:
            raw_data["nationality"] = m.group(1).strip()

    if not raw_data.get("sex"):
        m = SEX_RE.search(text)
        if m:
            raw_data["sex"] = m.group(1).title()

    if not raw_data.get("surname"):
        surname, given = _extract_name_from_text(text)
        raw_data["surname"] = surname
        raw_data["given_names"] = given

    # Extract place of issue / place of birth if visible
    place_birth = re.search(r"place of birth[:\s]+([A-Za-z\s,]+)", text, re.IGNORECASE)
    if place_birth:
        raw_data["place_of_birth"] = place_birth.group(1).strip()

    place_issue = re.search(r"place of issue[:\s]+([A-Za-z\s,]+)", text, re.IGNORECASE)
    if place_issue:
        raw_data["place_of_issue"] = place_issue.group(1).strip()

    issue_date = re.search(r"date of issue[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})", text, re.IGNORECASE)
    if issue_date:
        raw_data["issue_date"] = issue_date.group(1)

    warnings = []
    if not mrz1:
        warnings.append("MRZ not detected — accuracy may be lower without machine-readable zone")
    if not raw_data.get("passport_number"):
        warnings.append("Could not extract passport number")

    return {
        **raw_data,
        "document_type": "passport",
        "meta": {
            "engine": "pytesseract + MRZ parser",
            "confidence": None,
            "warnings": warnings,
        }
    }
