---
name: rpa-review
description: Review Python bot code against this project's RPA rules (secrets, logging, exception types, comments). Use when asked to review, audit or check bot code.
---

# RPA code review

Review the file(s) the user names after the command. If none are named, review every .py file in login_bot/.

Check each file for:
1. Hardcoded passwords, keys or tokens
2. print used for bot steps instead of logging (one final print telling the user where the log is, is allowed)
3. Wrong log levels: business exceptions must be WARNING, system exceptions must be ERROR
4. Bare `except:` or exceptions not classified as business or system
5. Files opened without `with`
6. File paths built from the current folder instead of the script's own folder
7. Functions without a comment above them

Rules for the review:
- Do not edit any files. Only report.
- For each issue give: file, line number, which check failed, why it matters, and a suggested fix.
- Show the issues in a table, most serious first: Critical (secrets), High (error handling), Medium (logging), Low (style).
- End with a one-line verdict: PASS (no issues) or FAIL (number of issues).