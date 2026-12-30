#!/usr/bin/env bash
# Makes a clean clone ready for tests/run_all.joy, on Windows (Git Bash) and
# on Linux: the tools the suites need, the generated programs, and the
# compiler, built from the seed. On macOS and on Linux arm64 it makes only the
# generated programs: their compiler comes from another system.
#
# The tools go to joy-tools next to the project folder. Each download has a
# pinned SHA-256: bootstrap/fasm.sha256 and tests/wasm/tools.sha256. A tool
# that is there already is kept.
#
# With WASM_TOOLS=no it leaves out the WebAssembly tools, for a job without a suite
# of WASM_SUITES in tests/shards.joy.
#
# Usage: bash .github/setup.sh    (from any folder)
set -euo pipefail
cd "$(dirname "$0")/.."
tools=$(cd .. && pwd)/joy-tools
downloads=$tools/downloads
mkdir -p "$downloads" build/joyc

case $(uname) in
    Linux | Darwin) exe= python=python3 fasm=$tools/fasm/fasm ;;
    *) exe=.exe python=py fasm=$tools/fasm/FASM.EXE ;;
esac

# The generated programs that some suites compile.
$python tests/bench/gen_bench.py --name big10k --functions 670 > /dev/null
$python tests/bench/gen_bench.py --name big100k --functions 6700 > /dev/null
$python tests/bench/gen_real.py > /dev/null
case $(uname)-$(uname -m) in Darwin-* | Linux-aarch64) exit ;; esac

# get <url> <file>: downloads url as file, unless it is there. Python does it,
# because flatassembler.net refuses the TLS of curl on Windows Server.
get() {
    if [ -f "$2" ]; then return; fi
    for wait in 5 15 0; do
        $python -c 'import sys, urllib.request as r; r.urlretrieve(*sys.argv[1:])' "$1" "$2.part" && break
        sleep $wait
    done
    mv "$2.part" "$2"
}

# check <sha256> <file>: stops when file has another SHA-256.
check() { echo "$1 *$2" | sha256sum --check --quiet -; }

# fasm (TOOL-1).
if [ ! -f "$fasm" ]; then
    mkdir -p "$tools/fasm"
    if [ -z "$exe" ]; then
        get https://flatassembler.net/fasm-1.73.35.tgz "$downloads/fasm-1.73.35.tgz"
        tar -xzf "$downloads/fasm-1.73.35.tgz" -O fasm/fasm.x64 > "$fasm"
        chmod +x "$fasm"
    else
        get https://flatassembler.net/fasmw17335.zip "$downloads/fasmw17335.zip"
        $python -m zipfile -e "$downloads/fasmw17335.zip" "$tools/fasm"
    fi
fi
name=FASM.EXE
if [ -z "$exe" ]; then name=fasm.x64; fi
check "$(awk -v n="$name" '$2 == n { print $1 }' bootstrap/fasm.sha256)" "$fasm"

# The WebAssembly tools: run_wasm runs on Windows only.
if [ -n "$exe" ] && [ "${WASM_TOOLS:-yes}" = yes ]; then
    tr -d '\r' < tests/wasm/tools.sha256 | while read -r sha file url; do
        folder=$tools/${file%%-[0-9vw]*}
        if [ -d "$folder" ]; then continue; fi
        get "$url" "$downloads/$file"
        check "$sha" "$downloads/$file"
        mkdir -p "$folder"
        case $file in
            *.zip) $python -m zipfile -e "$downloads/$file" "$folder" ;;
            *) tar -xzf "$downloads/$file" -C "$folder" ;;
        esac
    done
fi

# The compiler, from the seed (docs/plan/bootstrap.md, "Running the chain").
if [ -z "$exe" ]; then
    "$fasm" -d "PROGRAM='joy0.asm'" src/seed/linux.asm build/joy0-start
    build/joy0-start build/chain.asm bootstrap/chain.joy
    "$fasm" -d "PROGRAM='build/chain.asm'" src/seed/linux.asm build/chain-start
    build/chain-start
else
    "$fasm" 'src\seed\joy0.asm' 'build\joy0-start.exe'
    build/joy0-start.exe 'build\chain.asm' 'bootstrap\chain.joy'
    "$fasm" 'build\chain.asm' 'build\chain.exe'
    build/chain.exe
fi
cp "build/chain/joy0$exe" "build/chain/joy1$exe" build/
cp "build/chain/b/joyc$exe" build/joyc/
