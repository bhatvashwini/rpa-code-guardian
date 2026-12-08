# Tests for review_all.py. They never call claude: parse_review gets sample text,
# and write_report writes into a temporary folder, never the real reports/ folder.

import json
import logging
import os

import pytest

import review_all

FIXTURES_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")

GOOD_PASS = {"verdict": "PASS", "issue_count": 0, "report": "all good"}
GOOD_FAIL = {"verdict": "FAIL", "issue_count": 3, "report": "3 problems"}


# Builds claude's JSON output around an answer, the way "claude -p" returns it.
# Pass answer=None to leave structured_output out completely.
def claude_output(answer, **extra):
    data = {"type": "result", "is_error": False, "total_cost_usd": 0.12}
    if answer is not None:
        data["structured_output"] = answer
    data.update(extra)
    return json.dumps(data)


# Returns the text of every ERROR message pytest captured.
def error_messages(caplog):
    errors = []
    for record in caplog.records:
        if record.levelno == logging.ERROR:
            errors.append(record.getMessage())
    return errors


# Checks that output parse_review can trust comes back as (verdict, issue_count, report)
# with no ERROR logged.
@pytest.mark.parametrize(
    "output_text, expected",
    [
        (claude_output(GOOD_PASS), ("PASS", 0, "all good")),
        (claude_output(GOOD_FAIL), ("FAIL", 3, "3 problems")),
        (
            json.dumps({"is_error": False, "structured_output": GOOD_PASS}),
            ("PASS", 0, "all good"),
        ),
    ],
    ids=["pass-0-issues", "fail-3-issues", "cost-missing"],
)
def test_parse_review_good_output(output_text, expected, caplog):
    caplog.set_level(logging.INFO)

    assert review_all.parse_review(output_text) == expected
    assert error_messages(caplog) == []


# Checks that output parse_review can't trust returns None and logs an ERROR,
# which makes the file NOT RUN.
@pytest.mark.parametrize(
    "output_text",
    [
        "not json",
        "",
        None,
        "[1, 2]",
        claude_output(GOOD_PASS, is_error=True, subtype="error_during_execution"),
        claude_output(None),
        claude_output("PASS"),
        claude_output({"issue_count": 0, "report": "x"}),
        claude_output({"verdict": "PASS", "report": "x"}),
        claude_output({"verdict": "PASS", "issue_count": 0}),
        claude_output({**GOOD_FAIL, "issue_count": "3"}),
        claude_output({**GOOD_FAIL, "issue_count": True}),
        claude_output({**GOOD_FAIL, "issue_count": -1}),
        claude_output({**GOOD_FAIL, "issue_count": 3.0}),
        claude_output({**GOOD_PASS, "report": 5}),
        claude_output({**GOOD_PASS, "verdict": "UNKNOWN"}),
        claude_output({**GOOD_PASS, "issue_count": 2}),
        claude_output({**GOOD_FAIL, "issue_count": 0}),
    ],
    ids=[
        "not-json",
        "empty-string",
        "none",
        "top-level-list",
        "is-error-true",
        "structured-output-missing",
        "structured-output-not-object",
        "verdict-missing",
        "issue-count-missing",
        "report-missing",
        "issue-count-string",
        "issue-count-bool",
        "issue-count-negative",
        "issue-count-float",
        "report-not-text",
        "verdict-unknown",
        "pass-with-issues",
        "fail-with-no-issues",
    ],
)
def test_parse_review_bad_output(output_text, caplog):
    caplog.set_level(logging.INFO)

    assert review_all.parse_review(output_text) is None
    assert len(error_messages(caplog)) == 1


# Checks a real "claude -p" output, saved with session identifiers removed.
def test_parse_review_real_claude_output(caplog):
    caplog.set_level(logging.INFO)
    path = os.path.join(FIXTURES_FOLDER, "sample_claude_output.json")
    with open(path, "r", encoding="utf-8") as file:
        output_text = file.read()

    parsed = review_all.parse_review(output_text)

    assert parsed is not None
    verdict, issue_count, report = parsed
    assert (verdict, issue_count) == ("PASS", 0)
    assert "login_bot/login.py" in report
    assert "Review cost: $0.5427 USD" in caplog.text


# Checks that the Markdown report has an Issues column, with "-" for a NOT RUN file.
def test_write_report_shows_issue_counts(tmp_path, monkeypatch):
    monkeypatch.setattr(review_all, "REPORTS_FOLDER", str(tmp_path))
    results = [
        ("bad_example.py", "FAIL", 8, "8 problems"),
        ("login.py", "NOT RUN", None, None),
    ]

    report_path = review_all.write_report(results)

    assert os.path.dirname(report_path) == str(tmp_path)
    with open(report_path, "r", encoding="utf-8") as file:
        text = file.read()
    assert "| File | Verdict | Issues |" in text
    assert "| bad_example.py | FAIL | 8 |" in text
    assert "| login.py | NOT RUN | - |" in text
    assert "No trusted review result" in text
