"""addressable — labels each block of Claude's replies with a short
session-unique reference on display, and resolves labels the user types
back into pointers for Claude.

Two entry points, selected by argv[1]:
  display  MessageDisplay hook  — reads a chunk payload on stdin
  prompt   UserPromptSubmit hook — reads a prompt payload on stdin
"""

import fcntl
import json
import os
import re
import shutil
import sys
import tempfile
from collections import namedtuple

ALPHA1 = "abcdefghjkmnpqrstuvwxyz"
ALPHA2 = "0123456789" + ALPHA1
SKIP = frozenset(
    (
        "am an as at be by do go he hi if in is it me my no of oh ok on or "
        "so to up us we "
        "ai ci cd cp db gh id ip js ls mv os pr py qa rm rs ts ui ux vm"
    ).split()
)


def label_at(n):
    if n < 759:
        return ALPHA1[n // 33] + ALPHA2[n % 33]
    m = n - 759
    return ALPHA1[m // 1089] + ALPHA2[(m // 33) % 33] + ALPHA2[m % 33]


def allocate(state):
    n = state["next"]
    label = label_at(n)
    while label[:2] in SKIP:
        n += 1
        label = label_at(n)
    state["next"] = n + 1
    return label


def new_state():
    return {"next": 0, "msg_seq": 0, "labels": {}}


def sanitize(s):
    return re.sub(r"[^A-Za-z0-9_-]", "_", s) or "_"


def state_dir():
    d = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(
        os.environ.get("TMPDIR") or tempfile.gettempdir(), "addressable"
    )
    os.makedirs(d, exist_ok=True)
    return d


def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return new_state()


def save_state(path, state):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(fd, "w") as f:
        json.dump(state, f)
    os.replace(tmp, path)


Block = namedtuple("Block", "kind start end line col own_line")

_FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
_BLANK_RE = re.compile(r"^\s*$")
_HR_RE = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
_HEADER_RE = re.compile(r"^#{1,6} ")
_TABLE_RE = re.compile(r"^\|")
_BLOCKQUOTE_RE = re.compile(r"^> ")
_BLOCKQUOTE_CONT_RE = re.compile(r"^>( |$)")
_LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)]) ")
_TASK_RE = re.compile(r"^\[[ xX]\][ \t]?")


def _indent_len(s):
    return re.match(r"^\s*", s).end()


def _fence_close(lines, start, token):
    """Return the index one past the closing fence line, or end of text."""
    n = len(lines)
    j = start
    while j < n:
        if lines[j].strip().startswith(token):
            return j + 1
        j += 1
    return n


def parse_blocks(lines):
    blocks = []
    n = len(lines)
    i = 0
    while i < n:
        line = lines[i]

        m = _FENCE_RE.match(line)
        if m:
            end = _fence_close(lines, i + 1, m.group(2))
            blocks.append(Block("code block", i, end, i, 0, True))
            i = end
            continue

        if _BLANK_RE.match(line):
            i += 1
            continue

        if _HR_RE.match(line):
            i += 1
            continue

        m = _HEADER_RE.match(line)
        if m:
            blocks.append(Block("header", i, i + 1, i, m.end(), False))
            i += 1
            continue

        if _TABLE_RE.match(line):
            j = i
            while j < n and _TABLE_RE.match(lines[j]):
                j += 1
            blocks.append(Block("table", i, j, i, 0, True))
            i = j
            continue

        if _BLOCKQUOTE_RE.match(line):
            j = i
            while j < n and _BLOCKQUOTE_CONT_RE.match(lines[j]):
                j += 1
            blocks.append(Block("blockquote", i, j, i, 2, False))
            i = j
            continue

        m = _LIST_RE.match(line)
        if m:
            marker_indent = len(m.group(1))
            col = m.end()
            tm = _TASK_RE.match(line[col:])
            if tm:
                col += tm.end()
            j = i + 1
            while j < n:
                cur = lines[j]
                if _BLANK_RE.match(cur):
                    break
                fm = _FENCE_RE.match(cur)
                if fm:
                    j = _fence_close(lines, j + 1, fm.group(2))
                    continue
                if _LIST_RE.match(cur):
                    break
                if _indent_len(cur) <= marker_indent:
                    break
                j += 1
            blocks.append(Block("list item", i, j, i, col, False))
            i = j
            continue

        # paragraph: consecutive non-blank lines not matching rows 1, 3-7
        j = i
        while j < n:
            cur = lines[j]
            if (
                _BLANK_RE.match(cur)
                or _FENCE_RE.match(cur)
                or _HR_RE.match(cur)
                or _HEADER_RE.match(cur)
                or _TABLE_RE.match(cur)
                or _BLOCKQUOTE_RE.match(cur)
                or _LIST_RE.match(cur)
            ):
                break
            j += 1
        blocks.append(
            Block("paragraph", i, j, i, _indent_len(lines[i]), False)
        )
        i = j
    return blocks


_MARKER_RE = re.compile(r"^\{([a-z][0-9a-z]{1,2})\}[ \t]?")
_OWN_MARKER_FULL_RE = re.compile(r"^\{([a-z][0-9a-z]{1,2})\}$")


def head_of(block, lines):
    block_lines = list(lines[block.start : block.end])
    if block.kind == "code block":
        token = _FENCE_RE.match(lines[block.start]).group(2)
        has_close = len(block_lines) > 1 and block_lines[-1].strip().startswith(
            token
        )
        block_lines = block_lines[1:-1] if has_close else block_lines[1:]
    elif block.kind == "table":
        block_lines = block_lines[:1]
    elif block.kind == "blockquote":
        block_lines = [_BLOCKQUOTE_CONT_RE.sub("", l) for l in block_lines]
    text = " ".join(block_lines)
    if block.kind == "header":
        text = re.sub(r"^#{1,6} ", "", text)
    elif block.kind == "list item":
        text = re.sub(r"^(\s*)([-*+]|\d+[.)]) ", "", text)
    text = re.sub(r"[`*_|]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    words = text.split(" ") if text else []
    return " ".join(words[:10])


def label_message(text, state):
    state["msg_seq"] += 1
    msg_seq = state["msg_seq"]
    had_nl = text.endswith("\n")
    lines = text.splitlines()
    blocks = parse_blocks(lines)
    if not blocks:
        return text

    # Which own-line blocks are immediately preceded by a lone {xx}
    # marker paragraph, structurally, regardless of whether the label
    # turns out reusable. That paragraph's fate is decided entirely by
    # the fusion check below, never as an independent inline occurrence.
    fusion_source = set()
    for k in range(len(blocks)):
        b = blocks[k]
        if b.own_line and k > 0:
            p = blocks[k - 1]
            if (
                p.kind == "paragraph"
                and p.end - p.start == 1
                and p.end == b.start
                and _OWN_MARKER_FULL_RE.match(lines[p.start].strip())
            ):
                fusion_source.add(k - 1)

    # A revision marker may only reuse its label once per message — a
    # repeat (own-line or inline) is treated as unknown, so the same
    # label is never issued to two blocks at once.
    used = set()
    fused = {}
    inline_reuse = {}
    consumed = set()
    for k in range(len(blocks)):
        b = blocks[k]
        if b.own_line and (k - 1) in fusion_source:
            mm = _OWN_MARKER_FULL_RE.match(lines[blocks[k - 1].start].strip())
            if mm.group(1) in state["labels"] and mm.group(1) not in used:
                fused[k] = mm.group(1)
                consumed.add(k - 1)
                used.add(mm.group(1))
        elif not b.own_line and k not in fusion_source:
            m = _MARKER_RE.match(lines[b.line][b.col :])
            if (
                m
                and m.group(1) in state["labels"]
                and m.group(1) not in used
            ):
                inline_reuse[k] = m.group(1)
                used.add(m.group(1))

    work_lines = list(lines)
    out = []
    pos = 0
    for k, b in enumerate(blocks):
        while pos < b.start:
            out.append(work_lines[pos])
            pos += 1
        if k in consumed:
            pos = b.end
            continue
        if b.own_line:
            label = fused.get(k) or allocate(state)
            indent = re.match(r"^\s*", lines[b.start]).group()
            state["labels"][label] = {
                "msg": msg_seq,
                "kind": b.kind,
                "head": head_of(b, lines),
            }
            out.append(indent + "`" + label + "`")
            out.extend(work_lines[b.start : b.end])
        else:
            raw = lines[b.line]
            if k in inline_reuse:
                label = inline_reuse[k]
                m = _MARKER_RE.match(raw[b.col :])
                work_lines[b.line] = raw[: b.col] + raw[b.col + m.end() :]
            else:
                label = allocate(state)
            state["labels"][label] = {
                "msg": msg_seq,
                "kind": b.kind,
                "head": head_of(b, work_lines),
            }
            first = (
                work_lines[b.line][: b.col]
                + "`"
                + label
                + "` "
                + work_lines[b.line][b.col :]
            )
            out.append(first)
            out.extend(work_lines[b.start + 1 : b.end])
        pos = b.end
    while pos < len(lines):
        out.append(work_lines[pos])
        pos += 1

    result = "\n".join(out)
    if had_nl:
        result += "\n"
    return result


def _display_output(content):
    return {
        "hookSpecificOutput": {
            "hookEventName": "MessageDisplay",
            "displayContent": content,
        }
    }


def _fail_open(msg_dir):
    try:
        names = sorted(
            (n for n in os.listdir(msg_dir) if n.endswith(".part")),
            key=lambda n: int(n[: -len(".part")]),
        )
        content = ""
        for n in names:
            with open(os.path.join(msg_dir, n)) as f:
                content += f.read()
        shutil.rmtree(msg_dir, ignore_errors=True)
        return _display_output(content)
    except Exception:
        return None


def _bump_msg_seq(base, session_id):
    # A final chunk was shown to the user even though it fell back to
    # fail-open before reaching label_message. Count it anyway, so later
    # "N back" pointers still match what was actually on screen.
    try:
        lock_path = os.path.join(base, f"{session_id}.lock")
        with open(lock_path, "a") as lockf:
            fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
            try:
                state_path = os.path.join(base, f"{session_id}.json")
                state = load_state(state_path)
                state["msg_seq"] += 1
                save_state(state_path, state)
            finally:
                fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)
    except Exception:
        pass


def handle_display(payload):
    try:
        session_id = sanitize(str(payload["session_id"]))
        message_id = sanitize(str(payload["message_id"]))
        index = payload["index"]
        final = payload["final"]
        delta = payload["delta"]
    except KeyError:
        return None

    base = state_dir()
    msg_dir = os.path.join(base, session_id, message_id)

    try:
        os.makedirs(msg_dir, exist_ok=True)
        with open(os.path.join(msg_dir, f"{index}.part"), "w") as f:
            f.write(delta)
    except Exception:
        if not final:
            return None
        _bump_msg_seq(base, session_id)
        return _fail_open(msg_dir)

    if not final:
        return _display_output("")

    try:
        parts = []
        for i in range(index + 1):
            with open(os.path.join(msg_dir, f"{i}.part")) as f:
                parts.append(f.read())
        text = "".join(parts)

        lock_path = os.path.join(base, f"{session_id}.lock")
        with open(lock_path, "a") as lockf:
            fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
            try:
                state_path = os.path.join(base, f"{session_id}.json")
                state = load_state(state_path)
                labelled = label_message(text, state)
                save_state(state_path, state)
            finally:
                fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)

        shutil.rmtree(msg_dir, ignore_errors=True)
        return _display_output(labelled)
    except Exception:
        _bump_msg_seq(base, session_id)
        return _fail_open(msg_dir)


_TOKEN_RE = re.compile(
    r"(?<![0-9A-Za-z_])([A-Za-z][0-9A-Za-z]{1,2})(?![0-9A-Za-z_])"
)


def format_pointer(label, entry, msg_seq):
    n = msg_seq - entry["msg"]
    where = "your last message" if n == 0 else f"your message {n} back"
    return (
        f'[addressable] {label} = {entry["kind"]} in {where}, '
        f'starting "{entry["head"]}…". If you revise this block, '
        f"begin the new version with {{{label}}}."
    )


def handle_prompt(payload):
    try:
        session_id = sanitize(str(payload["session_id"]))
        prompt = payload["prompt"]
    except KeyError:
        return None

    state_path = os.path.join(state_dir(), f"{session_id}.json")
    if not os.path.exists(state_path):
        return None
    state = load_state(state_path)

    labels = []
    for m in _TOKEN_RE.finditer(prompt):
        label = m.group(1).lower()
        if label in state["labels"] and label not in labels:
            labels.append(label)
    if not labels:
        return None

    lines = [
        format_pointer(label, state["labels"][label], state["msg_seq"])
        for label in labels
    ]
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "\n".join(lines),
        }
    }


def main(argv):
    try:
        op = argv[1]
        payload = json.loads(sys.stdin.read())
        if op == "display":
            result = handle_display(payload)
        elif op == "prompt":
            result = handle_prompt(payload)
        else:
            result = None
        if result is not None:
            print(json.dumps(result))
        # Opt-in trace: touch <state>/debug to log every call's input and output.
        if os.path.exists(os.path.join(state_dir(), "debug")):
            with open(os.path.join(state_dir(), "debug.log"), "a") as f:
                f.write(json.dumps({"op": op, "in": payload, "out": result}) + "\n")
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
