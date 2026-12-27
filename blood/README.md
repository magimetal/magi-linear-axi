# magi-linear-axi in Blood

Experimental second implementation of `magi-linear-axi`, written in [Blood](https://blood-lang.org). The Rust crate in the repository root stays the supported version. Nothing in this directory is part of the crates.io package.

> **Do not use in production.** Blood is pre-alpha, and its TLS and cryptography are unaudited. This program sends your Linear API key over that TLS.

## Download

Prereleases have tags that start with `blood-v` on the [releases page](https://github.com/magimetal/magi-linear-axi/releases).

| File ending | Needs |
|---|---|
| `macos-arm64` | macOS 15 or later on Apple silicon |
| `linux-x86_64`, `linux-arm64` | glibc 2.34 or later (for example Ubuntu 22.04) |

```sh
version=0.2.3-alpha.1
target=macos-arm64
url=https://github.com/magimetal/magi-linear-axi/releases/download/blood-v$version
curl -fLO "$url/magi-linear-axi-blood-$version-$target.tar.gz"
curl -fLO "$url/SHA256SUMS.txt"
shasum -a 256 --ignore-missing -c SHA256SUMS.txt
tar -xzf "magi-linear-axi-blood-$version-$target.tar.gz"
"./magi-linear-axi-blood-$version-$target/magi-linear-axi" --help
```

The macOS program is not notarized by Apple, so macOS can block it when a browser downloads it. The program has the same name as the Rust one: if both are in `PATH`, the first one runs.

## Build and run

Needs Blood 0.0.22. `package.blood` pins the compiler and `package.lock` pins the packages.

```sh
cd blood
blood pkg fetch
blood check
blood test
mkdir -p build
blood build axi.main -o build/magi-linear-axi
./build/magi-linear-axi --help
```

Commands, options, output, exit codes and configuration are the same as in the [CLI reference](https://github.com/magimetal/magi-linear-axi/blob/main/docs/reference.md).

`setup` writes the absolute path of the program that runs it. Running `setup` from this build points the agent hooks at this build; run it from the Rust build to change them back.

## Compare with the Rust version

Run from the repository root. Both scripts use local mock servers and fake keys.

```sh
sh blood/scripts/contract.sh
cargo build --release --locked
python3 -I blood/scripts/differential.py target/release/magi-linear-axi blood/build/magi-linear-axi
```

- `contract.sh` builds the Blood program and runs the unchanged Rust integration tests against it.
- `differential.py` gives both programs the same input and compares output, exit codes, requests and written files. It covers every help page and completion script, fixed scenarios, random command lines and random JSON. `--seed` and `--cases` select other random input.

## Known differences

| Area | Rust | Blood |
|---|---|---|
| Upload memory | Streams the file | Holds the file in memory: about 214 MB peak for a 100 MiB file, against 6 MB |
| Redirects | Follows 301, 302 and 303 with a GET request; fails on 307 and 308 | Follows none; reports the HTTP status as an error |
| Library error text (JSON, TOML, files, connections) | Library wording | Other wording; type and exit code are the same |
| Codex `config.toml` in `setup` | Rewrites the file and drops comments | Changes only `features.hooks` and keeps comments |
| `User-Agent` | `ureq` | `blood` |

## Layout

| Path | Contents |
|---|---|
| `main.blood` | Command dispatch and exit codes |
| `cli/` | Command tree, parser, help, suggestions, completions |
| `commands/` | Issue, resource, raw API, schema and setup commands |
| `client.blood` | GraphQL requests, retries, pagination, uploads, key redaction |
| `json.blood`, `toon.blood`, `output.blood` | Data model and output |
| `config.blood`, `fault.blood`, `timing.blood` | Configuration, errors, timing |

A change to the CLI contract belongs in both versions. Keep the version in `package.blood` and `cli/schema.blood` equal to `Cargo.toml`.
