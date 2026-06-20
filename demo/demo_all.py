"""
demo_all.py
-----------
Master demo runner — runs ALL document extractors in sequence on a
set of sample images and prints a consolidated summary.

Useful for a quick end-to-end POC demonstration.

Usage:
    python demo/demo_all.py
    python demo/demo_all.py --samples-dir samples/
    python demo/demo_all.py --samples-dir samples/ --show-full

If no images are found in the samples directory, the script will
print instructions and exit gracefully.
"""

import sys
import json
import time
import argparse
from pathlib import Path

# ── Make sure project root is on sys.path ─────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytesseract
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESSERACT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

from tools.generic_ocr import extract_generic_ocr
from tools.aadhaar import extract_aadhaar_fields
from tools.passport import extract_passport_fields
from tools.pan_card import extract_pan_fields
from tools.driving_license import extract_driving_license_fields
from utils.privacy import apply_privacy

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}

EXTRACTORS = {
    "aadhaar":         extract_aadhaar_fields,
    "passport":        extract_passport_fields,
    "pan_card":        extract_pan_fields,
    "driving_license": extract_driving_license_fields,
}

DOC_EMOJI = {
    "aadhaar":         "🪪",
    "passport":        "🛂",
    "pan_card":        "📄",
    "driving_license": "🚗",
}


# ── Helpers ────────────────────────────────────────────────────────────────

def banner(text: str, char: str = "═", width: int = 65):
    print("\n" + char * width)
    print(f"  {text}")
    print(char * width)


def field(label: str, value, width: int = 26):
    if value is None:
        display = "⚠️  Not detected"
    elif isinstance(value, list):
        display = ", ".join(str(v) for v in value) if value else "—"
    else:
        display = str(value)
    print(f"  {label:<{width}} {display}")


def print_result(result: dict, doc_type: str):
    if doc_type == "aadhaar":
        field("Name",           result.get("name"))
        field("Date of Birth",  result.get("dob"))
        field("Gender",         result.get("gender"))
        field("Aadhaar Number", result.get("aadhaar_number"))
        field("Address",        result.get("address"))
        field("Pincode",        result.get("pincode"))

    elif doc_type == "passport":
        field("Surname",         result.get("surname"))
        field("Given Names",     result.get("given_names"))
        field("Passport Number", result.get("passport_number"))
        field("Nationality",     result.get("nationality"))
        field("Date of Birth",   result.get("dob"))
        field("Sex",             result.get("sex"))
        field("Expiry Date",     result.get("expiry_date"))

    elif doc_type == "pan_card":
        field("Name",          result.get("name"))
        field("Father's Name", result.get("fathers_name"))
        field("Date of Birth", result.get("dob"))
        field("PAN Number",    result.get("pan_number"))

    elif doc_type == "driving_license":
        field("Name",            result.get("name"))
        field("Date of Birth",   result.get("dob"))
        field("DL Number",       result.get("dl_number"))
        field("Valid To",        result.get("valid_to"))
        field("Vehicle Classes", result.get("vehicle_classes"))
        field("State",           result.get("state"))

    else:
        raw = result.get("raw_text", "")
        print(f"  Raw OCR text (first 300 chars):\n")
        print("  " + raw[:300].replace("\n", "\n  "))


# ── Main ───────────────────────────────────────────────────────────────────

def run_all(samples_dir: str, show_full: bool):
    samples_path = Path(samples_dir)

    banner("🤖  Document OCR MCP Server — Full POC Demo", "═", 65)
    print(f"  Samples directory : {samples_path.resolve()}")
    print(f"  Privacy masking   : {'OFF (show_full=True)' if show_full else 'ON  (default)'}")
    print(f"  Supported formats : {', '.join(SUPPORTED_EXTS)}")

    if not samples_path.is_dir():
        print(f"\n  ❌  Directory not found: {samples_dir}")
        print(     "  Please create a 'samples/' folder and add test images.")
        sys.exit(1)

    images = [p for p in sorted(samples_path.iterdir())
              if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS]

    if not images:
        print(f"\n  ⚠️   No supported images found in {samples_dir}.")
        print("  Add document images (jpg/png) to the samples/ folder.")
        print("\n  Example filenames:")
        print("    samples/aadhaar.jpg")
        print("    samples/passport.png")
        print("    samples/pan_card.jpg")
        print("    samples/driving_license.jpg")
        sys.exit(0)

    print(f"\n  Found {len(images)} image(s) to process.\n")

    results_summary = []
    total_start = time.time()

    for img_path in images:
        banner(f"📂  Processing: {img_path.name}", "─", 65)

        start = time.time()
        try:
            # Step 1: Detect document type
            print("  ⏳ Detecting document type...")
            generic = extract_generic_ocr(str(img_path), lang="eng+hin")
            detected = generic.get("detected_document_type")
            emoji = DOC_EMOJI.get(detected, "📃")
            print(f"  🔍 Detected: {emoji}  {detected or 'Unknown'}")

            # Step 2: Extract fields
            if detected in EXTRACTORS:
                print(f"  ⏳ Extracting fields using {detected} extractor...")
                result = EXTRACTORS[detected](str(img_path))
                if not show_full:
                    result = apply_privacy(result, detected)
            else:
                result = generic

            elapsed = round(time.time() - start, 2)

            # Print extracted fields
            doc_type = result.get("document_type", "unknown")
            print()
            print_result(result, doc_type)

            # Warnings
            warnings = result.get("meta", {}).get("warnings", [])
            if warnings:
                print("\n  ⚠️  Warnings:")
                for w in warnings:
                    print(f"    • {w}")

            print(f"\n  ⏱  Processed in {elapsed}s")

            results_summary.append({
                "file": img_path.name,
                "document_type": doc_type,
                "elapsed_seconds": elapsed,
                "status": "ok"
            })

        except Exception as e:
            elapsed = round(time.time() - start, 2)
            print(f"\n  ❌  Error: {e}")
            results_summary.append({
                "file": img_path.name,
                "document_type": "error",
                "elapsed_seconds": elapsed,
                "status": "error",
                "error": str(e)
            })

    # ── Summary table ──────────────────────────────────────────────────────
    total_elapsed = round(time.time() - total_start, 2)
    banner("📊  Summary", "═", 65)

    col_fmt = "  {:<30} {:<20} {:<10} {}"
    print(col_fmt.format("File", "Doc Type", "Time (s)", "Status"))
    print("  " + "─" * 60)
    for r in results_summary:
        status = "✅ OK" if r["status"] == "ok" else "❌ ERROR"
        print(col_fmt.format(
            r["file"][:30],
            r["document_type"],
            str(r["elapsed_seconds"]),
            status
        ))

    ok = sum(1 for r in results_summary if r["status"] == "ok")
    err = len(results_summary) - ok
    print("  " + "─" * 60)
    print(f"\n  ✅ Success: {ok}   ❌ Failed: {err}   "
          f"⏱ Total: {total_elapsed}s")
    print()


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Master demo: Run all OCR extractors across a samples folder."
    )
    parser.add_argument(
        "--samples-dir", default="samples",
        help="Path to folder with sample document images (default: samples/)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Disable PII masking — show all fields unmasked."
    )
    args = parser.parse_args()
    run_all(args.samples_dir, show_full=args.show_full)
