"""
app.py
------
Flask web app for Document OCR.
Drag & drop or paste any document image — get extracted data instantly.
"""

import sys
import os
import base64
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import pytesseract
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESSERACT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

from flask import Flask, request, jsonify, render_template_string
from tools.aadhaar import extract_aadhaar_fields
from tools.passport import extract_passport_fields
from tools.pan_card import extract_pan_fields
from tools.driving_license import extract_driving_license_fields
from tools.generic_ocr import extract_generic_ocr

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Document OCR — AI Extractor</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg: #0a0a0f;
    --surface: #12121a;
    --surface2: #1a1a28;
    --border: rgba(255,255,255,0.08);
    --accent: #7c6af7;
    --accent2: #a78bfa;
    --green: #22c55e;
    --red: #ef4444;
    --text: #f1f0ff;
    --muted: #6b7280;
    --card-glow: rgba(124,106,247,0.15);
  }

  body {
    font-family: 'Inter', sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
  }

  /* Background orbs */
  body::before, body::after {
    content: '';
    position: fixed;
    border-radius: 50%;
    filter: blur(120px);
    pointer-events: none;
    z-index: 0;
  }
  body::before {
    width: 600px; height: 600px;
    background: radial-gradient(circle, rgba(124,106,247,0.12), transparent 70%);
    top: -100px; left: -100px;
  }
  body::after {
    width: 500px; height: 500px;
    background: radial-gradient(circle, rgba(167,139,250,0.08), transparent 70%);
    bottom: -100px; right: -100px;
  }

  .container {
    position: relative;
    z-index: 1;
    max-width: 900px;
    margin: 0 auto;
    padding: 40px 24px 80px;
  }

  /* Header */
  header { text-align: center; margin-bottom: 48px; }
  .badge {
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(124,106,247,0.15);
    border: 1px solid rgba(124,106,247,0.3);
    border-radius: 100px;
    padding: 6px 16px;
    font-size: 13px; font-weight: 500;
    color: var(--accent2);
    margin-bottom: 20px;
  }
  .badge span { width: 7px; height: 7px; background: var(--accent2); border-radius: 50%; animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
  h1 { font-size: clamp(32px, 5vw, 52px); font-weight: 800; line-height: 1.1; letter-spacing: -1px; }
  h1 span { background: linear-gradient(135deg, var(--accent2), #c084fc); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .subtitle { margin-top: 14px; color: var(--muted); font-size: 16px; }

  /* Doc type tabs */
  .tabs {
    display: flex; gap: 8px; flex-wrap: wrap;
    justify-content: center; margin-bottom: 32px;
  }
  .tab {
    padding: 8px 18px; border-radius: 100px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--muted); font-size: 14px; font-weight: 500;
    cursor: pointer; transition: all 0.2s;
  }
  .tab:hover { border-color: var(--accent); color: var(--accent2); }
  .tab.active {
    background: rgba(124,106,247,0.2);
    border-color: var(--accent);
    color: var(--accent2);
  }

  /* Drop zone */
  .dropzone {
    border: 2px dashed var(--border);
    border-radius: 20px;
    background: var(--surface);
    padding: 60px 40px;
    text-align: center;
    cursor: pointer;
    transition: all 0.25s ease;
    position: relative;
    overflow: hidden;
  }
  .dropzone::before {
    content: '';
    position: absolute; inset: 0;
    background: radial-gradient(circle at 50% 50%, var(--card-glow), transparent 70%);
    opacity: 0; transition: opacity 0.3s;
  }
  .dropzone:hover::before, .dropzone.dragover::before { opacity: 1; }
  .dropzone:hover, .dropzone.dragover {
    border-color: var(--accent);
    transform: translateY(-2px);
    box-shadow: 0 20px 60px rgba(124,106,247,0.15);
  }
  .drop-icon {
    font-size: 56px; margin-bottom: 16px;
    filter: drop-shadow(0 0 20px rgba(124,106,247,0.4));
    animation: float 3s ease-in-out infinite;
  }
  @keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-8px)} }
  .drop-title { font-size: 20px; font-weight: 600; margin-bottom: 8px; }
  .drop-sub { color: var(--muted); font-size: 14px; }
  .drop-sub strong { color: var(--accent2); }
  .browse-btn {
    display: inline-block; margin-top: 20px;
    padding: 10px 24px; border-radius: 100px;
    background: linear-gradient(135deg, var(--accent), #a855f7);
    color: white; font-weight: 600; font-size: 14px;
    cursor: pointer; border: none;
    box-shadow: 0 4px 20px rgba(124,106,247,0.35);
    transition: all 0.2s;
  }
  .browse-btn:hover { transform: translateY(-1px); box-shadow: 0 8px 28px rgba(124,106,247,0.5); }

  /* Preview */
  #preview-section { display: none; margin-top: 24px; }
  .preview-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px; overflow: hidden;
  }
  .preview-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 16px 20px;
    border-bottom: 1px solid var(--border);
  }
  .preview-header span { font-weight: 600; font-size: 15px; }
  .clear-btn {
    background: none; border: 1px solid var(--border);
    color: var(--muted); padding: 4px 12px;
    border-radius: 100px; font-size: 13px; cursor: pointer;
    transition: all 0.2s;
  }
  .clear-btn:hover { border-color: var(--red); color: var(--red); }
  #preview-img {
    width: 100%; max-height: 320px; object-fit: contain;
    background: #0d0d16; padding: 16px;
  }
  .extract-btn {
    width: 100%; padding: 16px;
    background: linear-gradient(135deg, var(--accent), #a855f7);
    color: white; font-size: 16px; font-weight: 700;
    border: none; cursor: pointer;
    transition: all 0.2s; position: relative; overflow: hidden;
  }
  .extract-btn:hover { opacity: 0.9; }
  .extract-btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .extract-btn .spinner {
    display: none; width: 18px; height: 18px;
    border: 2px solid rgba(255,255,255,0.3);
    border-top-color: white;
    border-radius: 50%; animation: spin 0.7s linear infinite;
    margin: 0 auto;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  /* Results */
  #result-section { display: none; margin-top: 24px; }
  .result-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px; overflow: hidden;
  }
  .result-header {
    display: flex; align-items: center; gap: 10px;
    padding: 16px 20px;
    border-bottom: 1px solid var(--border);
    background: linear-gradient(135deg, rgba(124,106,247,0.1), rgba(168,85,247,0.05));
  }
  .result-header .doc-badge {
    padding: 4px 12px; border-radius: 100px;
    background: rgba(124,106,247,0.2); border: 1px solid rgba(124,106,247,0.3);
    font-size: 12px; font-weight: 600; color: var(--accent2); text-transform: uppercase; letter-spacing: 0.5px;
  }
  .result-header h3 { font-size: 16px; font-weight: 600; }
  .fields-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 1px; background: var(--border);
  }
  .field {
    background: var(--surface); padding: 16px 20px;
    transition: background 0.15s;
  }
  .field:hover { background: var(--surface2); }
  .field-label {
    font-size: 11px; font-weight: 600; letter-spacing: 0.8px;
    text-transform: uppercase; color: var(--muted); margin-bottom: 6px;
  }
  .field-value {
    font-size: 15px; font-weight: 500; color: var(--text);
    word-break: break-all;
  }
  .field-value.masked { color: var(--muted); font-family: monospace; }
  .field-value.empty { color: var(--muted); font-style: italic; font-size: 13px; }
  .warnings-box {
    padding: 14px 20px;
    background: rgba(239,68,68,0.08);
    border-top: 1px solid rgba(239,68,68,0.2);
    font-size: 13px; color: #fca5a5;
  }
  .warnings-box strong { display: block; margin-bottom: 4px; }
  .meta-bar {
    padding: 12px 20px;
    border-top: 1px solid var(--border);
    display: flex; gap: 16px; flex-wrap: wrap;
    font-size: 12px; color: var(--muted);
  }
  .meta-bar span strong { color: var(--text); }

  /* Error */
  .error-box {
    background: rgba(239,68,68,0.1);
    border: 1px solid rgba(239,68,68,0.3);
    border-radius: 12px; padding: 16px 20px;
    color: #fca5a5; font-size: 14px; margin-top: 20px;
  }

  /* Supported docs */
  .docs-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(180px,1fr));
    gap: 12px; margin-top: 40px;
  }
  .doc-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 12px; padding: 16px;
    display: flex; align-items: center; gap: 12px;
    font-size: 14px; font-weight: 500;
    transition: all 0.2s;
  }
  .doc-card:hover { border-color: var(--accent); transform: translateY(-2px); }
  .doc-card .icon { font-size: 28px; }

  input[type=file] { display: none; }
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="badge"><span></span> AI-Powered OCR · 100% Local</div>
    <h1>Document <span>OCR Extractor</span></h1>
    <p class="subtitle">Paste, drag & drop, or browse any identity document image<br>to instantly extract structured data using AI OCR.</p>
  </header>

  <!-- Document type selector -->
  <div class="tabs">
    <div class="tab active" data-type="auto">🔍 Auto Detect</div>
    <div class="tab" data-type="aadhaar">🪪 Aadhaar</div>
    <div class="tab" data-type="passport">🛂 Passport</div>
    <div class="tab" data-type="pan_card">📄 PAN Card</div>
    <div class="tab" data-type="driving_license">🚗 Driving License</div>
  </div>

  <!-- Drop zone -->
  <div class="dropzone" id="dropzone">
    <div class="drop-icon">📋</div>
    <div class="drop-title">Paste, Drag & Drop or Browse</div>
    <div class="drop-sub">Supports <strong>JPG, PNG, JPEG, BMP, TIFF, WEBP</strong></div>
    <div class="drop-sub" style="margin-top:6px">Press <strong>Ctrl+V</strong> to paste from clipboard</div>
    <label class="browse-btn" for="file-input">Browse File</label>
    <input type="file" id="file-input" accept=".jpg,.jpeg,.png,.bmp,.tiff,.tif,.webp">
  </div>

  <!-- Preview -->
  <div id="preview-section">
    <div class="preview-card">
      <div class="preview-header">
        <span>📷 Image Preview</span>
        <button class="clear-btn" id="clear-btn">✕ Clear</button>
      </div>
      <img id="preview-img" alt="Document preview">
      <button class="extract-btn" id="extract-btn" onclick="extractData()">
        <span id="btn-text">⚡ Extract Data</span>
        <div class="spinner" id="spinner"></div>
      </button>
    </div>
  </div>

  <!-- Results -->
  <div id="result-section">
    <div class="result-card" id="result-card"></div>
  </div>

  <!-- Error -->
  <div class="error-box" id="error-box" style="display:none"></div>

  <!-- Supported docs -->
  <div class="docs-grid">
    <div class="doc-card"><span class="icon">🪪</span> Aadhaar Card</div>
    <div class="doc-card"><span class="icon">🛂</span> Passport</div>
    <div class="doc-card"><span class="icon">📄</span> PAN Card</div>
    <div class="doc-card"><span class="icon">🚗</span> Driving License</div>
  </div>
</div>

<script>
  let currentFile = null;
  let selectedType = 'auto';

  // Tab selection
  document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      selectedType = tab.dataset.type;
    });
  });

  // File input
  document.getElementById('file-input').addEventListener('change', e => {
    if (e.target.files[0]) loadFile(e.target.files[0]);
  });

  // Drag & drop
  const dz = document.getElementById('dropzone');
  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('dragover'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
  dz.addEventListener('drop', e => {
    e.preventDefault(); dz.classList.remove('dragover');
    const f = e.dataTransfer.files[0];
    if (f) loadFile(f);
  });

  // Paste from clipboard (Ctrl+V)
  document.addEventListener('paste', e => {
    const items = e.clipboardData?.items;
    if (!items) return;
    for (const item of items) {
      if (item.type.startsWith('image/')) {
        const f = item.getAsFile();
        if (f) { loadFile(f); break; }
      }
    }
  });

  function loadFile(file) {
    currentFile = file;
    const reader = new FileReader();
    reader.onload = ev => {
      document.getElementById('preview-img').src = ev.target.result;
      document.getElementById('preview-section').style.display = 'block';
      document.getElementById('result-section').style.display = 'none';
      document.getElementById('error-box').style.display = 'none';
      document.getElementById('result-card').innerHTML = '';
      // scroll to preview
      document.getElementById('preview-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
    };
    reader.readAsDataURL(file);
  }

  // Clear
  document.getElementById('clear-btn').addEventListener('click', () => {
    currentFile = null;
    document.getElementById('preview-section').style.display = 'none';
    document.getElementById('result-section').style.display = 'none';
    document.getElementById('error-box').style.display = 'none';
    document.getElementById('file-input').value = '';
  });

  async function extractData() {
    if (!currentFile) return;
    const btn = document.getElementById('extract-btn');
    const spinner = document.getElementById('spinner');
    const btnText = document.getElementById('btn-text');

    btn.disabled = true;
    btnText.style.display = 'none';
    spinner.style.display = 'block';
    document.getElementById('error-box').style.display = 'none';

    try {
      const formData = new FormData();
      formData.append('image', currentFile);
      formData.append('document_type', selectedType);

      const res = await fetch('/extract', { method: 'POST', body: formData });
      const data = await res.json();

      if (!res.ok) throw new Error(data.error || 'Extraction failed');
      renderResult(data);
    } catch (err) {
      document.getElementById('error-box').style.display = 'block';
      document.getElementById('error-box').innerHTML = '❌ <strong>Error:</strong> ' + err.message;
    } finally {
      btn.disabled = false;
      btnText.style.display = 'block';
      spinner.style.display = 'none';
    }
  }

  const DOC_LABELS = {
    aadhaar: '🪪 Aadhaar Card',
    passport: '🛂 Passport',
    pan_card: '📄 PAN Card',
    driving_license: '🚗 Driving License',
    unknown: '📃 Document'
  };

  const SKIP_KEYS = ['document_type', 'meta'];

  function formatKey(k) {
    return k.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
  }

  function renderResult(data) {
    const docType = data.document_type || 'unknown';
    const meta = data.meta || {};
    const warnings = meta.warnings || [];

    let html = `<div class="result-header">
      <span class="doc-badge">${docType.replace('_',' ')}</span>
      <h3>${DOC_LABELS[docType] || 'Document'} — Extracted Data</h3>
    </div>
    <div class="fields-grid">`;

    for (const [k, v] of Object.entries(data)) {
      if (SKIP_KEYS.includes(k)) continue;
      if (Array.isArray(v)) {
        html += fieldHtml(k, v.length ? v.join(', ') : null);
      } else {
        html += fieldHtml(k, v);
      }
    }
    html += '</div>';

    if (warnings.length) {
      html += `<div class="warnings-box"><strong>⚠️ Warnings</strong>${warnings.map(w=>'• '+w).join('<br>')}</div>`;
    }

    html += `<div class="meta-bar">
      <span>Engine: <strong>${meta.engine || 'pytesseract'}</strong></span>
      <span>Format: <strong>${currentFile?.name?.split('.').pop()?.toUpperCase() || 'Unknown'}</strong></span>
      <span>Sensitive fields masked by default</span>
    </div>`;

    document.getElementById('result-card').innerHTML = html;
    document.getElementById('result-section').style.display = 'block';
    document.getElementById('result-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function fieldHtml(key, value) {
    const label = formatKey(key);
    const isMasked = typeof value === 'string' && value.includes('X');
    const isEmpty = value === null || value === undefined || value === '';
    const displayVal = isEmpty
      ? '<span class="field-value empty">Not detected</span>'
      : `<span class="field-value ${isMasked ? 'masked' : ''}">${value}</span>`;
    return `<div class="field"><div class="field-label">${label}</div>${displayVal}</div>`;
  }
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/extract", methods=["POST"])
def extract():
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400

    file = request.files["image"]
    doc_type = request.form.get("document_type", "auto")

    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        return jsonify({"error": f"Unsupported format: {suffix}. Use JPG, PNG, BMP, TIFF or WEBP."}), 400

    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        if doc_type == "auto":
            generic = extract_generic_ocr(tmp_path, lang="eng+hin")
            detected = generic.get("detected_document_type")
            if detected == "aadhaar":
                result = extract_aadhaar_fields(tmp_path)
            elif detected == "passport":
                result = extract_passport_fields(tmp_path)
            elif detected == "pan_card":
                result = extract_pan_fields(tmp_path)
            elif detected == "driving_license":
                result = extract_driving_license_fields(tmp_path)
            else:
                result = generic
        elif doc_type == "aadhaar":
            result = extract_aadhaar_fields(tmp_path)
        elif doc_type == "passport":
            result = extract_passport_fields(tmp_path)
        elif doc_type == "pan_card":
            result = extract_pan_fields(tmp_path)
        elif doc_type == "driving_license":
            result = extract_driving_license_fields(tmp_path)
        else:
            result = extract_generic_ocr(tmp_path)

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    print("\n🚀 Document OCR Web App")
    print("   Open in browser: http://localhost:5000\n")
    app.run(debug=False, port=5000)
