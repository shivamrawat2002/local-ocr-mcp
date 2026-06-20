"""
generic_ocr.py
--------------
Generic OCR tool for any image.
Returns raw text, attempts auto-detection of document type,
and extracts key-value pairs from structured layouts.
"""

import re
import pytesseract
from typing import Optional

from utils.image_preprocess import preprocess_to_pil


# ── Document type detection keywords ────────────────────────────────────────

DOC_TYPE_KEYWORDS = {
    "aadhaar": ["aadhaar", "आधार", "uidai", "unique identification"],
    "passport": ["passport", "republic of india", "machine readable", "mrz", "surname", "given names"],
    "pan_card": ["permanent account number", "income tax department", "pan"],
    "driving_license": ["driving licence", "driving license", "motor vehicles", "transport authority", "dl no"],
    "voter_id": ["election commission", "voter", "epic", "electoral"],
    "bank_statement": ["account number", "statement of account", "ifsc", "balance"],
    "invoice": ["invoice", "bill", "gst", "gstin", "total amount"],
}


def detect_document_type(text: str) -> Optional[str]:
    """
    Attempt to detect document type from raw OCR text.
    Returns document type string or None if unknown.
    """
    text_lower = text.lower()
    scores = {}

    for doc_type, keywords in DOC_TYPE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text_lower)
        if score > 0:
            scores[doc_type] = score

    if not scores:
        return None

    return max(scores, key=scores.get)


def extract_key_values(text: str) -> dict[str, str]:
    """
    Extract key-value pairs from text using common patterns.
    Handles formats like:
        - "Name: John Doe"
        - "DOB : 01/01/1990"
        - "IFSC Code  HDFC0001234"
    """
    kv_pattern = re.compile(
        r"^([A-Za-z0-9\s/\.]{2,30}?)\s*[:–\-]\s*(.+)$",
        re.MULTILINE
    )

    result = {}
    for match in kv_pattern.finditer(text):
        key = match.group(1).strip().lower()
        value = match.group(2).strip()

        # Filter out noise
        if len(key) < 2 or len(value) < 1:
            continue
        if re.match(r"^\d+$", key):  # skip pure numeric keys
            continue

        result[key] = value

    return result


def extract_generic_ocr(image_path: str, lang: str = "eng") -> dict:
    """
    Generic OCR extraction for any image.

    Args:
        image_path: Absolute path to the image file.
        lang: Tesseract language code(s), e.g. 'eng', 'eng+hin'.

    Returns:
        Dictionary with raw_text, detected_document_type, and key_values.
    """
    # Try standard preprocessing
    pil_img = preprocess_to_pil(image_path, aggressive=False)
    text = pytesseract.image_to_string(pil_img, lang=lang, config="--psm 6")

    if len(text.strip()) < 20:
        pil_img = preprocess_to_pil(image_path, aggressive=True)
        text = pytesseract.image_to_string(pil_img, lang=lang, config="--psm 3")

    detected_type = detect_document_type(text)
    key_values = extract_key_values(text)

    warnings = []
    if len(text.strip()) < 20:
        warnings.append("Very little text detected — image quality may be too low or document unsupported")

    return {
        "raw_text": text,
        "detected_document_type": detected_type,
        "key_values": key_values,
        "document_type": detected_type or "unknown",
        "meta": {
            "engine": "pytesseract",
            "confidence": None,
            "warnings": warnings,
        }
    }
