# Review runner: reviews every bot file with Claude Code in headless mode
# (no chat window) and saves all results in one report file.
import datetime
import logging
import os
import subprocess
import sys

# Build paths from this script's own folder, so it works from anywhere.
FOLDER = os.path.dirname(os.path.abspath(__file__))
BOT_FOLDER = os.path.join(FOLDER, "login_bot")
REPORTS_FOLDER = os.path.join(FOLDER, "reports")

# Make sure the reports folder exists before anything is written to it.
os.makedirs(REPORTS_FOLDER, exist_ok=True)

logging.basicConfig(
    filename=os.path.join(REPORTS_FOLDER, "review_all.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


# Returns the names of all Python files in the login_bot folder, sorted A-Z.
def find_bot_files():
    files = []
    for name in sorted(os.listdir(BOT_FOLDER)):
        if name.endswith(".py"):
            files.append(name)
    return files


# Runs one headless review with "claude -p" and returns the report text.
# Returns None if the review could not run (a system exception).
def review_file(file_name):
    prompt = (
        f"Review login_bot/{file_name} using the checklist and report format "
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
def write_report(results):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    report_path = os.path.join(REPORTS_FOLDER, f"review_{stamp}.md")

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(f"# RPA Code Guardian review: {stamp}\n\n")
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


# Reviews every bot file, saves the report, and exits with code 1 if any file needs attention.
def main():
    logging.info("Review run started")
    results = []

    for file_name in find_bot_files():
        logging.info(f"Reviewing {file_name}")
        report = review_file(file_name)
        verdict = get_verdict(report)
        logging.info(f"{file_name}: {verdict}")
        results.append((file_name, verdict, report))

    report_path = write_report(results)
    logging.info(f"Report saved to {report_path}")
    print(f"Done, report saved to {report_path}")

    # Exit code 1 tells a scheduler or pipeline that something needs attention.
    for file_name, verdict, report in results:
        if verdict != "PASS":
            sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()