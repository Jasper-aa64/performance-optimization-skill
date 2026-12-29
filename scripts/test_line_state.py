"""Tests for the continuous-line state helper. Run: python -B -m unittest discover -s <skill-root>/scripts -v."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("line_state.py")
sys.path.insert(0, str(SCRIPT.parent))

import line_state  # noqa: E402


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)


class StateTests(TempDirCase):
    def test_update_merges_and_unsets(self):
        line_state.update_state(self.dir, {"landed": "abc", "stage": "screen"})
        line_state.update_state(self.dir, {"stage": "confirm"}, ["landed"])
        self.assertEqual(line_state.read_state(self.dir), {"stage": "confirm"})
        self.assertEqual([path.name for path in self.dir.iterdir()], ["state.json"])

    def test_invalid_update_preserves_previous_state(self):
        line_state.write_state(self.dir, {"stage": "screen"})
        with self.assertRaises(ValueError):
            line_state.update_state(self.dir, {"estimate": float("nan")})
        self.assertEqual(line_state.read_state(self.dir), {"stage": "screen"})

    def test_large_state_round_trips_and_can_be_updated(self):
        state = {"notes": "中" * (line_state.STATE_LIMIT + 1)}
        line_state.write_state(self.dir, state)
        line_state.update_state(self.dir, {"stage": "confirm"})
        self.assertEqual(line_state.read_state(self.dir), {**state, "stage": "confirm"})

    def test_missing_or_broken_state_is_an_error(self):
        with self.assertRaises(OSError):
            line_state.read_state(self.dir)
        (self.dir / "state.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(ValueError):
            line_state.update_state(self.dir, {"stage": "screen"})


class LedgerTests(TempDirCase):
    def test_append_never_rewrites_earlier_bytes(self):
        line_state.append_event(self.dir, {"kind": "candidate", "id": "c01"})
        before = (self.dir / "ledger.jsonl").read_bytes()
        line_state.append_event(self.dir, {"kind": "candidate", "id": "c02"})
        after = (self.dir / "ledger.jsonl").read_bytes()
        self.assertTrue(after.startswith(before))
        events, unreadable = line_state.read_events(self.dir)
        self.assertEqual([event["id"] for event in events], ["c01", "c02"])
        self.assertEqual(unreadable, 0)
        self.assertIn("ts", events[0])

    def test_empty_record_and_nan_are_refused(self):
        for event in ({}, {"mean": float("nan")}):
            with self.assertRaises(ValueError):
                line_state.append_event(self.dir, event)
        self.assertFalse((self.dir / "ledger.jsonl").exists())

    def test_torn_line_is_isolated_and_reported(self):
        line_state.append_event(self.dir, {"id": "c01"})
        with (self.dir / "ledger.jsonl").open("ab") as handle:
            handle.write('{"id": "c02", "note": "中'.encode("utf-8")[:-1])
        line_state.append_event(self.dir, {"id": "c03"})
        events, unreadable = line_state.read_events(self.dir)
        self.assertEqual([event["id"] for event in events], ["c01", "c03"])
        self.assertEqual(unreadable, 1)
        self.assertIn("1 unreadable", line_state.find_lines(self.dir, ["c0"])[0])

    def test_find_combines_field_and_text_terms(self):
        line_state.append_event(self.dir, {"id": "c01", "verdict": "FAIL", "idea": "Prefetch slots"})
        line_state.append_event(self.dir, {"id": "c02", "verdict": "PASS", "idea": "prefetch tail"})
        line_state.append_event(self.dir, {"id": "c03", "landed": True, "note": "not a FAIL"})
        self.assertEqual(len(line_state.find_lines(self.dir, ["prefetch"])), 2)
        found = line_state.find_lines(self.dir, ["verdict=fail", "prefetch"])
        self.assertEqual([json.loads(line)["id"] for line in found], ["c01"])
        self.assertEqual(len(line_state.find_lines(self.dir, ["landed=true"])), 1)
        self.assertEqual(line_state.find_lines(self.dir, ["missing=1"]), [])

    def test_default_find_summarizes_in_ten_lines(self):
        for index in range(10):
            line_state.append_event(self.dir, {"id": f"c{index:02d}"})
        self.assertEqual(len(line_state.find_lines(self.dir, ["id"])), 10)
        line_state.append_event(self.dir, {"id": "c10", "note": "x" * 5000})
        with (self.dir / "ledger.jsonl").open("ab") as handle:
            handle.write(b"torn\n")
        lines = line_state.find_lines(self.dir, ["id"])
        self.assertEqual(len(lines), 10)
        self.assertIn("3 older matches", lines[1])
        self.assertIn('"c10"', lines[-1])
        self.assertTrue(all(len(line) <= line_state.FIND_WIDTH for line in lines))


class SummaryTests(unittest.TestCase):
    def test_pass_is_one_capped_line(self):
        text = line_state.format_summary("PASS", "unit", "42 tests\n" + "y" * 900, "runs/unit.log")
        self.assertNotIn("\n", text)
        self.assertEqual(len(text), line_state.PASS_LIMIT)
        self.assertTrue(text.startswith("PASS unit log=runs/unit.log 42 tests"))

    def test_fail_starts_at_first_error_and_keeps_log_path(self):
        output = "\n".join(["cc a.c"] * 500 + ["0 errors so far", "a.c:3: error: boom"] + ["next"] * 5000)
        text = line_state.format_summary("FAIL", "build", output, "runs/build.log")
        lines = text.splitlines()
        self.assertEqual(lines[:2], ["FAIL build log=runs/build.log", "a.c:3: error: boom"])
        self.assertLessEqual(len(text), line_state.FAIL_LIMIT)

    def test_sanitizer_report_is_an_error_line(self):
        self.assertEqual(
            line_state.first_error("start\n==1==ERROR: AddressSanitizer: heap-use-after-free\n#0 f"),
            "==1==ERROR: AddressSanitizer: heap-use-after-free\n#0 f",
        )

    def test_unrecognized_output_falls_back_to_the_tail(self):
        output = "\n".join(str(number) for number in range(100))
        self.assertEqual(line_state.first_error(output).splitlines()[0], "80")

    def test_unknown_verdict_and_missing_log_are_refused(self):
        with self.assertRaises(ValueError):
            line_state.format_summary("OK", "unit")
        for verdict in ("FAIL", "INFRA"):
            with self.assertRaises(ValueError):
                line_state.format_summary(verdict, "unit", "error")


class CommandLineTests(TempDirCase):
    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--dir", str(self.dir), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_set_keeps_hashes_as_text_and_parses_json_fields(self):
        result = self.run_cli("set", "landed=12e4567", "misses:=2", "next=筛选 c07")
        self.assertEqual(result.returncode, 0, result.stderr)
        shown = self.run_cli("show")
        self.assertEqual(
            json.loads(shown.stdout), {"landed": "12e4567", "misses": 2, "next": "筛选 c07"}
        )

    def test_append_then_find(self):
        self.assertEqual(self.run_cli("append", "id=c01", "card=none").returncode, 0)
        self.assertIn('"c01"', self.run_cli("find", "card=none").stdout)
        self.assertEqual(self.run_cli("find", "card=other").stdout.strip(), "no match")

    def test_find_limit_returns_full_records_in_order(self):
        for index in range(12):
            line_state.append_event(self.dir, {"id": index, "notes": "x" * 500})
        for limit, expected in ((0, range(12)), (1, [11]), (3, [9, 10, 11])):
            result = self.run_cli("find", "--limit", str(limit), "notes")
            self.assertEqual(result.returncode, 0, result.stderr)
            records = [json.loads(line) for line in result.stdout.splitlines()]
            self.assertEqual([row["id"] for row in records], list(expected))
            self.assertEqual(records[-1]["notes"], "x" * 500)
        self.assertEqual(self.run_cli("find", "notes", "--limit", "-1").returncode, 2)

    def test_summary_exit_codes_and_log_reading(self):
        log = self.dir / "build.log"
        log.write_text("cc a.c\na.c:3: error: boom\n", encoding="utf-8")
        self.assertEqual(self.run_cli("summary", "PASS", "unit", "42 tests").returncode, 0)
        failed = self.run_cli("summary", "FAIL", "build", "--log", str(log))
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stdout.splitlines()[1], "a.c:3: error: boom")
        self.assertEqual(self.run_cli("summary", "INFRA", "build", "--log", str(log)).returncode, 2)

    def test_missing_files_and_bad_fields_are_infra(self):
        for arguments in (("show",), ("find", "x"), ("set", "novalue"), ("set", "n:=oops")):
            result = self.run_cli(*arguments)
            self.assertEqual(result.returncode, 2, arguments)
            self.assertTrue(result.stderr.startswith("INFRA line_state:"), result.stderr)


if __name__ == "__main__":
    unittest.main()
