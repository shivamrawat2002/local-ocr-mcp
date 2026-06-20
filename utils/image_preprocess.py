"""
image_preprocess.py
-------------------
OpenCV-based image preprocessing pipeline for OCR.
Improves accuracy on low-quality, skewed, or noisy document scans.
"""

import cv2
import numpy as np
from PIL import Image
from pathlib import Path
import pytesseract

# ── Configure Tesseract path for Windows ────────────────────────────────
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESSERACT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def load_image(image_path: str) -> np.ndarray:
    """Load an image from disk and return as a numpy array (BGR)."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}:
        raise ValueError(f"Unsupported image format: {path.suffix}")

    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")
    return img


def to_grayscale(img: np.ndarray) -> np.ndarray:
    """Convert BGR image to grayscale."""
    if len(img.shape) == 3:
        return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return img


def denoise(img: np.ndarray) -> np.ndarray:
    """Apply Non-Local Means denoising for cleaner text."""
    if len(img.shape) == 3:
        return cv2.fastNlMeansDenoisingColored(img, None, 10, 10, 7, 21)
    return cv2.fastNlMeansDenoising(img, None, 10, 7, 21)


def enhance_contrast(img: np.ndarray) -> np.ndarray:
    """Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)."""
    gray = to_grayscale(img)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def threshold_image(img: np.ndarray) -> np.ndarray:
    """Apply adaptive thresholding for better text-background separation."""
    gray = to_grayscale(img)
    return cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11, 2
    )


def deskew(img: np.ndarray) -> np.ndarray:
    """Detect and correct image skew using Hough transform."""
    gray = to_grayscale(img)
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, 200)

    if lines is None:
        return img

    angles = []
    for line in lines[:20]:  # use top 20 lines
        rho, theta = line[0]
        angle = (theta * 180 / np.pi) - 90
        if abs(angle) < 45:
            angles.append(angle)

    if not angles:
        return img

    median_angle = float(np.median(angles))

    if abs(median_angle) < 0.5:
        return img  # no significant skew

    h, w = img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
    rotated = cv2.warpAffine(
        img, M, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )
    return rotated


def upscale_for_ocr(img: np.ndarray, target_dpi: int = 300) -> np.ndarray:
    """
    Upscale image if it's too small for reliable OCR.
    Targets approximately 300 DPI equivalent resolution.
    """
    h, w = img.shape[:2]
    # If image is smaller than 1000px wide, upscale 2x
    if w < 1000:
        scale = 2.0
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return img


def sharpen(img: np.ndarray) -> np.ndarray:
    """Apply sharpening kernel to enhance text edges."""
    kernel = np.array([
        [0, -1,  0],
        [-1, 5, -1],
        [0, -1,  0]
    ])
    return cv2.filter2D(img, -1, kernel)


def preprocess_for_ocr(image_path: str, aggressive: bool = False) -> np.ndarray:
    """
    Full preprocessing pipeline for OCR.

    Args:
        image_path: Path to the input image.
        aggressive: If True, applies thresholding (better for low-quality scans).

    Returns:
        Preprocessed grayscale numpy array ready for OCR.
    """
    img = load_image(image_path)
    img = upscale_for_ocr(img)
    img = deskew(img)
    img = denoise(img)
    img = enhance_contrast(img)

    if aggressive:
        img = threshold_image(img)
    else:
        img = sharpen(img)

    return img


def preprocess_to_pil(image_path: str, aggressive: bool = False) -> Image.Image:
    """Preprocess and return a PIL Image (used by pytesseract)."""
    arr = preprocess_for_ocr(image_path, aggressive=aggressive)
    if len(arr.shape) == 2:
        return Image.fromarray(arr)
    return Image.fromarray(cv2.cvtColor(arr, cv2.COLOR_BGR2RGB))
