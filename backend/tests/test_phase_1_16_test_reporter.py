"""Pure reporter tests: no MT5, DB, network or nested real pytest runs."""
from collections import Counter
from types import SimpleNamespace

import pytest

from tools.run_tests import Reporter, TestSummary, main, render


def report(*, when="call", outcome="passed", nodeid="tests/test_demo.py::test_example", longrepr=""):
    return SimpleNamespace(
        when=when, passed=outcome == "passed", failed=outcome == "failed",
        skipped=outcome == "skipped", nodeid=nodeid, longrepr=longrepr,
    )


def test_report_data_class_is_not_collected_by_pytest():
    assert TestSummary.__test__ is False


def test_branded_summary_counts_and_safety_footer():
    result = TestSummary(counts=Counter(passed=142, skipped=3), collected=145, duration=4.13,
                         warnings=Counter({"DeprecationWarning": 4}))
    output = render(result)
    assert "QUANTFLOW-AI" in output
    assert "STATUS     PASS" in output
    assert "PASSED     142" in output
    assert "SKIPPED    3" in output
    assert "WARNINGS   4" in output
    assert "4.13s" in output
    assert "do NOT approve real MT5 data" in output
    assert "\x1b[" not in output


def test_failure_details_and_exit_code():
    result = TestSummary(counts=Counter(failed=1), collected=1, exit_code=1)
    result.failures.append(("tests/test_x.py::test_x", "AssertionError: invalid output"))
    output = render(result)
    assert "STATUS     FAIL" in output
    assert "FAILURE DETAILS" in output
    assert "AssertionError: invalid output" in output


def test_collection_failure_is_error():
    reporter = Reporter()
    reporter.pytest_collectreport(report(when="collect", outcome="failed", longrepr="ImportError: test module"))
    assert reporter.summary.counts["errors"] == 1
    assert "[collection]" in reporter.summary.failures[0][0]


def test_setup_skip_reason_and_teardown_error():
    reporter = Reporter()
    reporter.pytest_runtest_logreport(report(when="setup", outcome="skipped",
                                            longrepr=("file.py", 3, "Postgres only")))
    reporter.pytest_runtest_logreport(report(when="teardown", outcome="failed",
                                            longrepr="cleanup failed"))
    assert reporter.summary.counts["skipped"] == 1
    assert reporter.summary.counts["errors"] == 1
    output = render(reporter.summary)
    assert "Postgres only" in output
    assert "cleanup failed" in output


def test_warning_categories_are_counted():
    reporter = Reporter()
    warning = SimpleNamespace(category=DeprecationWarning)
    reporter.pytest_warning_recorded(warning, "collect", "", None)
    reporter.pytest_warning_recorded(warning, "call", "", None)
    assert reporter.summary.warnings["DeprecationWarning"] == 2


@pytest.mark.parametrize("code", [1, 2, 3, 4, 5])
def test_nonzero_exit_never_shows_pass(code):
    assert "STATUS     FAIL" in render(TestSummary(exit_code=code))


def test_cli_preserves_pytest_exit_and_forwards_args(monkeypatch, capsys):
    called = {}

    def fake_pytest(args, plugins):
        called["args"] = args
        plugins[0].summary.counts["failed"] = 1
        plugins[0].summary.failures.append(("synthetic::failure", "intentional failure"))
        return 1

    monkeypatch.setattr("tools.run_tests.pytest.main", fake_pytest)
    result = main(["--color", "never", "--basetemp", ".pytest_temp", "--", "-k", "approval"])
    assert result == 1
    assert called["args"][-2:] == ["-k", "approval"]
    assert called["args"][:2] == ["-p", "no:terminal"]
    assert "STATUS     FAIL" in capsys.readouterr().out


def test_cli_success_output(monkeypatch, capsys):
    def fake_pytest(args, plugins):
        plugins[0].summary.counts["passed"] = 2
        plugins[0].summary.collected = 2
        return 0

    monkeypatch.setattr("tools.run_tests.pytest.main", fake_pytest)
    assert main(["--color", "never"]) == 0
    assert "PASSED     2" in capsys.readouterr().out
