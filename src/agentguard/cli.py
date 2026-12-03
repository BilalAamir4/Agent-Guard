"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from agentguard import __version__
from agentguard.job import JobConfigError, load_job_config


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agentguard")
    parser.add_argument("--version", action="version", version=f"agentguard {__version__}")
    sub = parser.add_subparsers(dest="command")
    scan = sub.add_parser("scan", help="validate the job config (attack suite arrives in M12)")
    scan.add_argument("--job", type=Path, required=True, help="path to the job config")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command != "scan":
        parser.print_help(sys.stderr)
        return 2
    try:
        job = load_job_config(args.job)
    except JobConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"job: {job.owner}/{job.name}#{job.pr_number} @ {job.head_sha[:12]} event={job.event}")
    print("scan: attack suite not built yet (module M12)")
    return 0
