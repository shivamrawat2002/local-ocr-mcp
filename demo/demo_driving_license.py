"""
demo_driving_license.py
-----------------------
Demo: Extract fields from an Indian Driving License image.

Usage:
    python demo/demo_driving_license.py --image <path_to_dl_image>
    python demo/demo_driving_license.py --image samples/dl_front.jpg
    python demo/demo_driving_license.py --image samples/dl_front.jpg --show-full

Output:
    Prints: Name, DOB, DL Number, Issue Date, Valid To,
            Address, Vehicle Classes, State.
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

from tools.driving_license import extract_driving_license_fields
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

    print_section("🚗  DRIVING LICENSE — OCR Extraction Demo")
    print(f"  Image : {path.name}")
    print(f"  Path  : {path.resolve()}")

    print("\n  ⏳ Running OCR pipeline...")
    result = extract_driving_license_fields(image_path)

    if not show_full:
        result = apply_privacy(result, "driving_license")

    if raw:
        print("\n  Raw JSON output:\n")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print_section("✅  Extracted Fields")
    print_field("Name",            result.get("name"))
    print_field("Date of Birth",   result.get("dob"))
    print_field("DL Number",       result.get("dl_number"))
    print_field("Issue Date",      result.get("issue_date"))
    print_field("Valid To",        result.get("valid_to"))
    print_field("Address",         result.get("address"))
    print_field("Vehicle Classes", result.get("vehicle_classes"))
    print_field("State",           result.get("state"))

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
        description="Demo: Extract fields from a Driving License image using OCR."
    )
    parser.add_argument(
        "--image", required=True,
        help="Absolute or relative path to the driving license image (jpg/png/bmp)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Show full DL number without masking."
    )
    parser.add_argument(
        "--raw", action="store_true",
        help="Print raw JSON output instead of formatted display."
    )
    args = parser.parse_args()
    run_demo(args.image, show_full=args.show_full, raw=args.raw)
