"""
demo_auto_detect.py
-------------------
Demo: Auto-detect document type and extract fields from any identity document.

Supports: Aadhaar, Passport, PAN Card, Driving License, and unknown documents.
The system first runs generic OCR to identify the document, then routes to the
appropriate extractor automatically.

Usage:
    python demo/demo_auto_detect.py --image <path_to_any_document_image>
    python demo/demo_auto_detect.py --image samples/unknown_doc.jpg
    python demo/demo_auto_detect.py --image samples/aadhaar.jpg --show-full
"""

import sys
import json
import argparse
from pathlib import Path

# ── Make sure project root is on sys.path ─────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytesseract
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESSERACT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

from tools.generic_ocr import extract_generic_ocr, detect_document_type
from tools.aadhaar import extract_aadhaar_fields
from tools.passport import extract_passport_fields
from tools.pan_card import extract_pan_fields
from tools.driving_license import extract_driving_license_fields
from utils.privacy import apply_privacy


# ── Document type display map ──────────────────────────────────────────────

DOC_DISPLAY = {
    "aadhaar":          "🪪  Aadhaar Card",
    "passport":         "🛂  Passport",
    "pan_card":         "📄  PAN Card",
    "driving_license":  "🚗  Driving License",
    "voter_id":         "🗳️   Voter ID",
    "bank_statement":   "🏦  Bank Statement",
    "invoice":          "🧾  Invoice",
    None:               "❓  Unknown Document",
}

EXTRACTORS = {
    "aadhaar":         extract_aadhaar_fields,
    "passport":        extract_passport_fields,
    "pan_card":        extract_pan_fields,
    "driving_license": extract_driving_license_fields,
}


# ── Pretty print helpers ───────────────────────────────────────────────────

def print_section(title: str):
    width = 62
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def print_field(label: str, value):
    if value is None:
        display = "⚠️  Not detected"
    elif isinstance(value, list):
        display = ", ".join(str(v) for v in value) if value else "—"
    elif isinstance(value, dict):
        display = json.dumps(value, ensure_ascii=False)
    else:
        display = str(value)
    print(f"  {label:<26} {display}")


# ── Main demo ──────────────────────────────────────────────────────────────

def run_demo(image_path: str, show_full: bool, raw: bool):
    path = Path(image_path)
    if not path.exists():
        print(f"❌  File not found: {image_path}")
        sys.exit(1)

    print_section("🔍  AUTO-DETECT — OCR Extraction Demo")
    print(f"  Image : {path.name}")
    print(f"  Path  : {path.resolve()}")

    # Step 1: Detect document type
    print("\n  ⏳ Step 1/2 — Running generic OCR to detect document type...")
    generic = extract_generic_ocr(image_path, lang="eng+hin")
    detected = generic.get("detected_document_type")
    display_name = DOC_DISPLAY.get(detected, f"❓  {detected}")

    print(f"  ✅ Detected:  {display_name}")

    # Step 2: Route to the correct extractor
    if detected in EXTRACTORS:
        print(f"\n  ⏳ Step 2/2 — Running {display_name} extractor...")
        result = EXTRACTORS[detected](image_path)
        if not show_full:
            result = apply_privacy(result, detected)
    else:
        print(f"\n  ℹ️  No specific extractor for this document type.")
        print(     "     Returning generic OCR result instead.")
        result = generic

    if raw:
        print("\n  Raw JSON output:\n")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    # Display extracted fields
    doc_type = result.get("document_type", detected)

    print_section(f"✅  Extracted Fields — {display_name}")

    if doc_type == "aadhaar":
        print_field("Name",           result.get("name"))
        print_field("Date of Birth",  result.get("dob"))
        print_field("Gender",         result.get("gender"))
        print_field("Aadhaar Number", result.get("aadhaar_number"))
        print_field("Address",        result.get("address"))
        print_field("Pincode",        result.get("pincode"))

    elif doc_type == "passport":
        print_field("Surname",         result.get("surname"))
        print_field("Given Names",     result.get("given_names"))
        print_field("Passport Number", result.get("passport_number"))
        print_field("Nationality",     result.get("nationality"))
        print_field("Date of Birth",   result.get("dob"))
        print_field("Sex",             result.get("sex"))
        print_field("Expiry Date",     result.get("expiry_date"))

    elif doc_type == "pan_card":
        print_field("Name",          result.get("name"))
        print_field("Father's Name", result.get("fathers_name"))
        print_field("Date of Birth", result.get("dob"))
        print_field("PAN Number",    result.get("pan_number"))

    elif doc_type == "driving_license":
        print_field("Name",            result.get("name"))
        print_field("Date of Birth",   result.get("dob"))
        print_field("DL Number",       result.get("dl_number"))
        print_field("Valid To",        result.get("valid_to"))
        print_field("Vehicle Classes", result.get("vehicle_classes"))
        print_field("State",           result.get("state"))

    else:
        # Generic result
        raw_text = result.get("raw_text", "")
        kv = result.get("key_values", {})
        print(f"\n  Raw Text (first 500 chars):\n")
        print("  " + raw_text[:500].replace("\n", "\n  "))
        if kv:
            print_section("🔑  Key–Value Pairs Detected")
            for k, v in list(kv.items())[:15]:
                print_field(k, v)

    warnings = result.get("meta", {}).get("warnings", [])
    if warnings:
        print_section("⚠️   Warnings")
        for w in warnings:
            print(f"  • {w}")

    meta = result.get("meta", {})
    print_section("ℹ️   Metadata")
    print_field("OCR Engine",    meta.get("engine", "pytesseract"))
    print_field("Document Type", doc_type)
    print_field("Privacy Mode",  "Full (show_full=True)" if show_full else "Masked (default)")
    print()


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Demo: Auto-detect and extract any Indian identity document using OCR."
    )
    parser.add_argument(
        "--image", required=True,
        help="Absolute or relative path to any document image (jpg/png/bmp)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Show all fields unmasked (no privacy filtering)."
    )
    parser.add_argument(
        "--raw", action="store_true",
        help="Print raw JSON output instead of formatted display."
    )
    args = parser.parse_args()
    run_demo(args.image, show_full=args.show_full, raw=args.raw)
