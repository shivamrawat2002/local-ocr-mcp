"""
demo_pan_card.py
----------------
Demo: Extract fields from an Indian PAN Card image.

Usage:
    python demo/demo_pan_card.py --image <path_to_pan_card_image>
    python demo/demo_pan_card.py --image samples/pan.jpg

Output:
    Prints extracted fields: Name, Father's Name, DOB, PAN Number.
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

from tools.pan_card import extract_pan_fields


# ── Pretty print helper ────────────────────────────────────────────────────

def print_section(title: str):
    width = 55
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def print_field(label: str, value, mask: bool = False):
    if value is None:
        display = "⚠️  Not detected"
    elif mask and isinstance(value, str) and len(value) >= 4:
        display = value[:2] + "*" * (len(value) - 4) + value[-2:]
    else:
        display = str(value)
    print(f"  {label:<22} {display}")


# ── Main demo ──────────────────────────────────────────────────────────────

def run_demo(image_path: str, show_full: bool, raw: bool):
    path = Path(image_path)
    if not path.exists():
        print(f"❌  File not found: {image_path}")
        sys.exit(1)

    print_section("📄  PAN CARD — OCR Extraction Demo")
    print(f"  Image : {path.name}")
    print(f"  Path  : {path.resolve()}")

    print("\n  ⏳ Running OCR pipeline...")
    result = extract_pan_fields(image_path)

    if raw:
        print("\n  Raw JSON output:\n")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print_section("✅  Extracted Fields")
    print_field("Name",          result.get("name"))
    print_field("Father's Name", result.get("fathers_name"))
    print_field("Date of Birth", result.get("dob"))
    print_field("PAN Number",    result.get("pan_number"), mask=not show_full)

    # Warnings
    warnings = result.get("meta", {}).get("warnings", [])
    if warnings:
        print_section("⚠️   Warnings")
        for w in warnings:
            print(f"  • {w}")

    # Metadata
    meta = result.get("meta", {})
    print_section("ℹ️   Metadata")
    print_field("OCR Engine",    meta.get("engine", "pytesseract"))
    print_field("Document Type", result.get("document_type"))
    print_field("Privacy Mode",  "Full (show_full=True)" if show_full else "Masked (default)")
    print()


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Demo: Extract fields from a PAN Card image using OCR."
    )
    parser.add_argument(
        "--image", required=True,
        help="Absolute or relative path to the PAN card image (jpg/png/bmp)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Show the full PAN number without masking."
    )
    parser.add_argument(
        "--raw", action="store_true",
        help="Print raw JSON output instead of formatted display."
    )
    args = parser.parse_args()
    run_demo(args.image, show_full=args.show_full, raw=args.raw)
