#!/bin/sh
# Install a pinned release archive in the runner's temporary directory.
set -eu
version=0.0.30
case "$(uname -sm)" in
  'Darwin arm64') target=macos-arm64; digest=302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed ;;
  'Linux x86_64') target=linux-x86_64; digest=634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab ;;
  'Linux aarch64') target=linux-arm64; digest=db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387 ;;
  *) echo 'No pinned Blood archive for this runner' >&2; exit 1 ;;
esac
case "$target" in
  linux-arm64)
    # The build runner is Ubuntu 24.04. The Ubuntu 22.04 jobs only run the artifacts.
    sudo apt-get update
    sudo apt-get install -y clang-18 lld-18
    export PATH="/usr/lib/llvm-18/bin:$PATH"
    printf '%s\n' /usr/lib/llvm-18/bin >> "$GITHUB_PATH"
    ;;
esac
compiler=$(clang --version)
printf '%s\n' "$compiler"
if [ "$target" = macos-arm64 ]; then
  major=$(printf '%s\n' "$compiler" | sed -n '1s/^Apple clang version \([0-9][0-9]*\)\..*/\1/p')
  if [ "${major:-0}" -lt 17 ]; then
    printf 'Blood %s requires Apple Clang 17 or newer on this macOS CI runner.\n' "$version" >&2
    exit 1
  fi
fi
archive="blood-$version-$target.tar.gz"
install="$RUNNER_TEMP/blood-$version"
cd "$RUNNER_TEMP"
curl -fsSL --retry 5 --retry-delay 5 -o "$archive" "https://github.com/anomalyco/blood/releases/download/v$version/$archive"
printf '%s  %s\n' "$digest" "$archive" | shasum -a 256 -c -
mkdir "$install"
tar -xzf "$archive" -C "$install"
[ -s "$install/std-store/sysroot.k2" ]
"$install/blood" --version
printf '%s\n' "$install" >> "$GITHUB_PATH"
printf 'AXI_BLOOD_INSTALL=%s\nBLOOD_CACHE_DIR=%s\nBLOOD_TOOLCHAIN=%s\n' \
  "$install" "$RUNNER_TEMP/blood-cache" "$version" >> "$GITHUB_ENV"
