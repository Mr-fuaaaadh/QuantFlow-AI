"""QuantFlow-AI local pytest console reporter (display only).

Run from backend: python tools/run_tests.py
The existing CI command and pytest configuration remain unchanged.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest


@dataclass
class TestSummary:
    # Imported into tests, but this is a report data container, not a test class.
    __test__ = False

    counts: Counter[str] = field(default_factory=Counter)
    failures: list[tuple[str, str]] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)
    warnings: Counter[str] = field(default_factory=Counter)
    duration: float = 0.0
    collected: int = 0
    interrupted: bool = False
    exit_code: int = 0


class Reporter:
    def __init__(self) -> None:
        self.summary = TestSummary()
        self._start = time.perf_counter()

    @pytest.hookimpl
    def pytest_collection_finish(self, session: Any) -> None:
        self.summary.collected = len(session.items)

    @pytest.hookimpl
    def pytest_collectreport(self, report: Any) -> None:
        if report.failed:
            self.summary.counts["errors"] += 1
            self.summary.failures.append((report.nodeid + " [collection]", str(report.longrepr)))

    @pytest.hookimpl
    def pytest_runtest_logreport(self, report: Any) -> None:
        if report.when == "call":
            if report.passed:
                self.summary.counts["passed"] += 1
            elif report.failed:
                self.summary.counts["failed"] += 1
                self.summary.failures.append((report.nodeid, str(report.longrepr)))
            elif report.skipped:
                self.summary.counts["skipped"] += 1
                self.summary.skipped.append((report.nodeid, self._skip_reason(report)))
        elif report.when in ("setup", "teardown"):
            if report.failed:
                self.summary.counts["errors"] += 1
                self.summary.failures.append((report.nodeid + " [" + report.when + "]", str(report.longrepr)))
            elif report.when == "setup" and report.skipped:
                self.summary.counts["skipped"] += 1
                self.summary.skipped.append((report.nodeid, self._skip_reason(report)))

    @staticmethod
    def _skip_reason(report: Any) -> str:
        longrepr = report.longrepr
        if isinstance(longrepr, tuple) and len(longrepr) >= 3:
            return str(longrepr[2])
        return str(longrepr or "No reason supplied")

    @pytest.hookimpl
    def pytest_warning_recorded(self, warning_message: Any, when: str, nodeid: str, location: Any) -> None:
        warning_type = warning_message.category.__name__
        self.summary.warnings[warning_type] += 1

    @pytest.hookimpl
    def pytest_sessionfinish(self, session: Any, exitstatus: int) -> None:
        self.summary.duration = time.perf_counter() - self._start
        self.summary.interrupted = exitstatus == 2
        self.summary.exit_code = int(exitstatus)


def render(summary: TestSummary, *, color: bool = False, max_failure_lines: int = 24) -> str:
    """Pure, deterministic formatting; never masks pytest's actual exit code."""
    def paint(value: str, code: str) -> str:
        return f"\x1b[{code}m{value}\x1b[0m" if color else value

    width = 68
    line = "=" * width
    counts = summary.counts
    passed = counts["passed"]
    failed = counts["failed"]
    errors = counts["errors"]
    skipped = counts["skipped"]
    warnings = sum(summary.warnings.values())
    successful = summary.exit_code == 0 and not failed and not errors and not summary.interrupted
    status = "PASS" if successful else "FAIL"
    lines = [
        line,
        "  QUANTFLOW-AI  |  TEST VALIDATION",
        "  Local research-only test suite",
        line,
        f"  STATUS     {paint(status, '32' if successful else '31')}",
        f"  PASSED     {passed}",
        f"  FAILED     {failed}",
        f"  ERRORS     {errors}",
        f"  SKIPPED    {skipped}",
        f"  WARNINGS   {warnings}",
        f"  COLLECTED  {summary.collected}",
        f"  DURATION   {summary.duration:.2f}s",
        "-" * width,
    ]
    if summary.failures:
        lines.append("  FAILURE DETAILS")
        for nodeid, detail in summary.failures:
            lines.append(f"  - {nodeid}")
            excerpt = detail.splitlines()[-max_failure_lines:]
            lines.extend(f"      {item}" for item in excerpt)
    if summary.skipped:
        lines.append("  SKIPPED TESTS")
        for nodeid, reason in summary.skipped:
            lines.append(f"  - {nodeid}: {reason}")
    if summary.warnings:
        lines.append("  WARNING CATEGORIES")
        for category, count in sorted(summary.warnings.items()):
            lines.append(f"  - {category}: {count}")
    lines.extend([
        "-" * width,
        "  NOTE: Passing tests do NOT approve real MT5 data, imports or trading.",
        line,
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Branded local pytest summary; no broker or DB operations")
    parser.add_argument("--basetemp", default=".pytest_temp", help="Writable pytest temporary directory")
    parser.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    parser.add_argument("--max-failure-lines", type=int, default=24)
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER, help="Additional pytest args after --")
    args = parser.parse_args(argv)
    if args.max_failure_lines < 1:
        parser.error("--max-failure-lines must be positive")
    backend = Path(__file__).resolve().parents[1]
    os.chdir(backend)
    reporter = Reporter()
    extra = args.pytest_args
    if extra and extra[0] == "--":
        extra = extra[1:]
    # The terminal plugin is suppressed only in this local runner, not CI.
    # Pytest capture, warning and test-result hooks remain active.
    pytest_args = ["-p", "no:terminal", "--basetemp", args.basetemp, *extra]
    try:
        exit_code = int(pytest.main(pytest_args, plugins=[reporter]))
    except KeyboardInterrupt:
        exit_code = 2
        reporter.summary.interrupted = True
    reporter.summary.exit_code = exit_code
    if reporter.summary.duration == 0:
        reporter.summary.duration = time.perf_counter() - reporter._start
    use_color = args.color == "always" or (
        args.color == "auto" and sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    )
    print(render(reporter.summary, color=use_color, max_failure_lines=args.max_failure_lines))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
