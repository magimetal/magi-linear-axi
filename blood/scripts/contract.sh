#!/bin/sh
# Runs the Rust integration tests, unchanged, against the Blood binary.
# The tests are built in their own target directory, so the Rust build output stays as it is.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
root=$(cd "$here/.." && pwd)
work="$here/build/contract"
mkdir -p "$here/build"

cd "$here"
blood build axi.main -o "$here/build/magi-linear-axi"

cd "$root"
export CARGO_TARGET_DIR="$work"
tests=$(cargo test --locked --test integration --no-run --message-format=json 2>"$here/build/contract.log" |
  sed -n 's/.*"name":"integration".*"executable":"\([^"]*\)".*/\1/p' | tail -1)
[ -n "$tests" ] || { cat "$here/build/contract.log" >&2; exit 1; }

# A new file, not an overwrite: macOS refuses a signed program whose file was changed in place.
rm -f "$work/debug/magi-linear-axi"
cp "$here/build/magi-linear-axi" "$work/debug/magi-linear-axi"
cmp "$here/build/magi-linear-axi" "$work/debug/magi-linear-axi"
env -u LINEAR_API_KEY -u LINEAR_API_URL -u LINEAR_WORKSPACE \
  "CARGO_BIN_EXE_magi-linear-axi=$work/debug/magi-linear-axi" "$tests" "$@"
cmp "$here/build/magi-linear-axi" "$work/debug/magi-linear-axi"
