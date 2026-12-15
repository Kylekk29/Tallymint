import unittest
from unittest.mock import patch

import validate_tracker as validator


class TrackerValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = validator.master_tasks(validator.PLAN.read_text(encoding="utf-8"))
        cls.tracker = validator.TRACKER.read_text(encoding="utf-8")
        cls.rows, errors = validator.tracker_rows(cls.tracker, cls.plan)
        if errors:
            raise AssertionError(errors)

    def test_checked_in_tracker_matches_master_plan_and_summary(self):
        self.assertEqual(len(self.rows), 488)
        self.assertEqual(validator.SUMMARY.search(self.tracker)[0], validator.summary_text(self.plan, self.rows))

    def test_tracker_reports_missing_duplicate_and_unverified_evidence(self):
        first = next(line for line in self.tracker.splitlines() if line.startswith("| A01 |"))
        verified_line = next(line for line in self.tracker.splitlines() if line.startswith("| J02 |"))
        invalid = self.tracker.replace(first, "\n".join((first, first)), 1)
        invalid = invalid.replace("| A02 |", "| A99 |", 1).replace("| A03 | P1 |", "| A03 | P0 |", 1)
        fields = self.rows["J02"].copy()
        fields[9:13] = ["未執行", "未執行", "not-a-commit", "—"]
        invalid = invalid.replace(verified_line, "| " + " | ".join(fields) + " |", 1)
        _, errors = validator.tracker_rows(invalid, self.plan)
        self.assertIn("Missing tracker IDs: A02", errors)
        self.assertIn("Duplicate tracker ID A01", errors)
        self.assertIn("Unexpected tracker ID A99", errors)
        self.assertIn("A03: expected priority P1, found P0", errors)
        self.assertIn("J02: missing executed test evidence", errors)
        self.assertIn("J02: invalid commit SHA field", errors)
        self.assertIn("J02: missing successful CI evidence and commit SHA", errors)

    def test_actions_must_both_succeed_at_the_cited_commit(self):
        row = self.rows["J02"].copy()
        row[11:13] = ["123abcf", "CI 123456 + Security 234567 success"]
        app_run = {"headSha": row[11], "status": "completed", "conclusion": "success",
                   "workflowName": "Tallymint CI"}
        security_run = {**app_run, "workflowName": "Static Security Checks"}
        with patch.object(validator, "action_run", side_effect=[app_run, security_run]):
            self.assertEqual(validator.verify_actions({"J02": row}), [])
        with patch.object(validator, "action_run", side_effect=[app_run, {**security_run, "headSha": "deadbee"}]):
            errors = validator.verify_actions({"J02": row})
        self.assertIn("J02: run 234567 has mismatched head SHA deadbee", errors)
        self.assertIn("J02: no commit with successful CI and security workflows", errors)
