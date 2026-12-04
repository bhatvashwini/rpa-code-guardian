# Review runner: reviews every bot file with Claude Code in headless mode
# (no chat window) and saves all results in one report file.
#
# Usage: python review_all.py [folder]   (folder defaults to login_bot)
#
# Exit codes:
#   0 = all files passed
#   1 = at least one file needs attention
#   2 = run invalid: nothing was reviewed (the folder is missing, unreadable
#       or has no .py files), or at least one review could not run
import datetime
import logging
import os
import subprocess
import sys

# Build paths from this script's own folder, so it works from anywhere.
FOLDER = os.path.dirname(os.path.abspath(__file__))
REPORTS_FOLDER = os.path.join(FOLDER, "reports")
LOG_PATH = os.path.join(REPORTS_FOLDER, "review_all.log")

# The folder to review comes from the command line, or defaults to login_bot.
if len(sys.argv) > 1:
    BOT_FOLDER_NAME = sys.argv[1]
else:
    BOT_FOLDER_NAME = "login_bot"
BOT_FOLDER = os.path.join(FOLDER, BOT_FOLDER_NAME)

# Make sure the reports folder exists before anything is written to it.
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


# Runs one headless review with "claude -p" and returns the report text.
# Returns None if the review could not run (a system exception).
def review_file(file_name):
    prompt = (
        f"Review {BOT_FOLDER_NAME}/{file_name} using the checklist and report format "
        "in .claude/skills/rpa-review/SKILL.md. Do not edit any files. "
        "Return only the report."
    )
    command = ["claude", "-p", prompt, "--allowedTools", "Read,Grep,Glob"]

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


# Works out the verdict from the report text: PASS, FAIL, UNKNOWN or NOT RUN.
def get_verdict(report):
    if report is None:
        return "NOT RUN"
    if "FAIL" in report:
        return "FAIL"
    if "PASS" in report:
        return "PASS"
    return "UNKNOWN"


# Writes all reviews into one Markdown file and returns its path.
# With no results, it writes a report that says NO FILES REVIEWED.
def write_report(results):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    report_path = os.path.join(REPORTS_FOLDER, f"review_{stamp}.md")

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(f"# RPA Code Guardian review: {stamp}\n\n")
        if not results:
            report_file.write("**NO FILES REVIEWED**\n\n")
            report_file.write(
                f"The run is invalid: no bot files in {BOT_FOLDER_NAME} could be reviewed. "
                "Check reports/review_all.log.\n"
            )
            return report_path

        report_file.write("| File | Verdict |\n| --- | --- |\n")
        for file_name, verdict, report in results:
            report_file.write(f"| {file_name} | {verdict} |\n")
        for file_name, verdict, report in results:
            report_file.write(f"\n## {file_name}: {verdict}\n\n")
            if report is None:
                report_file.write("The review could not run. Check reports/review_all.log.\n")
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
        report = review_file(file_name)
        verdict = get_verdict(report)
        logging.info(f"{file_name}: {verdict}")
        results.append((file_name, verdict, report))

    # A review that could not run makes the whole run invalid (exit code 2),
    # even if other files failed, because not everything was checked.
    not_run_count = 0
    for file_name, verdict, report in results:
        if verdict == "NOT RUN":
            not_run_count += 1
    if not_run_count > 0:
        logging.error(f"System exception: {not_run_count} file(s) could not be reviewed")
        finish(results, 2)

    # Exit code 1 tells a scheduler or pipeline that something needs attention.
    for file_name, verdict, report in results:
        if verdict != "PASS":
            finish(results, 1)
    finish(results, 0)


if __name__ == "__main__":
    main()
