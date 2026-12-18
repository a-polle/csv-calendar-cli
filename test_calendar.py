import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("calendar-cli.py")


class Calendar(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.file = self.base / "csv-calendar/calendar.csv"

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                                env=dict(os.environ, XDG_DATA_HOME=str(self.base)))
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result.stdout if success else result.stderr

    def add(self, date, title, *extra):
        self.cli(*extra, "add", "--date", date, "--start", "09:00", "--end", "09:30",
                 "--title", title, "--notes", 'Hall "A", north')

    def test_empty(self):
        self.assertIn("No events", self.cli("list"))
        self.assertFalse(self.file.exists())

    def test_sort_quote_and_permissions(self):
        self.add("2028-03-01", "Closing")
        self.add("2028-02-29", "Opening, 京都")
        self.assertEqual(self.file.stat().st_mode & 0o777, 0o600)
        with self.file.open(encoding="utf-8", newline="") as handle:
            self.assertEqual(list(csv.reader(handle))[-1][-2:], ["Opening, 京都", 'Hall "A", north'])
        output = self.cli("list")
        self.assertLess(output.index("Opening"), output.index("Closing"))

    def test_missing_final_newline(self):
        target = self.base / "other.csv"
        target.write_text("# local calendar", encoding="utf-8")
        self.add("2027-02-22", "Matinee", "--file", target)
        self.assertIn("Matinee", self.cli("--file", target, "list"))
        self.assertFalse(self.file.exists())

    def test_malformed_file(self):
        bad = self.base / "bad.csv"
        bad.write_text("broken,row")
        self.assertIn("line 1", self.cli("--file", bad, "list", success=False))

    def test_invalid_event_is_never_written(self):
        for key, bad in [("--date", "2027-02-29"), ("--start", "8:00"),
                         ("--end", "07:00"), ("--title", " ")]:
            args = {"--date": "2028-02-29", "--start": "09:00", "--end": "09:30", "--title": "Test"}
            args[key] = bad
            self.cli("add", *(item for pair in args.items() for item in pair), success=False)
        self.assertFalse(self.file.exists())
