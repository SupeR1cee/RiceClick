#!/bin/bash
# Local checks. Test models use a loopback server and synthetic credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
app="${1:-$PWD/build/RiceClick.app}"
export RICE_BIN="$app/Contents/MacOS"
[[ -x "$RICE_BIN/RiceClick" ]] || { echo "Build the app first."; exit 1; }
codesign --verify --deep --strict "$app"
python3 scripts/verify-runtime.py "$app"
python3 tests/branding.py "$app"
python3 tests/release_feed.py
swift tests/Artwork.swift "$app"
"$RICE_BIN/RiceClick" --self-test
python3 tests/loopback.py
for test in safety scenarios recipes integration; do
    python3 -u "tests/$test.py"
done
# Opt in if the test Mac has Rosetta. No installation is triggered by default.
if [[ "${RICE_TEST_INTEL:-0}" == 1 && "$(uname -m)" = arm64 ]]; then
    arch -x86_64 "$RICE_BIN/RiceClick" --self-test
    export RICE_INTEL=1
    for test in safety scenarios recipes integration;do
        python3 -u "tests/$test.py"
    done
fi
echo 'All requested checks passed.'
