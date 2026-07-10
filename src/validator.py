"""
validator.py
------------
Sanity-checks the AI's output. This is NOT extraction and NOT normalization -
it never changes what the value IS, it only flags when a value looks
implausible so it can be surfaced in logs/QA rather than silently trusted.

Example: the model isn't supposed to ever return a person's name as a rent
value, or a renewal-notice figure that's negative - if it does, something
went wrong upstream and a human should be able to see that in the log.
"""
from datetime import datetime

MIN_YEAR, MAX_YEAR = 1990, 2035


def validate_record(record: dict) -> list:
    """Returns a list of human-readable warning strings (empty if all clear)."""
    warnings = []

    value = record.get("agreement_value")
    if value is not None and (not isinstance(value, (int, float)) or value <= 0 or value > 10_000_000):
        warnings.append(f"agreement_value looks implausible: {value!r}")

    for field in ("agreement_start_date", "agreement_end_date"):
        d = record.get(field)
        if d:
            try:
                dt = datetime.strptime(d, "%d.%m.%Y")
                if not (MIN_YEAR <= dt.year <= MAX_YEAR):
                    warnings.append(f"{field} year out of plausible range: {d}")
            except ValueError:
                warnings.append(f"{field} is not in DD.MM.YYYY format: {d}")

    start, end = record.get("agreement_start_date"), record.get("agreement_end_date")
    if start and end:
        try:
            if datetime.strptime(end, "%d.%m.%Y") <= datetime.strptime(start, "%d.%m.%Y"):
                warnings.append(f"agreement_end_date ({end}) is not after agreement_start_date ({start})")
        except ValueError:
            pass

    days = record.get("renewal_notice_days")
    if days is not None and (not isinstance(days, (int, float)) or days < 0 or days > 365):
        warnings.append(f"renewal_notice_days looks implausible: {days!r}")

    for field in ("party_one", "party_two"):
        name = record.get(field)
        if name is not None and len(name) < 2:
            warnings.append(f"{field} looks too short to be a real name: {name!r}")

    return warnings
