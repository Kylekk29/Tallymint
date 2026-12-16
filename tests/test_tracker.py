import unittest
import io
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

import validate_tracker as validator
import task_queue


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

    def test_owner_ci_waiver_allows_local_verification_without_fake_ci(self):
        original = next(line for line in self.tracker.splitlines() if line.startswith("| J02 |"))
        fields = self.rows["J02"].copy()
        fields[9:14] = ["test.cjs + targeted WSGI", "local PASS (all targeted tests)", "123abcd", validator.OWNER_CI_WAIVER + "; local tests PASS", "Owner waived exact-head CI; local evidence recorded"]
        fields[14] = "VERIFIED"
        updated = self.tracker.replace(original, "| " + " | ".join(fields) + " |", 1)
        rows, errors = validator.tracker_rows(updated, self.plan)
        self.assertEqual(errors, [])
        self.assertEqual(rows["J02"][-1], "VERIFIED")
        with patch.object(validator, "action_run", side_effect=AssertionError("waived rows must not query CI")):
            self.assertEqual(validator.verify_actions({"J02": rows["J02"]}), [])
        fields[12] = "—"
        updated = self.tracker.replace(original, "| " + " | ".join(fields) + " |", 1)
        _, errors = validator.tracker_rows(updated, self.plan)
        self.assertIn("J02: missing successful CI evidence and commit SHA", errors)


    def test_task_queue_limits_and_filters_without_writing_tracker(self):
        output = io.StringIO()
        with patch("sys.argv", ["task_queue.py", "--group", "original", "--priority", "P0", "--limit", "3"]), redirect_stdout(output):
            task_queue.main()
        selected = [line.split(" | ")[0] for line in output.getvalue().splitlines()
                    if " | P0 | " in line]
        eligible = [task_id for task_id, item in self.plan.items()
                    if item == (3, "P0") and self.rows[task_id][-1] not in {"VERIFIED", "DEFERRED P3", "BLOCKED"}]
        self.assertEqual(len(selected), min(3, len(eligible)))
        for task_id in selected:
            self.assertEqual(self.plan[task_id], (3, "P0"))
            self.assertNotIn(self.rows[task_id][-1], {"VERIFIED", "DEFERRED P3", "BLOCKED"})
        self.assertEqual(validator.TRACKER.read_text(encoding="utf-8"), self.tracker)

    def test_task_queue_explicit_ids_include_verified_and_deferred(self):
        output = io.StringIO()
        with patch("sys.argv", ["task_queue.py", "--ids", "J02", "E22"]), redirect_stdout(output):
            task_queue.main()
        self.assertIn("Task ID: J02", output.getvalue())
        self.assertIn("Task ID: E22", output.getvalue())
        self.assertIn("Acceptance status: DEFERRED P3", output.getvalue())

    def test_task_queue_rejects_unknown_id(self):
        with patch("sys.argv", ["task_queue.py", "--ids", "ZZ-99"]), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            task_queue.main()
        self.assertEqual(error.exception.code, 2)
