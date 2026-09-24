"""addressable — labels each block of Claude's replies with a short
session-unique reference on display, and resolves labels the user types
back into pointers for Claude.

Two entry points, selected by argv[1]:
  display  MessageDisplay hook  — reads a chunk payload on stdin
  prompt   UserPromptSubmit hook — reads a prompt payload on stdin
"""

import sys


def main(argv):
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
