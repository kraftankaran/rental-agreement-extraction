"""
evaluator.py
------------
Implements the assignment's exact evaluation criteria:

    Recall (per field) = (# exact matches) / (# expected values in ground truth)

A row missing from predictions, or predicted as null while ground truth has
a value, counts as a miss. Ground-truth cells that are themselves blank are
excluded from the denominator for that field (nothing was "expected").
"""
import pandas as pd
from .normalizer import normalize_record

GT_COLUMN_MAP = {
    "agreement_value": "Aggrement Value",
    "agreement_start_date": "Aggrement Start Date",
    "agreement_end_date": "Aggrement End Date",
    "renewal_notice_days": "Renewal Notice (Days)",
    "party_one": "Party One",
    "party_two": "Party Two",
}


def _normalize_gt_row(row) -> dict:
    raw = {
        "agreement_value": row.get(GT_COLUMN_MAP["agreement_value"]),
        "agreement_start_date": row.get(GT_COLUMN_MAP["agreement_start_date"]),
        "agreement_end_date": row.get(GT_COLUMN_MAP["agreement_end_date"]),
        "renewal_notice_days": row.get(GT_COLUMN_MAP["renewal_notice_days"]),
        "party_one": row.get(GT_COLUMN_MAP["party_one"]),
        "party_two": row.get(GT_COLUMN_MAP["party_two"]),
    }
    # pandas turns blank CSV cells into NaN
    for k, v in raw.items():
        if isinstance(v, float) and pd.isna(v):
            raw[k] = None
    return normalize_record(raw)


def compute_recall(predictions: dict, ground_truth_csv: str) -> dict:
    """
    predictions: {file_name: normalized_record_dict}
    ground_truth_csv: path to train.csv or test.csv

    Returns {field: {"true": int, "expected": int, "recall": float}} plus
    an "_overall" key, and a "_mismatches" list for QA/debugging.
    """
    gt_df = pd.read_csv(ground_truth_csv)

    fields = list(GT_COLUMN_MAP.keys())
    stats = {f: {"true": 0, "expected": 0} for f in fields}
    mismatches = []

    for _, row in gt_df.iterrows():
        file_name = str(row["File Name"]).strip()
        gt_record = _normalize_gt_row(row)
        pred_record = predictions.get(file_name)

        for field in fields:
            gt_value = gt_record[field]
            if gt_value in (None, ""):
                continue  # nothing expected for this field on this document
            stats[field]["expected"] += 1

            pred_value = pred_record.get(field) if pred_record else None
            if pred_value is not None and str(pred_value).strip().lower() == str(gt_value).strip().lower():
                stats[field]["true"] += 1
            else:
                mismatches.append({
                    "file_name": file_name, "field": field,
                    "ground_truth": gt_value, "predicted": pred_value,
                })

    report = {}
    total_true, total_expected = 0, 0
    for field, s in stats.items():
        recall = (s["true"] / s["expected"]) if s["expected"] else None
        report[field] = {"true": s["true"], "expected": s["expected"], "recall": recall}
        total_true += s["true"]
        total_expected += s["expected"]

    report["_overall"] = {
        "true": total_true, "expected": total_expected,
        "recall": (total_true / total_expected) if total_expected else None,
    }
    report["_mismatches"] = mismatches
    return report
