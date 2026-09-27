"""addressable — has Claude label each block of its replies with a short
session-unique reference, so the user can point at a block by typing it.

Claude writes the labels itself; the hooks only add context, never replace
display output, so they cannot collide with other plugins' hooks.

Two entry points, selected by argv[1]:
  session  SessionStart hook     — injects the labelling directive
  prompt   UserPromptSubmit hook — injects this turn's label prefix
"""

import json
import os
import re
import sys
import tempfile

ALPHA = "abcdefghjkmnpqrstuvwxyz"

DIRECTIVE = """\
[addressable] Label every block of each reply you write to the user, so they can point at it.

- Blocks: each header, paragraph, list item, table, code block and blockquote.
- Label: the turn's prefix (given each turn as "[addressable] label prefix for this turn: k") plus a block number counting from 0 through the whole turn — k0, k1, k2 … Keep counting across text written between tool calls in the same turn.
- Placement: inline code at the start of the block's text — after "# " for a header, after the list marker (and any "[ ]" checkbox) for a list item, after "> " for a blockquote. For a code block or table, put the label alone on the line directly above it.
- Example: "# `k0` Cause" then "`k1` The hook reads the bare name." then "- `k2` First step".
- A label the user types refers to the block you gave that label; find it in your earlier replies. If you rewrite that block, give the new version the same label instead of a new number.
- Labels are for the user's screen only: never put them in files, commit messages, tool inputs or subagent prompts."""


def prefix_at(n):
    if n < 23:
        return ALPHA[n]
    m = n - 23
    return ALPHA[(m // 23) % 23] + ALPHA[m % 23]


def sanitize(s):
    return re.sub(r"[^A-Za-z0-9_-]", "_", s) or "_"


def state_dir():
    d = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(
        os.environ.get("TMPDIR") or tempfile.gettempdir(), "addressable"
    )
    os.makedirs(d, exist_ok=True)
    return d


def load_next(path):
    try:
        with open(path) as f:
            return int(json.load(f)["next"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def save_next(path, n):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(fd, "w") as f:
        json.dump({"next": n}, f)
    os.replace(tmp, path)


def _context(event, text):
    return {
        "hookSpecificOutput": {
            "hookEventName": event,
            "additionalContext": text,
        }
    }


def handle_session(payload):
    return _context("SessionStart", DIRECTIVE)


def handle_prompt(payload):
    try:
        session_id = sanitize(str(payload["session_id"]))
    except KeyError:
        return None
    path = os.path.join(state_dir(), f"{session_id}.json")
    n = load_next(path)
    save_next(path, n + 1)
    return _context(
        "UserPromptSubmit",
        f"[addressable] label prefix for this turn: {prefix_at(n)}",
    )


def main(argv):
    try:
        op = argv[1]
        payload = json.loads(sys.stdin.read())
        if op == "session":
            result = handle_session(payload)
        elif op == "prompt":
            result = handle_prompt(payload)
        else:
            result = None
        if result is not None:
            print(json.dumps(result))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
