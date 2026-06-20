"""
driving_license.py
------------------
OCR extraction tool for Indian Driving Licenses.
Extracts: name, DOB, DL number, validity, address, vehicle classes.
"""

import re
import pytesseract
from typing import Optional

from utils.image_preprocess import preprocess_to_pil
from utils.privacy import apply_privacy


# ── Regex patterns ──────────────────────────────────────────────────────────

# DL number format: STATE-YEAR-NUMBER (e.g., MH01 20110012345)
DL_NUMBER_RE = re.compile(
    r"\b([A-Z]{2}[-\s]?\d{2}[-\s]?\d{4}[-\s]?\d{7}|[A-Z]{2}\d{13})\b",
    re.IGNORECASE
)
DATE_RE = re.compile(r"\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b")
PINCODE_RE = re.compile(r"\b(\d{6})\b")

# Common vehicle class codes in India
VEHICLE_CLASS_RE = re.compile(
    r"\b(LMV|MCWG|MCWOG|HMV|HTV|MGV|LTV|Trans|HGMV|HPMV|3W|3WT|FVG)\b",
    re.IGNORECASE
)

# Indian state codes for DL
INDIAN_STATES = {
    "MH": "Maharashtra", "DL": "Delhi", "KA": "Karnataka",
    "TN": "Tamil Nadu", "UP": "Uttar Pradesh", "GJ": "Gujarat",
    "RJ": "Rajasthan", "WB": "West Bengal", "AP": "Andhra Pradesh",
    "MP": "Madhya Pradesh", "TS": "Telangana", "KL": "Kerala",
    "HR": "Haryana", "PB": "Punjab", "BR": "Bihar",
    "OR": "Odisha", "JH": "Jharkhand", "AS": "Assam",
}


def _extract_dl_number(text: str) -> Optional[str]:
    match = DL_NUMBER_RE.search(text.upper())
    return match.group(1) if match else None


def _extract_dates(text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Extract DOB, issue date, and valid-to date.
    Returns (dob, issue_date, valid_to)
    """
    dob = None
    issue_date = None
    valid_to = None

    dob_match = re.search(
        r"(?:dob|date of birth|जन्म)[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})",
        text, re.IGNORECASE
    )
    if dob_match:
        dob = dob_match.group(1)

    issue_match = re.search(
        r"(?:issue date|date of issue|issued on)[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})",
        text, re.IGNORECASE
    )
    if issue_match:
        issue_date = issue_match.group(1)

    valid_match = re.search(
        r"(?:valid till|valid to|validity|valid upto|expiry)[:\s]+(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})",
        text, re.IGNORECASE
    )
    if valid_match:
        valid_to = valid_match.group(1)

    # Fallback: collect all dates and assign positionally
    if not any([dob, issue_date, valid_to]):
        all_dates = DATE_RE.findall(text)
        if len(all_dates) >= 1:
            dob = all_dates[0]
        if len(all_dates) >= 2:
            issue_date = all_dates[1]
        if len(all_dates) >= 3:
            valid_to = all_dates[2]

    return dob, issue_date, valid_to


def _extract_vehicle_classes(text: str) -> list[str]:
    """Extract all vehicle class codes mentioned on the DL."""
    matches = VEHICLE_CLASS_RE.findall(text)
    return list(set(m.upper() for m in matches))


def _extract_state(dl_number: str) -> Optional[str]:
    """Infer state from DL number prefix."""
    if dl_number and len(dl_number) >= 2:
        code = dl_number[:2].upper()
        return INDIAN_STATES.get(code)
    return None


def _extract_name(text: str) -> Optional[str]:
    """Extract holder's name from DL."""
    name_match = re.search(
        r"(?:name|नाम)[:\s]+([A-Za-z\s\.]+)",
        text, re.IGNORECASE
    )
    if name_match:
        return name_match.group(1).strip()

    # Layout fallback: DL holder name is usually on line 2-3
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    skip_kw = {"driving", "license", "licence", "transport", "motor", "authority", "government", "india"}
    for line in lines:
        if any(kw in line.lower() for kw in skip_kw):
            continue
        if re.match(r"^[A-Za-z\s\.]{5,40}$", line):
            return line
    return None


def _extract_address(text: str) -> Optional[str]:
    addr_match = re.search(
        r"(?:address|पता)[:\s]+(.+?)(?:\n\n|\Z|\d{6})",
        text, re.IGNORECASE | re.DOTALL
    )
    if addr_match:
        return addr_match.group(1).replace("\n", ", ").strip()
    return None


def extract_driving_license_fields(image_path: str, **_) -> dict:
    """
    Core extraction logic for Driving License.

    Args:
        image_path: Absolute path to the DL image.

    Returns:
        Dictionary with all extracted fields in full (no masking).
    """
    pil_img = preprocess_to_pil(image_path, aggressive=False)
    text = pytesseract.image_to_string(pil_img, lang="eng+hin", config="--psm 6")

    if len(text.strip()) < 30:
        pil_img = preprocess_to_pil(image_path, aggressive=True)
        text = pytesseract.image_to_string(pil_img, lang="eng", config="--psm 6")

    dl_number = _extract_dl_number(text)
    dob, issue_date, valid_to = _extract_dates(text)

    raw_data = {
        "name": _extract_name(text),
        "dob": dob,
        "dl_number": dl_number,
        "issue_date": issue_date,
        "valid_to": valid_to,
        "address": _extract_address(text),
        "vehicle_classes": _extract_vehicle_classes(text),
        "state": _extract_state(dl_number) if dl_number else None,
    }

    warnings = []
    if not raw_data.get("dl_number"):
        warnings.append("Could not detect DL number — format may differ by state")
    if not raw_data.get("name"):
        warnings.append("Could not extract name")

    return {
        **raw_data,
        "document_type": "driving_license",
        "meta": {
            "engine": "pytesseract",
            "confidence": None,
            "warnings": warnings,
        }
    }
