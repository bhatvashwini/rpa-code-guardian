# Hook script: runs before every terminal command Claude wants to run.
# It blocks commands that delete files, so nothing is removed by accident.
import json
import sys

# Claude Code sends details about the command as JSON on standard input.
data = json.load(sys.stdin)
command = data.get("tool_input", {}).get("command", "")

# Commands that delete files, in Bash and in Windows PowerShell.
blocked_commands = ["rm", "rmdir", "del", "unlink", "Remove-Item"]

# Check each word of the command against the blocked list.
for word in command.split():
    if word in blocked_commands:
        # Writing to stderr sends this message back to Claude.
        print("Blocked by hook: deleting files is not allowed. Ask the user to delete it manually.", file=sys.stderr)
        sys.exit(2)

# Exit code 0 means "allowed": the command continues as normal.
sys.exit(0)