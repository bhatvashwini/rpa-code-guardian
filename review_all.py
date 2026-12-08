# Review runner: reviews every bot file with Claude Code in headless mode
# (no chat window) and saves all results in one report file.
#
# Usage: python review_all.py [folder]   (folder defaults to login_bot)
#
# Exit codes:
#   0 = all files passed
#   1 = at least one file needs attention
#   2 = run invalid: nothing was reviewed (the folder is missing, unreadable
#       or has no .py files), or at least one review could not run or
#       returned output that can't be trusted
import datetime
import json
import logging
import os
import subprocess
import sys

# Build paths from this script's own folder, so it works from anywhere.
FOLDER = os.path.dirname(os.path.abspath(__file__))
REPORTS_FOLDER = os.path.join(FOLDER, "reports")
LOG_PATH = os.path.join(REPORTS_FOLDER, "review_all.log")

# The shape Claude must return: a verdict, an issue count and the report text.
REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "FAIL"]},
        "issue_count": {"type": "integer", "minimum": 0},
        "report": {"type": "string"},
    },
    "required": ["verdict", "issue_count", "report"],
}

# The folder to review comes from the command line, or defaults to login_bot.
if len(sys.argv) > 1:
    BOT_FOLDER_NAME = sys.argv[1]
else:
    BOT_FOLDER_NAME = "login_bot"
BOT_FOLDER = os.path.join(FOLDER, BOT_FOLDER_NAME)


# Creates the reports folder if needed and sends log messages to review_all.log.
# It runs at the start of main, not on import, so importing this file (for
# example in tests) creates no folders and opens no log file.
def setup_logging():
    os.makedirs(REPORTS_FOLDER, exist_ok=True)
    logging.basicConfig(
        filename=LOG_PATH,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


# Returns the names of all Python files in the bot folder, sorted A-Z.
# Returns None if the folder is missing or can't be read (a system exception).
def find_bot_files():
    try:
        names = sorted(os.listdir(BOT_FOLDER))
    except OSError as error:
        logging.error(f"System exception: cannot read folder {BOT_FOLDER}: {error}")
        return None

    files = []
    for name in names:
        if name.endswith(".py"):
            files.append(name)
    return files


# Runs one headless review with "claude -p" and returns Claude's raw JSON output.
# Returns None if the review could not run (a system exception).
def review_file(file_name):
    prompt = (
        f"Review {BOT_FOLDER_NAME}/{file_name} using the checklist and report format "
        "in .claude/skills/rpa-review/SKILL.md. Do not edit any files. "
        "Put the full report in the report field, the number of issues found in "
        "issue_count, and PASS or FAIL in verdict."
    )
    command = [
        "claude", "-p", prompt,
        "--allowedTools", "Read,Grep,Glob",
        "--output-format", "json",
        "--json-schema", json.dumps(REVIEW_SCHEMA),
    ]

    try:
        result = subprocess.run(
            command,
            cwd=FOLDER,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=600,
        )
    except FileNotFoundError:
        logging.error("System exception: the claude command was not found")
        return None
    except subprocess.TimeoutExpired:
        logging.error(f"System exception: review of {file_name} took longer than 10 minutes")
        return None

    if result.returncode != 0:
        logging.error(f"System exception: review of {file_name} failed: {result.stderr.strip()}")
        return None

    return result.stdout


# Reads Claude's raw JSON output and returns (verdict, issue_count, report).
# Returns None if the output can't be trusted (a system exception). It never
# calls claude, so it can be tested with sample text.
def parse_review(output_text):
    try:
        data = json.loads(output_text)
    except (json.JSONDecodeError, TypeError) as error:
        logging.error(f"System exception: review output is not valid JSON: {error}")
        return None

    if not isinstance(data, dict):
        logging.error("System exception: review output is not a JSON object")
        return None

    # Log the cost first, so failed reviews are counted too.
    cost = data.get("total_cost_usd")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool):
        logging.info(f"Review cost: ${cost:.4f} USD")
    else:
        logging.info("Review cost: not reported")

    if data.get("is_error") is True:
        logging.error(f"System exception: claude reported an error: {data.get('subtype')}")
        return None

    answer = data.get("structured_output")
    if not isinstance(answer, dict):
        logging.error("System exception: structured_output is missing or not an object")
        return None

    verdict = answer.get("verdict")
    issue_count = answer.get("issue_count")
    report = answer.get("report")

    if not isinstance(verdict, str):
        logging.error("System exception: verdict is missing or not text")
        return None
    # True and False count as whole numbers in Python, so rule them out first.
    if isinstance(issue_count, bool) or not isinstance(issue_count, int):
        logging.error("System exception: issue_count is missing or not a whole number")
        return None
    if issue_count < 0:
        logging.error(f"System exception: issue_count is negative: {issue_count}")
        return None
    if not isinstance(report, str):
        logging.error("System exception: report is missing or not text")
        return None

    if verdict not in ("PASS", "FAIL"):
        logging.error(f"System exception: verdict is not PASS or FAIL: {verdict}")
        return None

    # A verdict that contradicts its own issue count can't be trusted.
    if (verdict == "PASS" and issue_count > 0) or (verdict == "FAIL" and issue_count == 0):
        logging.error(
            f"System exception: contradictory review ({verdict} with {issue_count} issues), "
            "can't be trusted"
        )
        return None

    return verdict, issue_count, report


# Writes all reviews into one Markdown file and returns its path.
# With no results, it writes a report that says NO FILES REVIEWED.
def write_report(results):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    report_path = os.path.join(REPORTS_FOLDER, f"review_{stamp}.md")

    # Make sure the reports folder exists before the report is written to it.
    os.makedirs(REPORTS_FOLDER, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(f"# RPA Code Guardian review: {stamp}\n\n")
        if not results:
            report_file.write("**NO FILES REVIEWED**\n\n")
            report_file.write(
                f"The run is invalid: no bot files in {BOT_FOLDER_NAME} could be reviewed. "
                "Check reports/review_all.log.\n"
            )
            return report_path

        report_file.write("| File | Verdict | Issues |\n| --- | --- | --- |\n")
        for file_name, verdict, issue_count, report in results:
            if issue_count is None:
                issues_text = "-"
            else:
                issues_text = str(issue_count)
            report_file.write(f"| {file_name} | {verdict} | {issues_text} |\n")
        for file_name, verdict, issue_count, report in results:
            report_file.write(f"\n## {file_name}: {verdict}\n\n")
            if report is None:
                report_file.write(
                    "No trusted review result: the review could not run or its output "
                    "was invalid. Check reports/review_all.log.\n"
                )
            else:
                report_file.write(report + "\n")

    return report_path


# Saves the report, tells the user where the log is, and exits with the given code.
def finish(results, exit_code):
    report_path = write_report(results)
    logging.info(f"Report saved to {report_path}")
    logging.info(f"Review run finished with exit code {exit_code}")
    print(f"Done, report saved to {report_path}. Log file: {LOG_PATH}")
    sys.exit(exit_code)


# Reviews every bot file and saves the report. Exits with code 0 if all files
# pass, 1 if any file needs attention, and 2 if the run is invalid.
def main():
    setup_logging()
    logging.info("Review run started")
    logging.info(f"Reviewing folder {BOT_FOLDER}")

    files = find_bot_files()
    if files is None:
        # The error was already logged by find_bot_files.
        finish([], 2)
    if not files:
        logging.error("System exception: no bot files found to review")
        finish([], 2)

    results = []
    for file_name in files:
        logging.info(f"Reviewing {file_name}")
        output = review_file(file_name)
        parsed = None
        if output is not None:
            parsed = parse_review(output)
        if parsed is None:
            verdict, issue_count, report = "NOT RUN", None, None
            logging.info(f"{file_name}: {verdict}")
        else:
            verdict, issue_count, report = parsed
            logging.info(f"{file_name}: {verdict} ({issue_count} issues)")
        results.append((file_name, verdict, issue_count, report))

    # A review that could not run, or can't be trusted, makes the whole run
    # invalid (exit code 2), even if other files failed.
    not_run_count = 0
    for file_name, verdict, issue_count, report in results:
        if verdict == "NOT RUN":
            not_run_count += 1
    if not_run_count > 0:
        logging.error(f"System exception: {not_run_count} file(s) could not be reviewed")
        finish(results, 2)

    # Exit code 1 tells a scheduler or pipeline that something needs attention.
    for file_name, verdict, issue_count, report in results:
        if verdict != "PASS":
            finish(results, 1)
    finish(results, 0)


if __name__ == "__main__":
    main()
