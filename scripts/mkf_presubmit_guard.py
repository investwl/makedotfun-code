#!/usr/bin/env python3
"""Pre-submit rejection guard for make.fun entries.

Covers the server gates that actually rejected real entries on 2026-11-26.
Deliberately does NOT re-implement the CLI's transcript revision counting
(that logic is complex and a wrong copy gives false safety); it checks what is
verifiable locally and reliably, and names the authoritative check to run.

  1. thinking_in_window - every bundled session's first_at must be >= the
                          competition opens_at. A session begun before the
                          listing opened fails even by minutes.
                          (READ FROM manifest.sessions[].first_at - the real
                          bundle schema, verified 2026-11-26.)
  2. run_completes      - the entrypoint must exit 0. The grader hides
                          stdout/stderr and reports only "exit code 1".
  3. thinking_revised   - entrypoint's final content must come from >=2
                          assistant messages. NOT reliably checkable from the
                          bundle without duplicating CLI logic, so this is
                          ADVISORY only; `makefun check` is authoritative.

Exit 0 = local gates green. Exit 1 = a local gate will reject; do NOT submit.
Never fabricate evidence to pass a check.

Usage:
  mkf_presubmit_guard.py --bundle <bundle.json> --entrypoint <path>
                         [--repo <dir>] [--opens-at <iso8601>]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    v = value.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(v)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def gate_window(bundle: Path, opens_at: datetime | None) -> bool:
    """Gate: every bundled session started at/after opens_at."""
    data = json.loads(bundle.read_text(encoding="utf-8"))
    manifest = data.get("manifest") if isinstance(data, dict) else None
    sessions = (manifest or {}).get("sessions") or []
    if not sessions:
        print("  REJECT: thinking_in_window: no sessions in bundle manifest to verify")
        return False
    firsts = [f for f in (_parse_dt(s.get("first_at")) for s in sessions) if f]
    if not firsts:
        print("  REJECT: thinking_in_window: sessions carry no first_at timestamps")
        return False
    earliest = min(firsts)
    if opens_at is None:
        print(
            f"  WARN: thinking_in_window: earliest session {earliest.isoformat()}; "
            f"pass --opens-at to enforce this gate"
        )
        return True
    if earliest >= opens_at:
        print(
            f"  ok: thinking_in_window: earliest session {earliest.isoformat()} >= opens_at "
            f"{opens_at.isoformat()} ({len(firsts)} session(s))"
        )
        return True
    print(
        f"  REJECT: thinking_in_window: earliest session {earliest.isoformat()} is BEFORE "
        f"opens_at {opens_at.isoformat()}. Start a FRESH session after the competition opens."
    )
    return False


def gate_exit_zero(entrypoint: Path, repo: Path | None) -> bool:
    """Gate: the program runs and exits 0 on basic + empty-stdin runs."""
    if not entrypoint.is_file():
        print(f"  REJECT: run_completes: entrypoint {entrypoint} not found")
        return False
    interpreter = "python3" if entrypoint.suffix == ".py" else "node"
    failures = []
    for label, stdin in (("no-args", None), ("empty-stdin", "")):
        try:
            proc = subprocess.run(
                [interpreter, str(entrypoint)],
                cwd=str(repo) if repo else None,
                input="" if stdin is not None else None,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            failures.append(f"{label}: timed out >30s")
            continue
        except OSError as exc:
            failures.append(f"{label}: could not launch ({exc})")
            continue
        if proc.returncode != 0:
            failures.append(f"{label}: exit {proc.returncode}")
    if not failures:
        print("  ok: run_completes: entrypoint exits 0 (no-args, empty-stdin)")
        return True
    print(
        "  REJECT: run_completes: program did not exit 0 -> "
        + "; ".join(failures)
        + ". Grader hides stdout/stderr and reports only the failure kind. "
        "Wrap the top level so no unhandled exception escapes and exit 0."
    )
    return False


def advise_revised(entrypoint_name: str) -> None:
    print(
        f"  ADVISE: thinking_revised: confirm '{entrypoint_name}' was written then EDITED "
        f"again (>=2 assistant messages). Authoritative check is `makefun check` (run by "
        f"mkf_submit_entry.sh). A write-once entrypoint FAILS this gate."
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True, type=Path)
    ap.add_argument("--entrypoint", required=True, type=Path)
    ap.add_argument("--repo", type=Path, default=None)
    ap.add_argument("--opens-at", default=None)
    args = ap.parse_args()

    print(f"Pre-submit guard: {args.bundle.name} / {args.entrypoint.name}")
    if not args.bundle.is_file():
        print("  REJECT: bundle file not found")
        return 1

    results = [
        gate_window(args.bundle, _parse_dt(args.opens_at)),
        gate_exit_zero(args.entrypoint, args.repo or args.entrypoint.parent),
    ]
    advise_revised(args.entrypoint.name)

    hard = sum(1 for r in results if r)
    print(f"\nHard gates passed: {hard}/2 (+1 advisory: run `makefun check`)")
    if all(results):
        print("LOCAL GATES GREEN - run `makefun check`, then submit if clean")
        return 0
    print("DO NOT SUBMIT: fix the REJECT lines above first")
    return 1


if __name__ == "__main__":
    sys.exit(main())