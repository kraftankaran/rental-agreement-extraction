#!/usr/bin/env python3
"""
Optional REST API (bonus requirement from the assignment).

POST /extract   - multipart/form-data with a single file field named "file"
                   (.docx, .png, .jpg, .jpeg). Returns the extracted +
                   normalized + validated metadata as JSON.

Run:
    export ANTHROPIC_API_KEY=sk-...   # optional; falls back to cached mode
    python api/app.py
    curl -F "file=@data/test/24158401-Rental-Agreement.png" http://localhost:8000/extract
"""
import os
import sys
import tempfile

from flask import Flask, request, jsonify

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.readers import read_document, _clean_file_name
from src.extractor import extract
from src.normalizer import normalize_record
from src.validator import validate_record
import config

app = Flask(__name__)
ALLOWED_EXT = {".docx", ".png", ".jpg", ".jpeg"}


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/extract", methods=["POST"])
def extract_endpoint():
    if "file" not in request.files:
        return jsonify({"error": "No file provided. Use form field name 'file'."}), 400

    f = request.files["file"]
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify({"error": f"Unsupported file type: {ext}"}), 400

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        f.save(tmp.name)
        tmp_path = tmp.name

    try:
        document = read_document(tmp_path)
        # Restore the original filename so offline cache lookups succeed
        document.file_name = _clean_file_name(f.filename)
        
        raw = extract(document, model=config.MODEL_NAME, force_offline=config.FORCE_OFFLINE)
        mode = raw.pop("_mode", "unknown")
        record = normalize_record(raw)
        warnings = validate_record(record)
        record["_mode"] = mode
        record["_warnings"] = warnings
        return jsonify(record)
    finally:
        os.remove(tmp_path)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
