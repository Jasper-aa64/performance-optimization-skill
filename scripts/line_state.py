#!/usr/bin/env python3
"""Persist and inspect continuous-line recovery state and evidence.

A reference helper for a project's runner, standard library only. It manages two
files in the line's directory, described in ``references/continuous-line.md``:

``state.json``    where the line is now; rewritten atomically
``ledger.jsonl``  everything that happened; one JSON object per line, append-only

It also formats the runner's PASS / FAIL / INFRA summaries. It runs no step and
judges nothing. Only the runner writes, one process at a time under its lock.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys


STATE_NAME = "state.json"
LEDGER_NAME = "ledger.jsonl"

STATE_LIMIT = 2048  # Legacy import for existing adapters. No longer enforced.
FIND_LINES = 10
FIND_WIDTH = 300
PASS_LIMIT = 300
FAIL_LIMIT = 3000

EXIT_CODES = {"PASS": 0, "FAIL": 1, "INFRA": 2}

ERROR_LINE = re.compile(
    r"\b(error|fatal|failed|failure|mismatch|assert\w*|exception|traceback|MUTANTS_FAIL)\b|Sanitizer:",
    re.IGNORECASE,
)
NO_ERROR = re.compile(r"\b(0|no) (errors?|failed|failures?|mismatch(es)?)\b", re.IGNORECASE)


def read_state(directory: Path) -> dict:
    state = json.loads((directory / STATE_NAME).read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise ValueError(f"{STATE_NAME} must hold a JSON object")
    return state


def write_state(directory: Path, state: dict) -> None:
    """Serialize before atomically replacing the previous state."""
    data = (json.dumps(state, ensure_ascii=False, allow_nan=False, indent=1) + "\n").encode("utf-8")
    directory.mkdir(parents=True, exist_ok=True)
    temporary = directory / (STATE_NAME + ".tmp")
    with temporary.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, directory / STATE_NAME)


def update_state(directory: Path, changes: dict, unset: tuple[str, ...] | list[str] = ()) -> dict:
    state = read_state(directory) if (directory / STATE_NAME).exists() else {}
    state.update(changes)
    for key in unset:
        state.pop(key, None)
    write_state(directory, state)
    return state


def append_event(directory: Path, event: dict) -> dict:
    """Append one record. A line torn by a crash is closed off, never repaired."""
    if not event:
        raise ValueError("refusing to append an empty record")
    record = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    data = (json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / LEDGER_NAME).open("a+b") as handle:
        if handle.seek(0, os.SEEK_END) > 0:
            handle.seek(-1, os.SEEK_END)
            if handle.read(1) != b"\n":
                data = b"\n" + data
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return record


def read_events(directory: Path) -> tuple[list[dict], int]:
    """Return the records in order and the number of unreadable lines."""
    events: list[dict] = []
    unreadable = 0
    for raw in (directory / LEDGER_NAME).read_bytes().split(b"\n"):
        if not raw.strip():
            continue
        try:
            record = json.loads(raw.decode("utf-8"))
        except ValueError:
            record = None
        if isinstance(record, dict):
            events.append(record)
        else:
            unreadable += 1
    return events, unreadable


def matches(event: dict, term: str) -> bool:
    """``key=value`` compares one field; any other term is a substring search."""
    key, separator, expected = term.partition("=")
    if separator and key:
        if key not in event:
            return False
        value = event[key]
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        return text.casefold() == expected.casefold()
    return term.casefold() in json.dumps(event, ensure_ascii=False).casefold()


def find_lines(directory: Path, terms: list[str], limit: int | None = None) -> list[str]:
    """Default to a compact summary. An explicit limit counts records, zero returns all."""
    if limit is not None and limit < 0:
        raise ValueError("limit must be non-negative")
    events, unreadable = read_events(directory)
    found = [event for event in events if all(matches(event, term) for term in terms)]
    notes = [f"[{unreadable} unreadable line(s) in {LEDGER_NAME}]"] if unreadable else []
    if limit is not None:
        selected = found[-limit:] if limit else found
        return notes + [json.dumps(event, ensure_ascii=False) for event in selected]

    room = FIND_LINES - len(notes)
    if len(found) > room:
        room -= 1
        notes.append(f"[{len(found) - room} older matches not shown; add a term or use --limit 0]")
    return notes + [clip(json.dumps(event, ensure_ascii=False), FIND_WIDTH) for event in found[-room:]]


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: max(limit - 3, 0)] + "..."


def first_error(text: str) -> str:
    """The output from its first error line on, or its last lines if none is found."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if ERROR_LINE.search(NO_ERROR.sub("", line)):
            return "\n".join(lines[index:])
    return "\n".join(lines[-20:])


def format_summary(verdict: str, stage: str, detail: str = "", log: str = "") -> str:
    """PASS is one line. FAIL and INFRA put the log path first, then the first error."""
    if verdict not in EXIT_CODES:
        raise ValueError(f"verdict must be one of {', '.join(EXIT_CODES)}, not {verdict!r}")
    if verdict != "PASS" and not log:
        raise ValueError(f"{verdict} needs a log path")
    head = " ".join(f"{verdict} {stage}".split())
    if log:
        head += f" log={log}"
    if verdict == "PASS":
        return clip(" ".join(f"{head} {detail}".split()), PASS_LIMIT)
    return clip(f"{head}\n{first_error(detail)}".rstrip(), FAIL_LIMIT)


def parse_fields(items: list[str]) -> dict:
    """``key=text`` keeps text, so a hash of digits stays a string; ``key:=json`` parses."""
    fields = {}
    for item in items:
        key, separator, value = item.partition("=")
        if not separator or not key.rstrip(":"):
            raise ValueError(f"expected key=text or key:=json, got {item!r}")
        if key.endswith(":"):
            fields[key[:-1]] = json.loads(value)
        else:
            fields[key] = value
    return fields


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, default=Path("."), help="The line's directory.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show", help="Print state.json.")
    command = commands.add_parser("set", help="Update state.json: key=text or key:=json.")
    command.add_argument("fields", nargs="*")
    command.add_argument("--unset", action="append", default=[], metavar="KEY")
    command = commands.add_parser("append", help="Append one record to ledger.jsonl.")
    command.add_argument("fields", nargs="+")
    command = commands.add_parser("find", help=f"Print matching records (default summary: {FIND_LINES} lines).")
    command.add_argument("--limit", type=int, help="Show the newest N full records, or 0 for all.")
    command.add_argument("terms", nargs="+", help="key=value or a substring; all must match.")
    command = commands.add_parser("summary", help="Format a verdict; FAIL and INFRA read their log.")
    command.add_argument("verdict", choices=EXIT_CODES)
    command.add_argument("stage")
    command.add_argument("detail", nargs="?", default="")
    command.add_argument("--log", default="")
    args = parser.parse_args(argv)

    if args.command == "show":
        print(json.dumps(read_state(args.dir), ensure_ascii=False, indent=1))
    elif args.command == "set":
        update_state(args.dir, parse_fields(args.fields), args.unset)
    elif args.command == "append":
        append_event(args.dir, parse_fields(args.fields))
    elif args.command == "find":
        print("\n".join(find_lines(args.dir, args.terms, args.limit) or ["no match"]))
    else:
        detail = args.detail
        if args.verdict != "PASS" and args.log and not detail:
            detail = Path(args.log).read_text(encoding="utf-8", errors="replace")
        print(format_summary(args.verdict, args.stage, detail, args.log))
        return EXIT_CODES[args.verdict]
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"INFRA line_state: {error}", file=sys.stderr)
        raise SystemExit(EXIT_CODES["INFRA"])
