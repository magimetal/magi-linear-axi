#!/bin/sh
# Install a pinned release archive in the runner's temporary directory.
set -eu
version=0.0.29
case "$(uname -sm)" in
  'Darwin arm64') target=macos-arm64; digest=f9d08c66232ecf20ac9b57653e9556fd1f21e956e72cae2ba7cf829e303e7e86 ;;
  'Linux x86_64') target=linux-x86_64; digest=9b79537d6096747979ea1d63d92a14aacd4a041ab8e1b4c6e8e74329ab421083 ;;
  'Linux aarch64') target=linux-arm64; digest=7d89c373b932ae318c022644e7101fa9a2cd792ff293e76012c19abcc5b51025 ;;
  *) echo 'No pinned Blood archive for this runner' >&2; exit 1 ;;
esac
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
