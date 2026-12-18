#!/usr/bin/env python3
"""Add and list events in a local CSV calendar."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Tuple


def default_calendar() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME", ""))
    if not base.is_absolute():
        base = Path.home() / ".local" / "share"
    return base / "csv-calendar" / "calendar.csv"


CSV_FIELDS = ["date", "start_time", "end_time", "title", "notes"]


class CalendarError(Exception):
    """Custom exception for predictable calendar errors."""


def parse_date(value: str) -> str:
    """Validate date string (YYYY-MM-DD)."""
    try:
        if datetime.strptime(value, "%Y-%m-%d").date().isoformat() != value:
            raise ValueError
    except ValueError as exc:
        raise CalendarError(
            f"Invalid date '{value}'. Use YYYY-MM-DD."
        ) from exc
    return value


def parse_time(value: str) -> str:
    """Validate time string (HH:MM 24-hour)."""
    try:
        if datetime.strptime(value, "%H:%M").strftime("%H:%M") != value:
            raise ValueError
    except ValueError as exc:
        raise CalendarError(
            f"Invalid time '{value}'. Use HH:MM in 24-hour format."
        ) from exc
    return value


def read_events(path: Path) -> List[Tuple[str, str, str, str, str]]:
    """Return all calendar entries as tuples, skipping comment lines."""
    rows = []
    if not path.exists():
        return rows
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        for items in reader:
            if not items or items[0].lstrip().startswith("#"):
                continue
            if len(items) != len(CSV_FIELDS):
                raise CalendarError(f"Expected five fields at line {reader.line_num}.")
            if any(not c.isprintable() for item in items for c in item):
                raise CalendarError(f"Expected printable text at line {reader.line_num}.")
            rows.append(tuple(item.strip() for item in items))
    rows.sort(key=lambda row: row[:4])
    return rows


def add_event(path: Path, date: str, start: str, end: str, title: str, notes: str) -> None:
    """Append a record and set owner-only permissions on new files."""
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_RDWR, 0o600)
    with os.fdopen(fd, "a+", encoding="utf-8", newline="") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        if size == 0:
            handle.write("# " + ",".join(CSV_FIELDS) + "\n")
        else:
            handle.buffer.seek(-1, os.SEEK_END)
            terminated = handle.buffer.read(1) in (b"\r", b"\n")
            handle.seek(0, os.SEEK_END)
            if not terminated:
                handle.write("\n")
        csv.writer(handle).writerow([date, start, end, title, notes])


def cmd_add(args: argparse.Namespace) -> None:
    """Handle the 'add' sub-command."""
    date = parse_date(args.date)
    start = parse_time(args.start)
    end = parse_time(args.end)
    title = args.title.strip()
    notes = args.notes.strip() if args.notes else ""

    if start >= end:
        raise CalendarError("End must be later than start on the same day.")
    if any(not c.isprintable() for c in title + notes):
        raise CalendarError("Title and notes must be single lines of printable text.")
    if not title:
        raise CalendarError("Title cannot be empty.")

    add_event(args.file, date, start, end, title, notes)
    print(f"Added event on {date} {start}-{end}: {title}")


def cmd_list(args: argparse.Namespace) -> None:
    """Handle the 'list' sub-command."""
    events = read_events(args.file)
    if not events:
        print("No events recorded yet.")
        return

    width_map = [len(field) for field in CSV_FIELDS]
    for row in events:
        for idx, value in enumerate(row):
            width_map[idx] = max(width_map[idx], len(value))

    header = "  ".join(
        field.upper().ljust(width_map[idx]) for idx, field in enumerate(CSV_FIELDS)
    )
    print(header)
    print("-" * len(header))

    for row in events:
        line = "  ".join(
            value.ljust(width_map[idx]) for idx, value in enumerate(row)
        )
        print(line)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Add and list local calendar events."
    )
    parser.add_argument("--file", type=Path, default=default_calendar(), help="Path to a local CSV file")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser(
        "add", help="Add a new calendar entry"
    )
    add_parser.add_argument("--date", required=True, help="Event date (YYYY-MM-DD)")
    add_parser.add_argument("--start", required=True, help="Start time (HH:MM)")
    add_parser.add_argument("--end", required=True, help="End time (HH:MM)")
    add_parser.add_argument("--title", required=True, help="Short event title")
    add_parser.add_argument("--notes", default="", help="Optional notes")
    add_parser.set_defaults(func=cmd_add)

    list_parser = subparsers.add_parser(
        "list", help="List all calendar entries"
    )
    list_parser.set_defaults(func=cmd_list)

    return parser


def main(argv: List[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.file = args.file.expanduser()
    try:
        args.func(args)
    except (CalendarError, OSError, UnicodeError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
