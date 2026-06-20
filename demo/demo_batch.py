"""
demo_batch.py
-------------
Demo: Run OCR extraction on a FOLDER of document images in batch mode.

Processes all supported image files in a directory, auto-detects each
document type, extracts fields, and outputs a consolidated JSON report.

Usage:
    python demo/demo_batch.py --folder <path_to_folder>
    python demo/demo_batch.py --folder samples/
    python demo/demo_batch.py --folder samples/ --output results.json
    python demo/demo_batch.py --folder samples/ --show-full

Output:
    - Prints a live summary table as each image is processed.
    - Saves a full JSON report to --output (default: batch_results.json).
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
    "voter_id":        "🗳️",
    "bank_statement":  "🏦",
    "invoice":         "🧾",
}


# ── Helpers ────────────────────────────────────────────────────────────────

def process_image(image_path: str, show_full: bool) -> dict:
    """Process a single image: detect type, extract, apply privacy."""
    generic = extract_generic_ocr(image_path, lang="eng+hin")
    detected = generic.get("detected_document_type")

    if detected in EXTRACTORS:
        result = EXTRACTORS[detected](image_path)
        if not show_full:
            result = apply_privacy(result, detected)
    else:
        result = generic

    return result


def truncate(value, max_len=30):
    if value is None:
        return "—"
    s = str(value)
    return s if len(s) <= max_len else s[:max_len - 1] + "…"


# ── Main demo ──────────────────────────────────────────────────────────────

def run_demo(folder: str, output_file: str, show_full: bool):
    folder_path = Path(folder)
    if not folder_path.is_dir():
        print(f"❌  Not a directory: {folder}")
        sys.exit(1)

    images = [p for p in sorted(folder_path.iterdir())
              if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS]

    if not images:
        print(f"⚠️   No supported images found in: {folder}")
        print(f"     Supported formats: {', '.join(SUPPORTED_EXTS)}")
        sys.exit(0)

    width = 72
    print("\n" + "═" * width)
    print(f"  📂  BATCH OCR DEMO — {folder_path.resolve()}")
    print(f"  Found {len(images)} image(s) to process")
    print("═" * width)

    col_fmt = "  {:<4} {:<28} {:<18} {:<12} {}"
    print(col_fmt.format("#", "File", "Doc Type", "Time (s)", "Key Field"))
    print("  " + "─" * (width - 4))

    all_results = []
    success_count = 0
    fail_count = 0

    for i, img_path in enumerate(images, 1):
        start = time.time()
        try:
            result = process_image(str(img_path), show_full=show_full)
            elapsed = round(time.time() - start, 2)

            doc_type = result.get("document_type", "unknown")
            emoji = DOC_EMOJI.get(doc_type, "📃")

            # Pick a meaningful key field to display in the table
            key_field = (
                result.get("name") or
                result.get("surname") or
                result.get("raw_text", "")[:30]
            )

            print(col_fmt.format(
                i,
                truncate(img_path.name, 28),
                f"{emoji} {doc_type}",
                str(elapsed),
                truncate(key_field, 22)
            ))

            all_results.append({
                "file": str(img_path.name),
                "path": str(img_path.resolve()),
                "document_type": doc_type,
                "elapsed_seconds": elapsed,
                "result": result,
            })
            success_count += 1

        except Exception as e:
            elapsed = round(time.time() - start, 2)
            print(col_fmt.format(i, truncate(img_path.name, 28), "❌ ERROR", str(elapsed), str(e)[:30]))
            all_results.append({
                "file": str(img_path.name),
                "path": str(img_path.resolve()),
                "document_type": "error",
                "elapsed_seconds": elapsed,
                "error": str(e),
            })
            fail_count += 1

    print("  " + "─" * (width - 4))
    print(f"\n  ✅ Success: {success_count}   ❌ Failed: {fail_count}   Total: {len(images)}")

    # Save JSON report
    output_path = Path(output_file)
    report = {
        "summary": {
            "folder": str(folder_path.resolve()),
            "total": len(images),
            "success": success_count,
            "failed": fail_count,
        },
        "results": all_results,
    }
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n  📝 Full report saved → {output_path.resolve()}")
    print()


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Demo: Batch OCR extraction from a folder of document images."
    )
    parser.add_argument(
        "--folder", required=True,
        help="Path to a folder containing document images."
    )
    parser.add_argument(
        "--output", default="batch_results.json",
        help="Path for the output JSON report (default: batch_results.json)."
    )
    parser.add_argument(
        "--show-full", action="store_true",
        help="Disable PII masking — show all fields unmasked."
    )
    args = parser.parse_args()
    run_demo(args.folder, args.output, show_full=args.show_full)
