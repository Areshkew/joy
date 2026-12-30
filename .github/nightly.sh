#!/usr/bin/env bash
# The tests with random programs, with more of them and with other seeds each
# day than in tests/run_all.joy, and the tests with real C libraries. All of
# them run, also after one that fails. A failure names the seed of its program:
# run the test again with that --seed and --count 1.
#
# Usage: bash .github/nightly.sh <joyc> [<seed>]    (the seed is the date when not given)
cd "$(dirname "$0")/.."
joyc=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
seed=${2:-$(date -u +%Y%m%d)0000}
failed=
part=1
case $(uname) in Linux | Darwin) ;; *) part=4 ;; esac      # a new .exe starts slowly
mkdir -p tests/work/nightly

# run <test> [option ...]: builds the test, which is faster than "joyc run" here, and runs it.
run() {
    local start=$SECONDS name=${1##*/}
    local exe=tests/work/nightly/${name%.joy}.exe
    echo "== $*"
    { "$joyc" build --optimize -o "$exe" "$1" && "$exe" --joyc "$joyc" "${@:2}"; } || failed="$failed $name"
    echo "   $((SECONDS - start)) s"
}

run tests/joyc/check_c.joy --seed $seed --count $((1000 / part))
run tests/joyc/check_steps.joy --seed $seed --count $((300 / part))
run tests/joyc/check_opt.joy --seed $seed --count $((20 / part))
run tests/joyc/check_loops.joy --seed $seed --count $((200 / part))
run tests/joyc/check_vectors.joy --seed $seed --count $((400 / part))
run tests/joyc/meta_fuzz.joy --seed $seed --count $((2000 / part)) --warm-seed $seed
run tests/joyc/shuffle.joy --seed $seed --seeds 10 --warm-seed $seed
run tests/abi/run_abi.joy --seed $seed --count 5000 --varargs 1000
run tests/abi/run_abi.joy --seed $seed --count 5000 --varargs 1000 --optimize
run tests/link/run_link.joy --seed $seed --damaged 3000
run tests/libraries/run_libraries.joy
if [ $part = 4 ]; then
    run tests/joyc/check_asm.joy --seed $seed --count 100000
    # All that joyc warm does in the suites, also without it: both must give the same (tests/kit/warm.joy).
    run tests/joyc/check_warm.joy --seed $seed
    run tests/joyc/run_joy2.joy --warm-seed $seed
    run tests/joyc/run_joy2.joy --warm-seed $seed --debugger
    run tests/joyc/run_joy2.joy --warm-seed $seed --optimize --cpu x86-64-v3 tests/joy2/lang
    run tests/joyc/run_steps.joy --warm-seed $seed
    for target in linux-x64 linux-arm64 macos-arm64; do
        run tests/joyc/run_joy2.joy --warm-seed $seed --target $target --build-only
        run tests/joyc/run_joy2.joy --warm-seed $seed --target $target --build-only --debugger
        run tests/joyc/run_steps.joy --warm-seed $seed --target $target --build-only --each
    done
    run tests/joyc/run_suites.joy --warm-seed $seed --joy1
    run tests/joyc/run_suites.joy --warm-seed $seed --tests tests/joy1
    run tests/joyc/ir_check.joy --warm-seed $seed
    run tests/editor/check_problems.joy --warm-seed $seed
    run tests/editor/check_grammar.joy --warm-seed $seed
    run tests/abi/run_abi.joy --seed $seed --count 5000 --varargs 1000 --target wasm32-wasi
    run tests/link/run_link.joy --seed $seed --damaged 3000 --target wasm32-wasi
    run tests/libraries/run_libraries.joy --target wasm32-wasi
fi

if [ -n "$failed" ]; then
    echo "nightly, seed $seed: failed:$failed"
    exit 1
fi
echo "nightly, seed $seed: all passed"
