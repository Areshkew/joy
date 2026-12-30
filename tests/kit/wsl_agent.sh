#!/bin/bash
# wsl_agent.sh: starts the agent (wsl_agent.c) that wsl_windows.joy talks to. The first
# start, and one after a change of the C file, builds it in tests/work/wsl. The name of
# the program has the hash of the C file: a runner never gets the agent of another text,
# and none replaces a program that runs.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="$here/../work/wsl"
sum="$(sha256sum < "$here/wsl_agent.c")"
bin="$work/agent-${sum:0:16}"
if [ ! -x "$bin" ]; then
  mkdir -p "$work"
  # One runner builds it, and the others wait: a program that another one replaces does not start.
  exec 9> "/tmp/joy-agent-$UID-${sum:0:16}"
  flock 9
  if [ ! -x "$bin" ]; then
    TMPDIR="$work" gcc -O2 -Wall -o "$bin.$$" "$here/wsl_agent.c" && mv "$bin.$$" "$bin" || exit 125
  fi
  exec 9>&-
fi
exec "$bin"
