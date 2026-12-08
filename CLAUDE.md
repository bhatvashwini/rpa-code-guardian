# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

A practice repo for RPA-style bots in plain Python 3.14. All data is fake.

Bot code (`login_bot/`, `review_all.py`) uses the standard library only. pytest is a dev-only tool, listed in `requirements-dev.txt`: it is used to run tests, and bot code must never import it.

## Running

- Run the bot with the venv interpreter: `.venv/Scripts/python.exe login_bot/login.py`. It writes its log to `login_bot/bot.log`, which is gitignored.
- Running the bot changes `login_bot/user.json`, which is tracked seed data, because it adds 1 to the login counts. Restore it after every run with `git checkout -- login_bot/user.json`. Never commit changed counts.
- Install the dev tools with `.venv/Scripts/python.exe -m pip install -r requirements-dev.txt`. Run the tests with `.venv/Scripts/python.exe -m pytest`.
- Tests must never touch the real `login_bot/user.json` or `login_bot/bot.log`. Use `tmp_path` and `monkeypatch` to point the bot at temporary files. `tests/conftest.py` stops the bots' logging from opening their real log files.
- The root-level `user.json`, `bot.log`, `claudeprojectpractice.py` and `pythonpractice2.py` are the user's untracked practice files. Leave them alone.

## Conventions

- Error handling uses RPA terminology: missing files or broken setup are **system exceptions** (log at `ERROR`). Valid data that fails a business rule, such as an unknown user, is a **business exception** (log at `WARNING`). Keep the two apart in new code.
- Build file paths from the script's own folder (`os.path.dirname(os.path.abspath(__file__))`), not from the current working directory.
- Put a short plain-language comment above every function, in the style of `login_bot/login.py`.
- Use only basic Python: functions, if/else, try/except, json, logging. No classes.
- Use logging, never print, for every bot step. INFO for normal steps. The only exception is one final print telling the user where the log file is.
- Never hardcode passwords or keys. Secrets go in a .env file, which is never committed.
- login_bot/bad_example.py is deliberately bad code used to test /rpa-review. Never fix it, and its fake password is intentional.
- Known limitation: login.py assumes user.json has the right shape (names mapped to whole numbers). Shape validation is deferred; reviewers should not flag it as a failure.