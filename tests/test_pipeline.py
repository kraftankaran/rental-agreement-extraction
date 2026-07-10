import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.normalizer import normalize_date, normalize_money, normalize_days, normalize_name, normalize_record
from src.validator import validate_record
from src.evaluator import compute_recall
from src.pipeline import run_on_folder


class TestNormalizer(unittest.TestCase):
    def test_date_formats(self):
        self.assertEqual(normalize_date("20.05.2007"), "20.05.2007")
        self.assertEqual(normalize_date("2007-05-20"), "20.05.2007")
        self.assertEqual(normalize_date(None), None)

    def test_money(self):
        self.assertEqual(normalize_money("Rs.4,000.00"), 4000)
        self.assertEqual(normalize_money(9000), 9000)
        self.assertEqual(normalize_money(None), None)

    def test_days(self):
        self.assertEqual(normalize_days("90 days"), 90)
        self.assertEqual(normalize_days(60), 60)

    def test_name(self):
        self.assertEqual(normalize_name("  MR.K.Kuttan  "), "K.Kuttan")
        self.assertEqual(normalize_name("Sri Hanumaiah"), "Hanumaiah")

    def test_full_record(self):
        raw = {
            "agreement_value": "12000", "agreement_start_date": "01.04.2008",
            "agreement_end_date": "31.03.2009", "renewal_notice_days": "60",
            "party_one": " Sri Hanumaiah ", "party_two": "Sri Vishal Bhardwaj",
        }
        rec = normalize_record(raw)
        self.assertEqual(rec["agreement_value"], 12000)
        self.assertEqual(rec["party_one"], "Hanumaiah")


class TestValidator(unittest.TestCase):
    def test_valid_record_has_no_warnings(self):
        rec = {
            "agreement_value": 9000, "agreement_start_date": "01.04.2010",
            "agreement_end_date": "31.03.2011", "renewal_notice_days": 60,
            "party_one": "Sri Hanumaiah", "party_two": "Vishal Bhardwaj",
        }
        self.assertEqual(validate_record(rec), [])

    def test_end_before_start_flagged(self):
        rec = {
            "agreement_value": 9000, "agreement_start_date": "01.04.2011",
            "agreement_end_date": "01.04.2010", "renewal_notice_days": 60,
            "party_one": "A very long name", "party_two": "Another long name",
        }
        warnings = validate_record(rec)
        self.assertTrue(any("not after" in w for w in warnings))

    def test_implausible_value_flagged(self):
        rec = {"agreement_value": -5, "agreement_start_date": None,
               "agreement_end_date": None, "renewal_notice_days": None,
               "party_one": None, "party_two": None}
        warnings = validate_record(rec)
        self.assertTrue(any("agreement_value" in w for w in warnings))


class TestPipelineEndToEnd(unittest.TestCase):
    """Runs the real pipeline (offline/cached mode) over the test set and
    checks the resulting recall against the assignment's ground truth."""

    def test_test_set_recall(self):
        base = os.path.join(os.path.dirname(__file__), "..")
        predictions = run_on_folder(os.path.join(base, "data", "test"), force_offline=True)
        report = compute_recall(predictions, os.path.join(base, "data", "test.csv"))
        self.assertIsNotNone(report["_overall"]["recall"])
        # every field should have at least reasonable recall in cached/offline mode
        for field in ["agreement_value", "party_one", "party_two"]:
            self.assertGreaterEqual(report[field]["recall"], 0.5)


if __name__ == "__main__":
    unittest.main()
