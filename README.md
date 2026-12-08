# RPA Code Guardian

An RPA developer using Claude Code to build a simulated login bot and an AI review system that enforces RPA best practices.

## Why I built it

I've spent 8 years in software testing and 4 in RPA, so I wanted to see whether an AI agent could hold code to the same standards I would.

RPA bots usually run unattended. If a bot fails at 3 a.m., the log is often the only evidence of what went wrong. That makes a few habits non-negotiable in RPA work:

- **Log every step** at the right level, so an operator can follow what the bot did.
- **Keep business exceptions and system exceptions apart.** A business exception is valid data that breaks a rule, such as an unknown user, and the bot should log it and move on. A system exception is broken setup, such as a missing or corrupt file, and someone needs to fix the environment.
- **Never hardcode secrets.** Credentials belong in a `.env` file or a vault, not in code or git history.

Code reviews often miss these rules. This project applies agentic AI to that problem: the team's rules are written down once, and Claude Code reviews every bot against them, from the chat or as an automated batch job.

## What's inside

| Component | What it does | Claude Code concept |
| --- | --- | --- |
| **Login bot** (`login_bot/login.py`) | Simulates a login flow: looks up a user's login count, picks the right login page, updates the count and logs every step. Unknown users are handled as business exceptions, and a missing or broken data file as a system exception. | Code written and refined with an AI pair programmer |
| **`CLAUDE.md`** | The team's coding rules: logging, exception types, path handling, no hardcoded secrets, comments above every function. | Project memory: instructions Claude follows in every session |
| **`/rpa-review` skill** (`.claude/skills/rpa-review/`) | A 7-point RPA checklist. It reports each issue with severity, line number, why it matters and a suggested fix, then ends with a PASS or FAIL verdict. | Skills: reusable, on-demand workflows |
| **`rpa-reviewer` subagent** (`.claude/agents/rpa-reviewer.md`) | Runs the same checklist in its own context, with read-only tools (Read, Grep, Glob), so it can report problems but never change code. | Subagents with restricted tool permissions |
| **Delete-blocking hook** (`.claude/hooks/block_delete.py`) | Runs before every terminal command Claude tries to run, and blocks file-deleting commands (`rm`, `del`, `Remove-Item` and others) in both Bash and PowerShell. | Hooks: guardrails that code enforces, not just instructions |
| **`review_all.py`** | Reviews every bot file without a chat window. Each review comes back as structured JSON (`verdict`, `issue_count`, `report`) checked against a schema, so the verdict is read from a field, not guessed from the report text. It writes one combined Markdown report with an issue count per file and exits with code 1 if any file needs attention, so a scheduler or CI pipeline can act on the result. | Headless mode (`claude -p`) with structured output for automation |
| **`bad_example.py`** | Deliberately bad bot code, kept as a test fixture to prove the reviewer catches real problems. Its password is fake. | Testing an AI reviewer against a known answer |

All data in this repo is fake.

## How to run

**Prerequisites:** Python 3.14 and [Claude Code](https://claude.com/claude-code) installed and signed in. The bot code uses the Python standard library only. The tests need pytest, a dev-only tool listed in `requirements-dev.txt`:

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

**1. Run the login bot**

```
python login_bot/login.py
```

The bot writes its log to `login_bot/bot.log`. Running it adds 1 to the login counts in `login_bot/user.json`, so restore the seed data afterwards:

```
git checkout -- login_bot/user.json
```

**2. Review code with the skill.** In a Claude Code session in this folder:

```
/rpa-review login_bot/login.py
```

With no file named, it reviews every `.py` file in `login_bot/`.

**3. Review code with the read-only subagent.** In a Claude Code session, ask:

```
Use the rpa-reviewer subagent to review login_bot/bad_example.py
```

**4. Run the batch review**

```
python review_all.py
python review_all.py <folder>
```

With no folder named, it reviews `login_bot`. A folder name is read relative to the repo folder, so the command works from any directory. It writes a timestamped report to `reports/` and a run log to `reports/review_all.log`. The run log also records what each review cost.

The exit code tells a scheduler or CI pipeline what happened:

- **0**: every file passed.
- **1**: at least one file needs attention.
- **2**: the run is invalid. Either nothing was reviewed, because the folder is missing, can't be read or has no `.py` files (the report says NO FILES REVIEWED), or at least one file's review could not run, for example because `claude` is not installed or timed out (that file's verdict is NOT RUN, and the per-file report is still written). A file is also marked NOT RUN when Claude's output can't be trusted: it isn't valid JSON, it reports an error, a field is missing or has the wrong type, or it contradicts itself (PASS with issues, or FAIL with 0 issues). Code 2 wins over code 1, because a run that didn't check everything can't be trusted.

Because `bad_example.py` is meant to fail, a full run currently exits with 1.

## Results

A sample report from `review_all.py` is saved at **[docs/sample_review.md](docs/sample_review.md)**. (The `reports/` folder is gitignored, so this copy is the published example.)

| File | Verdict | Summary |
| --- | --- | --- |
| `bad_example.py` | **FAIL**, 8 issues | 1 Critical: a hardcoded password. 4 High: a bare `except:` that also causes an `UnboundLocalError` crash, an unhandled missing or broken file, a file opened without `with`, and a path built from the current folder. 2 Medium: `print` used instead of logging. 1 Low: a function with no comment. |
| `login.py` | **PASS**, 0 issues | All 7 checks pass. The reviewer also correctly skipped the user.json shape limitation, which `CLAUDE.md` documents as known and deferred. |

## What I learned

**The reviewer found a real crash bug in AI-written code.** The first version of the login bot treated only a *missing* `user.json` as a system exception. A *corrupted* file raised `json.JSONDecodeError`, which nothing caught, so the bot crashed with a raw traceback and wrote nothing useful to the log. That is exactly the failure an unattended bot can't afford. I fixed it by treating broken JSON as a system exception too, and later widened the check to `OSError` to cover permission and disk errors. Lesson: AI-generated code needs review, and an AI reviewer with clear rules is a good first line.

**Testing the hook showed a gap.** The delete-blocking hook first matched only Claude's Bash tool. When I tested it on Windows, delete commands sent through PowerShell went straight past it. Changing the matcher to `Bash|PowerShell` closed the gap. Lesson: a guardrail you haven't tried to break isn't a guardrail yet.

**AI reviews are not deterministic.** Reviewing the same file twice can change the wording, the severity of some findings, and occasionally which issues appear. So the AI's report is input for a human to triage, not a final ruling. The fixed checklist, severity scale and PASS/FAIL verdict format keep the runs comparable.

## Known limitations

- **`user.json` shape isn't validated.** The bot assumes the file maps names to whole numbers. Validating that is deferred, and it's recorded in `CLAUDE.md` so reviewers don't flag it.
- **The hook checks command words, not intent.** A delete done another way, such as through a Python one-liner, wouldn't be caught. It's one layer of protection, alongside Claude Code's permission prompts, not a complete wall.

## Author

**Ashwini Bhat** · [LinkedIn](https://www.linkedin.com/in/ashwini-bhat-6811394)
