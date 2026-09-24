"""addressable — labels each block of Claude's replies with a short
session-unique reference on display, and resolves labels the user types
back into pointers for Claude.

Two entry points, selected by argv[1]:
  display  MessageDisplay hook  — reads a chunk payload on stdin
  prompt   UserPromptSubmit hook — reads a prompt payload on stdin
"""

import sys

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


def main(argv):
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
