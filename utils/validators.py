"""
validators.py
-------------
Pydantic models for validated, typed extraction results.
Each document type has its own structured output model.
"""

from pydantic import BaseModel, Field
from typing import Optional


class ExtractionMeta(BaseModel):
    """Metadata about the extraction process."""
    engine: str = Field(description="OCR engine used (tesseract / easyocr)")
    confidence: Optional[float] = Field(None, description="Confidence score 0-1 if available")
    warnings: list[str] = Field(default_factory=list, description="Any warnings during extraction")


class AadhaarResult(BaseModel):
    """Extracted fields from an Aadhaar card."""
    name: Optional[str] = None
    dob: Optional[str] = Field(None, description="Date of birth in DD/MM/YYYY format")
    gender: Optional[str] = None
    aadhaar_number: Optional[str] = Field(None, description="Masked: XXXX XXXX 1234")
    address: Optional[str] = None
    pincode: Optional[str] = None
    document_type: str = "aadhaar"
    meta: ExtractionMeta


class PassportResult(BaseModel):
    """Extracted fields from a Passport."""
    surname: Optional[str] = None
    given_names: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None
    dob: Optional[str] = Field(None, description="Date of birth in DD/MM/YYYY format")
    sex: Optional[str] = None
    place_of_birth: Optional[str] = None
    issue_date: Optional[str] = None
    expiry_date: Optional[str] = None
    place_of_issue: Optional[str] = None
    mrz_line1: Optional[str] = Field(None, description="Machine Readable Zone line 1")
    mrz_line2: Optional[str] = Field(None, description="Machine Readable Zone line 2")
    document_type: str = "passport"
    meta: ExtractionMeta


class PANCardResult(BaseModel):
    """Extracted fields from a PAN Card."""
    name: Optional[str] = None
    fathers_name: Optional[str] = None
    dob: Optional[str] = Field(None, description="Date of birth in DD/MM/YYYY format")
    pan_number: Optional[str] = Field(None, description="10-character PAN number e.g. ABCDE1234F")
    document_type: str = "pan_card"
    meta: ExtractionMeta


class DrivingLicenseResult(BaseModel):
    """Extracted fields from a Driving License."""
    name: Optional[str] = None
    dob: Optional[str] = None
    dl_number: Optional[str] = None
    issue_date: Optional[str] = None
    valid_to: Optional[str] = None
    address: Optional[str] = None
    vehicle_classes: list[str] = Field(default_factory=list)
    state: Optional[str] = None
    document_type: str = "driving_license"
    meta: ExtractionMeta


class GenericOCRResult(BaseModel):
    """Result from generic OCR on any document."""
    raw_text: str
    detected_document_type: Optional[str] = Field(
        None,
        description="Auto-detected document type if recognizable"
    )
    key_values: dict[str, str] = Field(
        default_factory=dict,
        description="Key-value pairs detected from structured fields"
    )
    document_type: str = "unknown"
    meta: ExtractionMeta
