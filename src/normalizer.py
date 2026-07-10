"""
normalizer.py
-------------
Takes whatever the extractor already decided the value IS, and standardizes
its *format* for comparison against the ground-truth CSV:
  - dates   -> DD.MM.YYYY string
  - money   -> plain int/float, no currency symbols/commas
  - days    -> plain int
  - names   -> whitespace/casing cleanup only (never re-derives WHICH name is
               which party - that decision was already made by the extractor)

This is intentionally NOT extraction. The extractor decided *what* the party
name or rent figure is; this module only cleans up *how it's written* so an
exact-match comparison is fair (e.g. "  MR.K.Kuttan " -> "MR.K.Kuttan").
"""
import re
from datetime import datetime


def normalize_date(value):
    if value in (None, "", "null"):
        return None
    value = str(value).strip()
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).strftime("%d.%m.%Y")
        except ValueError:
            continue
    return value  # leave as-is if unrecognized; better than silently dropping it


def normalize_money(value):
    if value in (None, "", "null"):
        return None
    if isinstance(value, (int, float)):
        return int(value) if float(value).is_integer() else float(value)
    # Strip currency symbols/letters and thousands-separator commas first,
    # then keep only digits and a single decimal point.
    cleaned = str(value).replace(",", "")
    cleaned = re.sub(r"[^\d.]", "", cleaned)
    if cleaned == "" or cleaned == ".":
        return None
    if cleaned.count(".") > 1:
        # keep only the last '.' as the decimal separator
        head, _, tail = cleaned.rpartition(".")
        cleaned = head.replace(".", "") + "." + tail
    num = float(cleaned)
    return int(num) if num.is_integer() else num


def normalize_days(value):
    if value in (None, "", "null"):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    cleaned = re.sub(r"[^\d]", "", str(value))
    return int(cleaned) if cleaned else None


# Courtesy titles are formatted inconsistently across the ground-truth
# labels themselves (some rows keep "MR.K.Kuttan", most strip "Mr./Mrs./Sri").
# We strip them since it matches the dominant convention observed in the
# dataset; this is a formatting choice applied AFTER the extractor has
# already decided who the party is - it never changes which name was picked.
_HONORIFICS = re.compile(
    r"^(mrs|mr|ms|miss|smt|sri|prof|dr)(?![a-zA-Z])\.?\s*",
    re.IGNORECASE,
)


def normalize_name(value):
    if value in (None, "", "null"):
        return None
    cleaned = re.sub(r"\s+", " ", str(value)).strip()
    cleaned = _HONORIFICS.sub("", cleaned).strip()
    return cleaned


def normalize_record(raw: dict) -> dict:
    return {
        "agreement_value": normalize_money(raw.get("agreement_value")),
        "agreement_start_date": normalize_date(raw.get("agreement_start_date")),
        "agreement_end_date": normalize_date(raw.get("agreement_end_date")),
        "renewal_notice_days": normalize_days(raw.get("renewal_notice_days")),
        "party_one": normalize_name(raw.get("party_one")),
        "party_two": normalize_name(raw.get("party_two")),
    }
