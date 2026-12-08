# RPA Code Guardian review: 2026-12-08_1226

| File | Verdict | Issues |
| --- | --- | --- |
| bad_example.py | FAIL | 8 |
| login.py | PASS | 0 |

## bad_example.py: FAIL

# RPA review: login_bot/bad_example.py

Note: this file is meant to be bad. CLAUDE.md says it is test material for /rpa-review and must not be fixed, and its fake password is there on purpose. The findings below are what the review should catch. No files were edited.

| # | Severity | File | Line | Check failed | Why it matters | Suggested fix |
|---|----------|------|------|--------------|----------------|---------------|
| 1 | Critical | login_bot/bad_example.py | 4 | 1. Hardcoded passwords, keys or tokens | `PASSWORD = "Admin@123"` is written in the source. Anyone with access to the repo or its git history can read it, and changing it means changing the code. | Move it to a `.env` file that is never committed, and read it at runtime with `os.environ.get("PASSWORD")`. If it is missing, log a system exception at ERROR and stop. |
| 2 | High | login_bot/bad_example.py | 13 | 4. Bare `except:` / exception not classified | `except:` catches everything, including typos, Ctrl+C and real system faults, and treats them all the same. An unknown user is a KeyError and should be a business exception, but here it is not marked as one. After the except, `return count` on line 15 also fails with UnboundLocalError because `count` was never set, so the bot crashes anyway. | Use `except KeyError:`, treat it as a business exception (log at WARNING, e.g. "Unknown user: Alice"), and return a safe value such as `None` or end the function early. |
| 3 | High | login_bot/bad_example.py | 8–9 | 4. Exceptions not classified (system exception not handled) | `open()` and `json.load()` are outside any try block. If user.json is missing (FileNotFoundError / OSError) or holds broken JSON (json.JSONDecodeError), the bot crashes with a raw traceback, and nothing records it as a system exception. | Put the file read in `try/except (OSError, json.JSONDecodeError)`, log it at ERROR as a system exception, and stop cleanly. |
| 4 | High | login_bot/bad_example.py | 8 | 5. File opened without `with` | `file = open(...)` is never closed. If `json.load` raises an error, the file handle stays open. In long-running bots, leaked handles build up and can lock files. | `with open(path) as file:` then `users = json.load(file)`. The file then closes automatically, even if an error happens. |
| 5 | High | login_bot/bad_example.py | 8 | 6. Path built from the current folder | `open("user.json")` looks in whatever folder the bot was started from, not the bot's own folder. Started from the repo root, it would read the root-level practice `user.json` instead. Started from anywhere else, it fails. | `BASE_DIR = os.path.dirname(os.path.abspath(__file__))` and `os.path.join(BASE_DIR, "user.json")`. |
| 6 | Medium | login_bot/bad_example.py | 10 | 2. print used for a bot step | `print("Checking " + name)` goes only to the screen. No log file records it, and it has no timestamp or level, so an unattended run cannot be checked afterwards. | `logging.info("Checking user %s", name)`, with logging set up to write to a log file in the script's folder. |
| 7 | Medium | login_bot/bad_example.py | 14 | 2. print instead of logging / 3. Wrong log level | `print("error")` says nothing about what failed, and it is not logged at any level. An unknown user is a business exception and should be logged at WARNING. | `logging.warning("Business exception: user %s not found", name)`. |
| 8 | Low | login_bot/bad_example.py | 7 | 7. Function without a comment above it | `check_user` has no plain-language comment, which goes against the project style used in login.py. | Add a comment above it, e.g. `# Look up how many times a user has logged in.` |

Out of scope, noted for information only: the module calls `check_user("Alice")` at import time (line 18) without an `if __name__ == "__main__":` guard.

**Verdict: FAIL (8 issues)**

## login.py: PASS

# RPA code review: login_bot/login.py

## Checklist results

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | Hardcoded passwords, keys or tokens | OK | No secrets anywhere. The only data file is user.json, which holds names and login counts. |
| 2 | print used for bot steps | OK | Every bot step uses `logging.info`. The only print is the allowed final one, which tells the user where the log is (line 103). |
| 3 | Wrong log levels | OK | System exceptions log at ERROR (lines 70, 88). The business exception for an unknown user logs at WARNING (line 74). |
| 4 | Bare `except:` or unclassified exceptions | OK | No bare `except:`. `(OSError, json.JSONDecodeError)` is labelled as a system exception (lines 66-70, 84-88) and `KeyError` as a business exception (lines 72-74). Each handler has a comment explaining why. |
| 5 | Files opened without `with` | OK | Both `open` calls use `with` (lines 24, 30), so the file always gets closed, even after an error. |
| 6 | Paths built from the current folder | OK | `FOLDER = os.path.dirname(os.path.abspath(__file__))` (line 10). USERS_FILE and LOG_FILE are both built from it. |
| 7 | Functions without a comment above them | OK | All six functions have a plain-language comment above them: load_users, save_users, get_login_count, get_login_page, run_login, list_users. |

## Issues

| Severity | File | Line | Check failed | Why it matters | Suggested fix |
|----------|------|------|--------------|----------------|---------------|
| - | - | - | None | - | - |

No issues found.

## Notes (not counted as issues)

- **Shape of user.json is not checked.** A wrong shape (for example, a count that is a string) would raise an error the bot does not catch. CLAUDE.md lists this as a known, deferred limitation, so it is not flagged.
- **Unreadable characters in user.json are not caught.** `open()` has no `encoding=` argument. On Windows, Python 3.14 then reads the file with the system code page. If the file contains a byte that code page can't decode, Python raises `UnicodeDecodeError`. That error is neither an `OSError` nor a `json.JSONDecodeError`, so neither handler catches it and the bot would crash instead of logging a system exception. To harden this (optional), pass `encoding="utf-8"` to both `open` calls and add `UnicodeDecodeError` to the system-exception tuples.
- **user.json is read twice in `run_login`.** It is read once inside `get_login_count` and again on line 61. This is harmless, but reading it once and reusing the dictionary would be simpler. It is a style point, not a checklist rule.

**Verdict: PASS (0 issues)**
