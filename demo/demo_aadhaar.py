"""
demo_aadhaar.py
---------------
Demo: Extract fields from an Indian Aadhaar Card image.

Usage:
    python demo/demo_aadhaar.py --image <path_to_aadhaar_image>
    python demo/demo_aadhaar.py --image samples/aadhaar_front.jpg
    python demo/demo_aadhaar.py --image samples/aadhaar_front.jpg --show-full

Output:
    Prints extracted fields: Name, DOB, Gender, Aadhaar Number, Address, Pincode.
    Aadhaar number is masked by default (XXXX XXXX 1234).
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

from tools.aadhaar import extract_aadhaar_fields
from utils.privacy import apply_privacy


# ── Pretty print helpers ───────────────────────────────────────────────────

def print_section(title: str):
    width = 60
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def print_field(label: str, value):
    if value is None:
        display = "⚠️  Not detected"
    elif isinstance(value, list):
        display = ", ".join(value) if value else "—"
    else:
        display = str(value)
    print(f"  {label:<26} {display}")


# ── Main demo ──────────────────────────────────────────────────────────────

def run_demo(image_path: str, show_full: bool, raw: bool):
    path = Path(image_path)
    if not path.exists():
        print(f"❌  File not found: {image_path}")
        sys.exit(1)

    print_section("🪪  AADHAAR CARD — OCR Extraction Demo")
    print(f"  Image : {path.name}")
    print(f"  Path  : {path.resolve()}")

    print("\n  ⏳ Running OCR pipeline (Tesseract + OpenCV preprocessing)...")
    result = extract_aadhaar_fields(image_path)

    # Apply privacy masking unless show_full
    if not show_full:
        result = apply_privacy(result, "aadhaar")

    if raw:
        print("\n  Raw JSON output:\n")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print_section("✅  Extracted Fields")
    print_field("Name",           result.get("name"))
    print_field("Date of Birth",  result.get("dob"))
    print_field("Gender",         result.get("gender"))
    print_field("Aadhaar Number", result.get("aadhaar_number"))
    print_field("Address",        result.get("address"))
    print_field("Pincode",        result.get("pincode"))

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
        description="Demo: Extract fields from an Aadhaar Card image using OCR."
    )
    parser.add_argument(
        "--image", required=True,
        help="Absolute or relative path to the Aadhaar card image (jpg/png/bmp)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Show the full Aadhaar number without masking."
    )
    parser.add_argument(
        "--raw", action="store_true",
        help="Print raw JSON output instead of formatted display."
    )
    args = parser.parse_args()
    run_demo(args.image, show_full=args.show_full, raw=args.raw)
