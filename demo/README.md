# 🎬 Demo Scripts — Document OCR MCP Server

Ready-to-run demo scripts to showcase the OCR pipeline for each supported Indian identity document.

---

## 📁 Scripts

| Script | Purpose |
|---|---|
| `demo_pan_card.py` | Extract Name, Father's Name, DOB, PAN Number from a PAN Card |
| `demo_aadhaar.py` | Extract Name, DOB, Gender, Aadhaar Number, Address from an Aadhaar Card |
| `demo_passport.py` | Extract full bio-data + MRZ from a Passport |
| `demo_driving_license.py` | Extract Name, DL Number, Validity, Vehicle Classes from a Driving License |
| `demo_auto_detect.py` | Auto-detect document type and extract the right fields |
| `demo_batch.py` | Batch process an entire folder of documents and save a JSON report |
| `demo_all.py` | **Master runner** — run everything across your `samples/` folder |

---

## ▶️ Quick Start

All scripts are run from the **project root** (`d:\mcp\`):

```powershell
# PAN Card
python demo/demo_pan_card.py --image samples/pan.jpg

# Aadhaar
python demo/demo_aadhaar.py --image samples/aadhaar.jpg

# Passport
python demo/demo_passport.py --image samples/passport.jpg

# Driving License
python demo/demo_driving_license.py --image samples/dl.jpg

# Auto-detect any document
python demo/demo_auto_detect.py --image samples/unknown.jpg

# Batch process an entire folder
python demo/demo_batch.py --folder samples/ --output results.json

# Run everything at once (master demo)
python demo/demo_all.py --samples-dir samples/
```

---

## 🔧 Common Flags

All scripts support these flags:

| Flag | Description |
|---|---|
| `--image <path>` | Path to the document image (jpg/png/bmp/tiff) |
| `--show-full` | Disable PII masking — show full Aadhaar/PAN/DL numbers |
| `--raw` | Print raw JSON output instead of formatted table |

`demo_batch.py` and `demo_all.py` also support:

| Flag | Description |
|---|---|
| `--folder <path>` | Folder to batch-process (default: `samples/`) |
| `--output <file>` | JSON report output path (default: `batch_results.json`) |

---

## 📂 Recommended Sample Folder Layout

```
d:\mcp\samples\
    aadhaar.jpg
    aadhaar_back.jpg
    passport.png
    pan_card.jpg
    dl_front.jpg
    unknown_doc.jpg
```

> Place any document images in `samples/` and run `demo_all.py` for a full POC demo.

---

## 🔒 Privacy

- By default, all sensitive fields are **masked**:
  - Aadhaar → `XXXX XXXX 1234`
  - PAN → `AB*****4F`
  - Passport Number → partially masked
- Use `--show-full` to reveal the complete values.
- **100% local** — no data leaves your machine.
