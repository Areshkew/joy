#!/bin/bash
# run.sh <mach-o> [args...]: runs a macOS arm64 program on Linux x64, or in WSL,
# under qemu-aarch64 and loader.c (README.md). The first run builds the
# loader in tests/work/macos.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="$here/../work/macos"
bin="$work/loader"
old() { [ ! -x "$bin" ] || [ "$here/loader.c" -nt "$bin" ] || [ "$here/apple.h" -nt "$bin" ]; }
if old; then
  mkdir -p "$work"
  exec 9> "$work/lock"
  flock 9       # the runners start many programs at once
  if old; then
    TMPDIR="$work" aarch64-linux-gnu-gcc -O1 -g -Wall -Wno-format-truncation -U_FORTIFY_SOURCE -static-pie -Wl,--no-warnings -o "$bin.new" "$here/loader.c" -lm || exit 125
    mv -f "$bin.new" "$bin"
  fi
  exec 9>&-
fi
# neoverse-v1 without SVE is the model nearest to an M1 (Armv8.4); "max" would accept instructions that no Mac has.
qemu="/usr/bin/qemu-aarch64 -cpu neoverse-v1,sve=off,pauth-impdef=on"
if [ "$1" = --where ]; then printf '%s\n' "$qemu" "$bin"; exit; fi     # for tests/kit/wsl_agent.c, which does the rest itself
ulimit -c 0
export MACLOADER_QEMU="$qemu" MACLOADER_BIN="$bin"
exec $qemu ${MACLOADER_GDB:+-g "$MACLOADER_GDB"} "$bin" "$@"
