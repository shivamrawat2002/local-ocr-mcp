"""
demo_passport.py
----------------
Demo: Extract fields from an Indian Passport image.

Leverages ICAO 9303 MRZ (Machine Readable Zone) parsing for high-accuracy
extraction in addition to standard OCR.

Usage:
    python demo/demo_passport.py --image <path_to_passport_image>
    python demo/demo_passport.py --image samples/passport.jpg
    python demo/demo_passport.py --image samples/passport.jpg --show-full

Output:
    Prints: Surname, Given Names, Passport Number, Nationality,
            DOB, Expiry Date, Sex, Place of Birth/Issue, MRZ lines.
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

from tools.passport import extract_passport_fields
from utils.privacy import apply_privacy


# ── Pretty print helpers ───────────────────────────────────────────────────

def print_section(title: str):
    width = 62
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def print_field(label: str, value):
    if value is None:
        display = "⚠️  Not detected"
    else:
        display = str(value)
    print(f"  {label:<26} {display}")


# ── Main demo ──────────────────────────────────────────────────────────────

def run_demo(image_path: str, show_full: bool, raw: bool):
    path = Path(image_path)
    if not path.exists():
        print(f"❌  File not found: {image_path}")
        sys.exit(1)

    print_section("🛂  PASSPORT — OCR Extraction Demo")
    print(f"  Image : {path.name}")
    print(f"  Path  : {path.resolve()}")

    print("\n  ⏳ Running OCR + MRZ parsing pipeline...")
    result = extract_passport_fields(image_path)

    if not show_full:
        result = apply_privacy(result, "passport")

    if raw:
        print("\n  Raw JSON output:\n")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print_section("✅  Extracted Fields")
    print_field("Surname",         result.get("surname"))
    print_field("Given Names",     result.get("given_names"))
    print_field("Passport Number", result.get("passport_number"))
    print_field("Nationality",     result.get("nationality"))
    print_field("Date of Birth",   result.get("dob"))
    print_field("Sex",             result.get("sex"))
    print_field("Place of Birth",  result.get("place_of_birth"))
    print_field("Issue Date",      result.get("issue_date"))
    print_field("Expiry Date",     result.get("expiry_date"))
    print_field("Place of Issue",  result.get("place_of_issue"))

    # MRZ (always show in redacted form unless show_full)
    mrz1 = result.get("mrz_line1")
    mrz2 = result.get("mrz_line2")
    print_section("🔠  Machine Readable Zone (MRZ)")
    if show_full:
        print_field("MRZ Line 1", mrz1)
        print_field("MRZ Line 2", mrz2)
    else:
        print(f"  MRZ lines hidden (use --show-full to reveal)")

    warnings = result.get("meta", {}).get("warnings", [])
    if warnings:
        print_section("⚠️   Warnings")
        for w in warnings:
            print(f"  • {w}")

    meta = result.get("meta", {})
    print_section("ℹ️   Metadata")
    print_field("OCR Engine",    meta.get("engine", "pytesseract"))
    print_field("Document Type", result.get("document_type"))
    print_field("Privacy Mode",  "Full (show_full=True)" if show_full else "Masked (default)")
    print()


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Demo: Extract fields from a Passport image using OCR + MRZ."
    )
    parser.add_argument(
        "--image", required=True,
        help="Absolute or relative path to the passport image (jpg/png/bmp)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Show full passport number and MRZ lines without masking."
    )
    parser.add_argument(
        "--raw", action="store_true",
        help="Print raw JSON output instead of formatted display."
    )
    args = parser.parse_args()
    run_demo(args.image, show_full=args.show_full, raw=args.raw)
