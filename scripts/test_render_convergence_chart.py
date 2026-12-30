"""Fixture tests for the convergence chart renderer. Run: python -B -m unittest discover -s <skill-root>/scripts -v."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("render_convergence_chart.py")

ROWS = [
    ("iter", "runtime_s", "label", "status", "series"),
    ("0", "72", "baseline", "PASS", "main"),
    ("1", "66", "reuse buffer", "PASS", "main"),
    ("2", "61", "failed candidate", "FAIL", "main"),
    ("3", "60", "cache result", "PASS", "study"),
]


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.tsv = self.dir / "points.tsv"
        self.tsv.write_text("\n".join("\t".join(row) for row in ROWS) + "\n", encoding="utf-8")

    def render(self, *extra):
        out = self.dir / "chart.svg"
        result = subprocess.run(
            [
                sys.executable, "-B", str(SCRIPT),
                "--input", str(self.tsv), "--output", str(out),
                "--y-column", "runtime_s", "--label-column", "label",
                "--title", "Landed safe optimizations: 2", "--subtitle", "72s -> 60s",
                "--y-title", "Runtime (s)", "--unit", "s", *extra,
            ],
            capture_output=True,
            text=True,
        )
        return result, out

    def test_one_point_per_row(self):
        result, out = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = out.read_text(encoding="utf-8")
        self.assertEqual(svg.count("<circle"), 4)
        self.assertIn("Landed safe optimizations: 2", svg)
        self.assertIn(">72s<", svg)

    def test_safe_only_drops_unsafe_rows(self):
        self.tsv.write_text(
            "iter\truntime_s\tlabel\tstatus\tlost\tunknown_pushes\n"
            "0\t72\tbaseline\tPASS\t0\t0\n1\t66\tfirst\tPASS\t1\t0\n"
            "2\t61\tsecond\tPASS\t0\t1\n3\t60\tthird\tFAIL\t0\t0\n",
            encoding="utf-8",
        )
        result, out = self.render("--safe-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = out.read_text(encoding="utf-8")
        self.assertEqual(svg.count("<circle"), 1)
        self.assertIn("baseline", svg)

    def test_generic_filters_intersect(self):
        result, out = self.render("--filter", "series=main", "--filter", "status=PASS")
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = out.read_text(encoding="utf-8")
        self.assertEqual(svg.count("<circle"), 2)
        self.assertIn("reuse buffer", svg)
        self.assertNotIn("failed candidate", svg)

    def test_defaults_make_no_claim(self):
        result, out = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = out.read_text(encoding="utf-8")
        self.assertIn(">Iteration<", svg)
        self.assertNotIn("passed", svg)
        self.assertNotIn("#9aa7b8", svg)

    def test_metadata_is_explicit_and_escaped(self):
        result, out = self.render("--x-title", "Step", "--footer", "A & B")
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = out.read_text(encoding="utf-8")
        self.assertIn(">Step<", svg)
        self.assertIn(">A &amp; B<", svg)

    def test_missing_column_does_not_match_empty_filter(self):
        result, out = self.render("--filter", "missing=")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(out.exists())

    def test_no_rows_fails_without_output(self):
        result, out = self.render("--filter", "status=NONE")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(out.exists())

    def test_custom_height(self):
        result, out = self.render("--height", "700")
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = out.read_text(encoding="utf-8")
        self.assertIn('viewBox="0 0 1040 700"', svg)


if __name__ == "__main__":
    unittest.main()
