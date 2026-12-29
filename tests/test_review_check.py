"""Exercise the public command in isolated processes using synthetic examples."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, "-I", "-B", str(ROOT / "scripts" / "review_check.py")]
KEY = "demo/notes#18"
FIRST = f"{KEY} orca:ctx_a rev-a reported"
SECOND = f"{KEY} external:run_b rev-b reported"


class ReviewCheck(unittest.TestCase):
    def check(self, code, reason, *rows, head="rev-c", limit=2, complete=True):
        cmd = [*CLI, KEY, head, "--limit", str(limit)]
        if complete:
            cmd.append("--complete")
        proc = subprocess.run(cmd, input="\n".join(rows), text=True, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIn(reason, data["reasons"])
        return data

    def test_new_revision_keeps_history_and_caps_cross_source(self):
        data = self.check(1, "limit", FIRST, SECOND)
        self.assertEqual(data["started"], 2)
        self.assertEqual(data["reported_at_head"], 0)

    def test_repeat_receipt_and_changed_head(self):
        data = self.check(0, "room", FIRST, FIRST)
        self.assertEqual(data["started"], 1)
        self.assertEqual(data["reported_at_head"], 0)
        data = self.check(1, "already_reviewed", FIRST, head="rev-a")
        self.assertEqual(data["reported_at_head"], 1)

    def test_project_limit_is_explicit(self):
        self.check(0, "room", FIRST, SECOND, limit=3)
        self.check(1, "limit", FIRST, SECOND, f"{KEY} gh:37 rev-c reported", limit=3)

    def test_in_flight_is_not_a_report(self):
        data = self.check(1, "active", f"{KEY} orca:a rev-c active")
        self.assertEqual((data["started"], data["reported_at_head"]), (1, 0))

    def test_uncertain_stops_retry_but_does_not_count(self):
        data = self.check(2, "unknown", FIRST, f"{KEY} req:a rev-b unknown")
        self.assertEqual(data["started"], 1)
        data = self.check(0, "room", FIRST, f"{KEY} req:a rev-b not_started")
        self.assertEqual(data["started"], 1)

    def test_failed_after_start_has_no_result(self):
        data = self.check(1, "limit", FIRST, f"{KEY} external:b rev-c failed")
        self.assertEqual((data["started"], data["reported_at_head"]), (2, 0))

    def test_empty_incomplete_or_invalid_is_never_clear(self):
        self.check(2, "empty")
        self.check(2, "incomplete", FIRST, complete=False)
        for row in (" ", "{}", "garbage", f"{KEY} req:a rev-b success", f"{KEY} - rev-b reported"):
            with self.subTest(row=row):
                self.check(2, "invalid", FIRST, row)

    def test_cross_project_or_conflicting_snapshot(self):
        self.check(2, "wrong_change", FIRST, SECOND.replace("demo/notes", "org/other"))
        for row in (FIRST.replace("reported", "active"), FIRST.replace("rev-a", "rev-b")):
            self.check(2, "conflict", FIRST, row)

    def test_history_without_counting_failed_launch(self):
        data = self.check(0, "room", f"{KEY} req:123 rev-a not_started")
        self.assertEqual(data["started"], 0)

    def test_active_and_unknown_take_precedence_over_remaining_budget(self):
        data = self.check(2, "unknown", FIRST, f"{KEY} orca:b rev-b active",
                          f"{KEY} req:c rev-c unknown", limit=3)
        self.assertIn("active", data["reasons"])
        self.assertEqual(data["started"], 2)

    def test_invalid_arguments_cannot_approve(self):
        for args in ((KEY, "rev-b"), (KEY, "rev-b", "--limit", "0"),
                     ("unknown", "rev-b", "--limit", "2"), (KEY, "-", "--limit", "2")):
            with self.subTest(args=args):
                proc = subprocess.run([*CLI, *args, "--complete"], input=FIRST, text=True,
                                      capture_output=True, timeout=15)
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn("room", proc.stdout)

    def test_documented_examples(self):
        cases = [("room", 0, "room"), ("limit", 1, "limit"), ("uncertain", 2, "unknown")]
        for name, expected, reason in cases:
            with self.subTest(example=name):
                result = subprocess.run(
                    [*CLI, KEY, "rev-c", "--limit", "2", "--complete",
                     "--input", f"examples/{name}.txt"],
                    cwd=ROOT, text=True, capture_output=True, timeout=15,
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertEqual(json.loads(result.stdout)["reasons"], [reason])

    def test_input_error_is_not_permission(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "history.txt"
            cmd = [*CLI, KEY, "rev-c", "--limit", "2", "--complete", "--input", str(path)]
            for content in (None, b"\xff", b""):
                with self.subTest(content=content):
                    if content is not None:
                        path.write_bytes(content)
                    proc = subprocess.run(cmd, capture_output=True, timeout=15)
                    self.assertEqual(proc.returncode, 2)
                    self.assertNotIn(b"Traceback", proc.stderr)
                    self.assertNotIn(b"room", proc.stdout)
            path.write_bytes(b"\xef\xbb\xbf" + FIRST.encode() + b"\r\n")
            before = path.read_bytes()
            proc = subprocess.run(cmd, capture_output=True, timeout=15)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)

    def test_ambiguous_records_do_not_depend_on_input_order(self):
        conflict = FIRST.replace("reported", "active")
        left = self.check(2, "conflict", FIRST, conflict, head="rev-a")
        right = self.check(2, "conflict", conflict, FIRST, head="rev-a")
        self.assertEqual(left, right)

    def test_cli_never_echoes_private_record_contents(self):
        result = subprocess.run([*CLI, KEY, "rev-c", "--limit", "2", "--complete"],
                                input="something-private do not echo this", text=True,
                                capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("something-private", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
