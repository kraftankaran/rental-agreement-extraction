"""
pipeline.py
-----------
The only module that knows about every other module. Reader doesn't know
Extractor exists; Extractor doesn't know Evaluator exists. Pipeline wires
them together in one direction: read -> extract -> normalize -> validate.
"""
import os
import logging
from .readers import read_folder
from .extractor import extract, FIELDS
from .normalizer import normalize_record
from .validator import validate_record

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
log = logging.getLogger("pipeline")


def run_on_folder(folder: str, model: str = "claude-sonnet-4-6", force_offline: bool = False) -> dict:
    """
    Reads every document in `folder`, extracts + normalizes + validates it.
    Returns {file_name: normalized_record}.
    """
    documents = read_folder(folder)
    log.info(f"Read {len(documents)} documents from {folder}")

    predictions = {}
    for doc in documents:
        log.info(f"Processing {doc.file_name} ({doc.file_type}, ocr_conf={doc.ocr_confidence})")
        raw = extract(doc, model=model, force_offline=force_offline)
        mode = raw.pop("_mode", "unknown")
        record = normalize_record(raw)

        warnings = validate_record(record)
        for w in warnings:
            log.warning(f"{doc.file_name}: {w}")

        record["_mode"] = mode
        predictions[doc.file_name] = record

    return predictions
