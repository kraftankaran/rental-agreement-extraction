#!/usr/bin/env python3
"""
predict.py
----------
CLI entry point. Runs the extraction pipeline over data/train and data/test,
writes predictions CSVs, and computes per-field recall against the provided
ground-truth CSVs.

Usage:
    python predict.py                  # run on both train and test
    python predict.py --split test     # run on test only
    python predict.py --offline        # force cached/reference mode (no API calls)
"""
import argparse
import json
import os
import csv

import config
from src.pipeline import run_on_folder
from src.evaluator import compute_recall

CSV_COLUMNS = [
    "File Name", "Aggrement Value", "Aggrement Start Date", "Aggrement End Date",
    "Renewal Notice (Days)", "Party One", "Party Two",
]


def write_predictions_csv(predictions: dict, out_path: str):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for file_name, r in sorted(predictions.items()):
            writer.writerow([
                file_name, r["agreement_value"], r["agreement_start_date"],
                r["agreement_end_date"], r["renewal_notice_days"],
                r["party_one"], r["party_two"],
            ])


def write_recall_report(report: dict, out_path: str, title: str):
    lines = [f"# Recall Report - {title}", ""]
    lines.append("| Field | True | Expected | Recall |")
    lines.append("|---|---|---|---|")
    for field, s in report.items():
        if field.startswith("_"):
            continue
        recall_str = f"{s['recall']:.2%}" if s["recall"] is not None else "n/a"
        lines.append(f"| {field} | {s['true']} | {s['expected']} | {recall_str} |")
    overall = report["_overall"]
    overall_str = f"{overall['recall']:.2%}" if overall["recall"] is not None else "n/a"
    lines.append(f"| **OVERALL** | {overall['true']} | {overall['expected']} | **{overall_str}** |")

    lines.append("")
    lines.append("## Mismatches (for QA / debugging)")
    if report["_mismatches"]:
        lines.append("| File | Field | Ground Truth | Predicted |")
        lines.append("|---|---|---|---|")
        for m in report["_mismatches"]:
            lines.append(f"| {m['file_name']} | {m['field']} | {m['ground_truth']} | {m['predicted']} |")
    else:
        lines.append("None - all fields matched.")

    with open(out_path, "w") as f:
        f.write("\n".join(lines))


def run_split(split: str, offline: bool):
    folder = config.TRAIN_FOLDER if split == "train" else config.TEST_FOLDER
    csv_path = config.TRAIN_CSV if split == "train" else config.TEST_CSV

    predictions = run_on_folder(folder, model=config.MODEL_NAME, force_offline=offline)

    pred_csv_path = os.path.join(config.OUTPUT_FOLDER, f"predictions_{split}.csv")
    write_predictions_csv(predictions, pred_csv_path)
    print(f"Wrote predictions -> {pred_csv_path}")

    report = compute_recall(predictions, csv_path)
    report_path = os.path.join(config.OUTPUT_FOLDER, f"recall_report_{split}.md")
    write_recall_report(report, report_path, title=split)
    print(f"Wrote recall report -> {report_path}")

    overall = report["_overall"]["recall"]
    print(f"[{split}] Overall recall: {overall:.2%}" if overall is not None else f"[{split}] Overall recall: n/a")

    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["train", "test", "both"], default="both")
    parser.add_argument("--offline", action="store_true", help="Force cached/reference responses, no API calls")
    args = parser.parse_args()

    offline = args.offline or config.FORCE_OFFLINE
    splits = ["train", "test"] if args.split == "both" else [args.split]

    all_reports = {}
    for split in splits:
        all_reports[split] = run_split(split, offline)

    with open(os.path.join(config.OUTPUT_FOLDER, "recall_summary.json"), "w") as f:
        json.dump(
            {s: {k: v for k, v in r.items() if k != "_mismatches"} for s, r in all_reports.items()},
            f, indent=2,
        )


if __name__ == "__main__":
    main()
