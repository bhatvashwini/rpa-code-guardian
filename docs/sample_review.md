# RPA Code Guardian review: 2026-11-30_1543

| File | Verdict |
| --- | --- |
| bad_example.py | FAIL |
| login.py | PASS |

## bad_example.py: FAIL

# RPA review: `login_bot/bad_example.py`

**Note:** This file is the project's deliberate test fixture. The issues below are expected, and the file should stay as it is.

| # | Severity | Line | Check failed | Why it matters | Suggested fix |
|---|----------|------|--------------|----------------|---------------|
| 1 | **Critical** | 4 | 1. Hardcoded password (`PASSWORD = "Admin@123"`) | Anyone who can read the code or the git history can see the password. Once it's committed, it stays in the history even if you delete it later. | Put it in a `.env` file that is never committed, and read it at runtime, e.g. `os.environ.get("BOT_PASSWORD")`. |
| 2 | **High** | 13 | 4. Bare `except:` and the exception isn't classified | A bare `except:` catches every error, including typos and Ctrl+C. It also doesn't say whether the failure is a business or system exception. And because the error is swallowed, line 15 `return count` then crashes with `UnboundLocalError` when the user isn't found. | Catch `KeyError` specifically. Treat it as a **business exception**: log at WARNING and return a safe value such as `None`. |
| 3 | **High** | 8 | 4. A missing or broken file isn't handled as a system exception | If `user.json` is missing or isn't valid JSON, the bot crashes with a raw traceback and nothing goes to the log. | Wrap the load in `try/except (FileNotFoundError, json.JSONDecodeError)` and log a **system exception** at ERROR. |
| 4 | **High** | 8 | 5. File opened without `with` | The file is never closed. If `json.load` fails, the file handle is left open, and in long-running bots these leaks add up. | `with open(path) as file:` closes the file automatically, even when an error happens. |
| 5 | **High** | 8 | 6. Path built from the current folder (`open("user.json")`) | The bot reads whichever `user.json` is in the folder it was started from, so it can pick up the wrong file (for example the root-level practice `user.json`). | Build the path from the script's folder: `os.path.join(os.path.dirname(os.path.abspath(__file__)), "user.json")`. |
| 6 | **Medium** | 14 | 2 and 3. `print("error")` instead of logging at the right level | Nothing is written to the log, the message doesn't say what went wrong, and there's no WARNING or ERROR level to tell a business exception from a system exception. | `logging.warning("Business exception: user '%s' not found", name)`. |
| 7 | **Medium** | 10 | 2. `print` used for a bot step | Printed output disappears when the bot runs unattended, so there's no audit trail. | `logging.info("Checking user %s", name)`. |
| 8 | **Low** | 7 | 7. No comment above the function | Readers have to work out what `check_user` does from the code. | Add a short plain-language comment such as `# Look up how many times a user has logged in.` |

**Verdict: FAIL (8 issues)**


## login.py: PASS

# RPA Review: `login_bot/login.py`

| Severity | File | Line | Check failed | Why it matters | Suggested fix |
|---|---|---|---|---|---|
| — | — | — | — | No issues found | — |

**Checklist results**

1. **Hardcoded passwords, keys or tokens: pass.** The file has no passwords, keys or tokens.
2. **`print` used for bot steps: pass.** Every bot step uses `logging`. The only `print` is the final message at line 103, which tells the user where the log file is. The rules allow that one.
3. **Log levels: pass.** The business exception (unknown user, `KeyError`) logs at `WARNING` (line 74). The system exceptions (`OSError` or `json.JSONDecodeError`) log at `ERROR` (lines 70 and 88).
4. **Bare `except:` or unclassified exceptions: pass.** Every `except` names the specific exceptions it catches, and a comment labels each one as business or system (lines 66–74 and 84–88).
5. **Files opened without `with`: pass.** Both file opens use `with`, so the file always gets closed (lines 24 and 30).
6. **Paths built from the current folder: pass.** `USERS_FILE` and `LOG_FILE` are built from the script's own folder: `FOLDER = os.path.dirname(os.path.abspath(__file__))` (lines 10–12).
7. **Functions without a comment above them: pass.** All six functions have a plain-language comment above them: `load_users`, `save_users`, `get_login_count`, `get_login_page`, `run_login` and `list_users`.

I didn't flag that `login.py` assumes `user.json` has the right shape. `CLAUDE.md` lists that as a known, deferred limitation.

**Verdict: PASS (0 issues)**

