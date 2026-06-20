"""
server.py
---------
Document OCR MCP Server
========================
A FastMCP server that exposes OCR tools for identity documents.
Supports: Aadhaar Card, Passport, PAN Card, Driving License, Generic OCR.

Usage:
    python server.py                  # run via stdio (Claude Desktop)
    fastmcp dev server.py             # run with MCP Inspector (browser UI)

Claude Desktop config (~\\AppData\\Roaming\\Claude\\claude_desktop_config.json):
    {
      "mcpServers": {
        "document-ocr": {
          "command": "python",
          "args": ["d:\\\\mcp\\\\server.py"]
        }
      }
    }
"""

import os
import sys
from pathlib import Path
from typing import Literal, Optional

# Ensure project root is in path
sys.path.insert(0, str(Path(__file__).parent))

# ── Configure Tesseract OCR path (Windows) ─────────────────────────────────
import pytesseract

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESSERACT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
else:
    # Fallback: let it use PATH (works if Tesseract is added to system PATH)
    pass

from fastmcp import FastMCP

from tools.aadhaar import extract_aadhaar_fields
from tools.passport import extract_passport_fields
from tools.pan_card import extract_pan_fields
from tools.driving_license import extract_driving_license_fields
from tools.generic_ocr import extract_generic_ocr

# ── Initialize FastMCP server ──────────────────────────────────────────────

mcp = FastMCP(
    name="DocumentOCR",
    instructions="""
    You are connected to a Document OCR MCP Server running LOCALLY on the user's
    Windows machine.

    CRITICAL RULES:

    1. When the user ATTACHES or PASTES an image in the chat, you will receive
       the image as part of the conversation. Read it, encode it as base64 bytes,
       and call extract_from_image_data(image_base64=<base64string>, document_type="auto").

    2. When the user gives a LOCAL FILE PATH (e.g. C:\\Users\\...\\image.jpg or
       D:\\docs\\scan.png), you CANNOT read that file yourself — it lives on the
       user's machine. Instead, call:
           read_file_and_extract(image_path=<exact path>, document_type="auto")
       The MCP server runs locally and will read the file for you.
       Do NOT ask the user to upload or share the file. Do NOT try to open URLs.

    3. NEVER say 'please upload the file'. NEVER check an uploads directory.
       NEVER try to access a local path yourself.

    TOOLS:
    - read_file_and_extract(image_path, document_type) → PRIMARY for file paths: server reads the file locally
    - extract_from_image_data(image_base64, document_type) → use when image is attached/pasted in chat
    - extract_aadhaar(image_path)         → Aadhaar card (server reads file)
    - extract_passport(image_path)        → Passport (server reads file)
    - extract_pan_card(image_path)        → PAN card (server reads file)
    - extract_driving_license(image_path) → Driving License (server reads file)
    - extract_any_document(image_path)    → Auto-detect (server reads file)
    - ocr_raw_text(image_path)            → Raw text (server reads file)
    """
)


# ── Tool 1: Aadhaar Card ───────────────────────────────────────────────────

@mcp.tool
def extract_aadhaar(
    image_path: str,
) -> dict:
    """
    Extract structured data from an Aadhaar card image (front or back).

    Extracts:
    - name: Full name of the holder
    - dob: Date of birth (DD/MM/YYYY)
    - gender: Male / Female
    - aadhaar_number: Full 12-digit number
    - address: Full address
    - pincode: 6-digit postal code

    Args:
        image_path: Absolute path to the Aadhaar card image file
                    (supports jpg, jpeg, png, bmp, tiff, webp).

    Returns:
        Dictionary with all extracted fields.

    Example:
        extract_aadhaar("C:/Users/user/aadhaar_front.jpg")
    """
    _validate_image_path(image_path)
    return extract_aadhaar_fields(image_path)


# ── Tool 2: Passport ───────────────────────────────────────────────────────

@mcp.tool
def extract_passport(
    image_path: str,
) -> dict:
    """
    Extract structured data from a Passport image.

    Uses ICAO 9303 MRZ (Machine Readable Zone) parsing for high accuracy.

    Extracts:
    - surname, given_names
    - passport_number (full)
    - nationality
    - dob: Date of birth
    - sex: Male / Female
    - place_of_birth, place_of_issue
    - issue_date, expiry_date
    - mrz_line1, mrz_line2 (full)

    Args:
        image_path: Absolute path to the passport image file.

    Returns:
        Dictionary with all extracted passport fields.

    Example:
        extract_passport("C:/Users/user/passport_photo.png")
    """
    _validate_image_path(image_path)
    return extract_passport_fields(image_path)


# ── Tool 3: PAN Card ───────────────────────────────────────────────────────

@mcp.tool
def extract_pan_card(
    image_path: str,
) -> dict:
    """
    Extract structured data from an Indian PAN Card image.

    Extracts:
    - name: Cardholder's full name
    - fathers_name: Father's name
    - dob: Date of birth (DD/MM/YYYY)
    - pan_number: Full 10-character PAN number

    Args:
        image_path: Absolute path to the PAN card image file.

    Returns:
        Dictionary with all extracted PAN card fields.

    Example:
        extract_pan_card("C:/Users/user/pan_card.jpg")
    """
    _validate_image_path(image_path)
    return extract_pan_fields(image_path)


# ── Tool 4: Driving License ────────────────────────────────────────────────

@mcp.tool
def extract_driving_license(
    image_path: str,
) -> dict:
    """
    Extract structured data from an Indian Driving License image.

    Extracts:
    - name: License holder's name
    - dob: Date of birth
    - dl_number: Full DL number
    - issue_date: Date of issue
    - valid_to: Validity expiry date
    - address: Registered address
    - vehicle_classes: List of vehicle class codes (e.g. LMV, MCWG)
    - state: Inferred state from DL number prefix

    Args:
        image_path: Absolute path to the driving license image file.

    Returns:
        Dictionary with all extracted DL fields.

    Example:
        extract_driving_license("C:/Users/user/dl_front.png")
    """
    _validate_image_path(image_path)
    return extract_driving_license_fields(image_path)


# ── Tool 5: Auto-detect any document ──────────────────────────────────────

@mcp.tool
def extract_any_document(
    image_path: str,
    document_type: Optional[Literal["aadhaar", "passport", "pan_card", "driving_license", "auto"]] = "auto",
) -> dict:
    """
    Automatically detect and extract data from any supported identity document.

    Supported documents: Aadhaar Card, Passport, PAN Card, Driving License.

    If document_type is 'auto' (default), the server will detect the document
    type automatically from the image content.

    Args:
        image_path: Absolute path to the document image file.
        document_type: One of 'aadhaar', 'passport', 'pan_card', 'driving_license',
                       or 'auto' (default) to let the server detect automatically.

    Returns:
        Dictionary with extracted fields from the detected document type.

    Example:
        extract_any_document("C:/Users/user/document.jpg")
        extract_any_document("C:/Users/user/document.jpg", document_type="passport")
    """
    _validate_image_path(image_path)

    if document_type == "auto":
        # Use generic OCR to detect document type first
        generic = extract_generic_ocr(image_path, lang="eng+hin")
        detected = generic.get("detected_document_type")

        if detected == "aadhaar":
            return extract_aadhaar_fields(image_path)
        elif detected == "passport":
            return extract_passport_fields(image_path)
        elif detected == "pan_card":
            return extract_pan_fields(image_path)
        elif detected == "driving_license":
            return extract_driving_license_fields(image_path)
        else:
            # Unknown document — return generic OCR result
            generic["meta"]["warnings"].append(
                f"Could not detect document type. Raw OCR result returned. "
                f"Try specifying document_type explicitly."
            )
            return generic

    # Explicit document type
    extractors = {
        "aadhaar": extract_aadhaar_fields,
        "passport": extract_passport_fields,
        "pan_card": extract_pan_fields,
        "driving_license": extract_driving_license_fields,
    }
    extractor = extractors[document_type]
    return extractor(image_path)


# ── Tool 6: Raw text OCR ───────────────────────────────────────────────────

@mcp.tool
def ocr_raw_text(
    image_path: str,
    language: str = "eng"
) -> dict:
    """
    Extract raw text from any image using OCR.

    Use this for documents not specifically supported (bank statements,
    certificates, invoices, letters, etc.) or when you need the raw
    text content for further processing.

    Args:
        image_path: Absolute path to the image file
                    (supports jpg, jpeg, png, bmp, tiff, webp).
        language: Tesseract language code(s). Examples:
                  - 'eng' (English, default)
                  - 'hin' (Hindi)
                  - 'eng+hin' (English + Hindi)
                  - 'eng+tam' (English + Tamil)
                  Full list: https://tesseract-ocr.github.io/tessdoc/Data-Files-in-different-versions.html

    Returns:
        Dictionary with:
        - raw_text: Full extracted text
        - detected_document_type: Auto-detected document type (if recognizable)
        - key_values: Extracted key-value pairs from structured fields

    Example:
        ocr_raw_text("C:/Users/user/certificate.jpg")
        ocr_raw_text("C:/Users/user/letter.png", language="eng+hin")
    """
    _validate_image_path(image_path)
    return extract_generic_ocr(image_path, lang=language)


# ── Tool 7: Read a local file path and extract (primary tool for file paths) ──

@mcp.tool
def read_file_and_extract(
    image_path: str,
    document_type: Literal["aadhaar", "passport", "pan_card", "driving_license", "auto"] = "auto",
) -> dict:
    """
    Read an image file from the LOCAL machine by path and extract document data.

    USE THIS TOOL whenever the user provides a file path (e.g. C:\\Users\\...\\scan.jpg).
    Claude cannot access local files directly — this tool runs on the user's machine
    and reads the file on Claude's behalf.

    Args:
        image_path: Absolute local path to the image file on the user's machine.
                    Examples: "C:/Users/john/aadhaar.jpg", "D:/scans/passport.png"
        document_type: One of 'aadhaar', 'passport', 'pan_card', 'driving_license',
                       or 'auto' (default) to auto-detect the document type.

    Returns:
        Dictionary with all extracted document fields in full (no masking).

    Example:
        read_file_and_extract("C:/Users/user/aadhaar_front.jpg")
        read_file_and_extract("D:/docs/passport.png", document_type="passport")
    """
    _validate_image_path(image_path)

    if document_type == "auto":
        generic = extract_generic_ocr(image_path, lang="eng+hin")
        detected = generic.get("detected_document_type")
        if detected == "aadhaar":
            return extract_aadhaar_fields(image_path)
        elif detected == "passport":
            return extract_passport_fields(image_path)
        elif detected == "pan_card":
            return extract_pan_fields(image_path)
        elif detected == "driving_license":
            return extract_driving_license_fields(image_path)
        else:
            generic.setdefault("meta", {}).setdefault("warnings", []).append(
                "Could not detect document type. Raw OCR result returned. "
                "Try specifying document_type explicitly."
            )
            return generic
    else:
        extractors = {
            "aadhaar": extract_aadhaar_fields,
            "passport": extract_passport_fields,
            "pan_card": extract_pan_fields,
            "driving_license": extract_driving_license_fields,
        }
        return extractors[document_type](image_path)


# ── Tool 8: Accept base64 image data (for attachments/paste in Claude chat) ──

@mcp.tool
def extract_from_image_data(
    image_base64: str,
    document_type: Literal["aadhaar", "passport", "pan_card", "driving_license", "auto"] = "auto",
) -> dict:
    """
    Extract data from an image provided as base64-encoded bytes.

    USE THIS TOOL when the user attaches or pastes an image directly in the chat.
    You receive the image content, encode it as base64, and pass it here.
    No file path needed — the image data is passed directly.

    Args:
        image_base64: Base64-encoded image data (the raw image bytes encoded as base64 string).
        document_type: One of 'aadhaar', 'passport', 'pan_card', 'driving_license',
                       or 'auto' (default) to auto-detect.

    Returns:
        Dictionary with all extracted document fields in full (no masking).
    """
    import base64
    import tempfile
    import os

    # Decode base64 → bytes → save to temp file
    try:
        # Strip data URL prefix if present (e.g. "data:image/jpeg;base64,")
        if "," in image_base64:
            image_base64 = image_base64.split(",", 1)[1]
        image_bytes = base64.b64decode(image_base64)
    except Exception as e:
        raise ValueError(f"Invalid base64 image data: {e}")

    # Write to a temporary file
    suffix = ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(image_bytes)
        tmp_path = tmp.name

    try:
        # Route to correct extractor
        if document_type == "auto":
            generic = extract_generic_ocr(tmp_path, lang="eng+hin")
            detected = generic.get("detected_document_type")
            if detected == "aadhaar":
                return extract_aadhaar_fields(tmp_path)
            elif detected == "passport":
                return extract_passport_fields(tmp_path)
            elif detected == "pan_card":
                return extract_pan_fields(tmp_path)
            elif detected == "driving_license":
                return extract_driving_license_fields(tmp_path)
            else:
                return generic
        else:
            extractors = {
                "aadhaar": extract_aadhaar_fields,
                "passport": extract_passport_fields,
                "pan_card": extract_pan_fields,
                "driving_license": extract_driving_license_fields,
            }
            return extractors[document_type](tmp_path)
    finally:
        os.unlink(tmp_path)  # always delete temp file


# ── Helper: Validate image path ────────────────────────────────────────────

def _validate_image_path(image_path: str) -> None:
    """Raise a clear error if the image path is invalid."""
    path = Path(image_path)
    supported = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}

    if not path.exists():
        raise FileNotFoundError(
            f"Image file not found: '{image_path}'\n"
            f"Please provide a valid absolute path to an existing image file."
        )

    if path.suffix.lower() not in supported:
        raise ValueError(
            f"Unsupported image format: '{path.suffix}'\n"
            f"Supported formats: {', '.join(supported)}"
        )


# ── Entry point ────────────────────────────────────────────────────────────

def main():
    mcp.run()


if __name__ == "__main__":
    main()
