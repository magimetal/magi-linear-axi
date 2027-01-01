# magi-linear-axi in Blood

Experimental second implementation of `magi-linear-axi`, written in [Blood](https://blood-lang.org). The Rust crate in the repository root stays the supported version. Nothing in this directory is part of the crates.io package.

> **Do not use in production.** Blood is pre-alpha, and its TLS and cryptography are unaudited. This program sends your Linear API key over that TLS. It uses Blood’s first-party AWS-LC binding and requires TLS 1.3.

## Download

Prereleases have tags that start with `blood-v` on the [releases page](https://github.com/magimetal/magi-linear-axi/releases).

| File ending | Needs |
|---|---|
| `macos-arm64` | macOS 15 or later on Apple silicon |
| `linux-x86_64`, `linux-arm64` | glibc 2.34 or later (for example Ubuntu 22.04) |

```sh
version=0.2.4-alpha.1
target=macos-arm64
url=https://github.com/magimetal/magi-linear-axi/releases/download/blood-v$version
curl -fLO "$url/magi-linear-axi-blood-$version-$target.tar.gz"
curl -fLO "$url/SHA256SUMS.txt"
shasum -a 256 --ignore-missing -c SHA256SUMS.txt
tar -xzf "magi-linear-axi-blood-$version-$target.tar.gz"
"./magi-linear-axi-blood-$version-$target/magi-linear-axi" --help
```

The `blood-v0.2.4-alpha.1` archives above contain the Blood 0.0.22 notices.
New release archives built from this checkout include the Blood 0.0.30 notices
and the license files from the pinned native archive (AWS-LC 5.19.0 and bundled
Argon2 20190702).

The macOS program is not notarized by Apple, so macOS can block it when a browser downloads it. The program has the same name as the Rust one: if both are in `PATH`, the first one runs.

## Build and run

Needs Blood 0.0.30. Use Apple Clang 17+ (Xcode 26 or later) or upstream Clang 18+
on macOS arm64, Clang 18+ on Linux arm64, and Clang 16+ on Linux x86-64. Set
`BLOOD_CC` if the default compiler is too old. On Debian 12 arm64, install
`clang-19` and `lld-19` and use `BLOOD_CC=clang-19`.

`package.blood` pins the compiler and `package.lock` pins the packages. Blood fetches the pinned, static AWS-LC archive and checks its SHA-256. The CLI does not link against system OpenSSL.

Release CI builds Linux programs on Ubuntu 24.04 and uses `scripts/cc-linux.sh`
to omit packed relative relocations. It checks for glibc symbols newer than
2.34 and runs the resulting archives on Ubuntu 22.04 on both architectures.

```sh
cd blood
blood pkg fetch
blood check --frozen
blood lint
blood test --dev
blood test --dev --guard
blood test --release --guard
mkdir -p build
blood build axi.main -o build/magi-linear-axi
./build/magi-linear-axi --help
```

Commands, options, command output, exit codes and configuration are the same as in the [CLI reference](https://github.com/magimetal/magi-linear-axi/blob/main/docs/reference.md), except for the differences below.

`setup` writes the absolute path of the program that runs it. Running `setup` from this build points the agent hooks at this build; run it from the Rust build to change them back.

## Compare with the Rust version

Run from the repository root. These checks use local mock servers and fake keys. The TLS check needs Python 3 with TLS 1.3 support and the OpenSSL command-line tool to generate test certificates. The Linux TCP backlog case requires Python 3.11 or later.

```sh
sh blood/scripts/contract.sh
python3 -I blood/scripts/tls-contract.py
cargo build --release --locked
python3 -I blood/scripts/differential.py target/release/magi-linear-axi blood/build/magi-linear-axi
```

- `contract.sh` builds the Blood program and runs the unchanged Rust integration tests against it.
- `tls-contract.py` builds a scratch copy that trusts only a throwaway CA. It checks certificate validation, TLS 1.2 refusal, a stalled TLS handshake, and a full TCP backlog on Linux. It runs in plain dev, guarded dev, and guarded release modes without changing machine trust.
- `differential.py` gives both programs the same input and compares output, exit codes, requests and written files. It checks that every command and option is offered, and covers fixed scenarios, random command lines and random JSON. The wording of help pages, completions and refused command lines is not compared. `--seed` and `--cases` select other random input.

## Known differences

| Area | Rust | Blood |
|---|---|---|
| Upload memory | Streams the file | Holds the file in memory twice: about 214 MB peak for a 100 MiB file, against 6 MB. The `http` package has no streamed request body |
| Completions | Bash, Elvish, Fish, PowerShell, Zsh | Bash, Fish, Zsh |
| Help and refused command lines | `clap` wording | `std.cli` wording |
| Repeated flag, such as `--full --full` | Refused | Accepted |
| `--format`, `--endpoint` or `--workspace` both before and after a subcommand | Last one wins | Refused |
| `--help` with another wrong argument | Can report the wrong argument | Can show the help page |
| `--limit` without `--fields`, with `--web` or `--app` | Ignored | Refused |
| Pagination when the cursor does not advance | Loops | Fails with an API error |
| Numbers in `--variable` and `--variables-json` | `1e3` is sent as `1000.0` | Sent as written |
| Certificate authorities | Built into the program | macOS: `/etc/ssl/cert.pem` when readable, otherwise the Keychain. Custom Keychain trust settings do not apply when using the file. Linux: Blood’s standard system CA bundle lookup |
| Redirects | Follows 301, 302 and 303 with a GET request; fails on 307 and 308 | Follows none; reports the HTTP status as an error |
| Library error text (JSON, TOML, files, connections) | Library wording | Other wording; type and exit code are the same |
| Codex `config.toml` in `setup` | Rewrites the file and drops comments | Changes only `features.hooks` and keeps comments |
| `User-Agent` | `ureq` | `blood` |

## Layout

| Path | Contents |
|---|---|
| `main.blood` | Command dispatch, exit codes and host services |
| `args.blood` | The command line as types; `std.cli` derives the parser, help and completions from them |
| `commands/` | Issue, resource, raw API, schema and setup commands |
| `linear/` | GraphQL requests, retries, key redaction, pagination, uploads |
| `json.blood`, `toon.blood`, `output.blood` | JSON values and output |
| `trust.blood` | Where the certificate authorities come from |
| `config.blood`, `fault.blood`, `timing.blood` | Configuration, errors, timing |

A change to the CLI contract belongs in both versions. Keep the version in `package.blood` and `args.blood` equal to `Cargo.toml`.
