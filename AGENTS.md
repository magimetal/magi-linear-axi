<!--THIS IS A GENERATED FILE - DO NOT MODIFY DIRECTLY, FOR MANUAL ADJUSTMENTS UPDATE `AGENTS_CUSTOM.md`-->
# ALWAYS READ THESE FILE(S)
- @AGENTS_CUSTOM.md

# PROJECT KNOWLEDGE BASE

**Generated:** 2026-08-09T22:54:21Z
**Commit:** 664edce
**Branch:** main

## OVERVIEW

`magi-linear-axi` combines a Rust 2024 agent-facing Linear GraphQL CLI with an isolated Node/TypeScript read-only comparison harness. CLI contract centers on compact TOON, optional strict JSON, structured errors, bounded output, and non-interactive execution.

## STRUCTURE

```text
magi-axi-linear/
├── src/                         # Rust CLI schema, transport, commands, config, output
│   └── commands/                # Specialized issue logic plus thin resource adapters
├── tests/integration.rs         # Real-binary tests against local TCP GraphQL mock
├── benchmarks/linear/           # Separate TypeScript AXI-versus-MCP benchmark package
├── skills/magi-linear-axi/      # Installable guide, including Pi skill discovery
├── docs/                        # Reference, setup, safety, development, benchmark, release
├── .github/workflows/ci.yml     # Rust 1.87 and Node 22 validation
└── Cargo.toml                   # Rust package and binary manifest
```

## WHERE TO LOOK

| Task | Location | Notes |
|------|----------|-------|
| Add/change command or flag | `src/cli.rs` | Clap schema, aliases, and dispatch are public contracts |
| Add issue behavior | `src/commands/issue.rs` | Identifier resolution, reads, mutations, comments, relations |
| Add team/project/etc. behavior | `src/commands/resource.rs` | Shared `Kind` routing; family modules stay thin |
| Change HTTP/retry/pagination | `src/client.rs` | Owns auth, limits, redaction, retry classification |
| Change config precedence | `src/config.rs` | Endpoint layers, workspace, atomic writes |
| Change stdout/error contract | `src/output.rs`, `src/error.rs`, `src/lib.rs` | Serialization, truncation, diagnostics, exit boundary |
| Change setup integrations | `src/commands.rs` | Claude/Codex merges; OpenCode/Pi managed-file generation |
| Add CLI regression coverage | `tests/integration.rs` | Request, stdout, exit, and filesystem contracts |
| Change benchmark behavior | `benchmarks/linear/` | Independent npm package; read child instructions |
| Update public usage/setup | `README.md`, `docs/reference.md`, `docs/setup_prompt.md`, `docs/showcase.html`, `skills/magi-linear-axi/SKILL.md`, `CHANGELOG.md` | Keep target lists, paths, lifecycle, and examples synchronized |
| Prepare release | `docs/release.md` | Clean-main sequence and irreversible checkpoints |

## CODE MAP

| Symbol | Type | Location | Role |
|--------|------|----------|------|
| `main_exit` | function | `src/lib.rs` | Parse, render failures, return process exit code |
| `Cli::execute` | method | `src/cli.rs` | Root command dispatch |
| `LinearClient` | struct | `src/client.rs` | GraphQL transport, retries, upload, pagination |
| `commands::issue::execute` | function | `src/commands/issue.rs` | Specialized issue-family dispatch |
| `commands::resource::run` | function | `src/commands/resource.rs` | Generic resource-family execution |
| `commands::setup` | function | `src/commands.rs` | Install selected or default context integrations |
| `commands::pi_extension` | function | `src/commands.rs` | Generate bounded, failure-safe Pi extension source |
| `Config::load` | method | `src/config.rs` | Resolve layered endpoint/workspace configuration |
| `Output::render` | method | `src/output.rs` | TOON/JSON rendering and truncation |
| `AppError` | struct | `src/error.rs` | Stable error categories and exit mapping |

## CONVENTIONS

- Rust edition 2024; MSRV 1.87. CI and release gates pin Rust 1.87.0. Keep `Cargo.lock` committed and use locked commands.
- Binary remains `magi-linear-axi`; repository never invokes `linear` or `linear-cli`.
- stdout contains primary machine-readable data. Default TOON; `--format json` emits compact JSON for supported paths. Diagnostics use stderr.
- Exit codes: `0` success/empty/no-op, `1` operational failure, `2` usage failure.
- Commands remain non-interactive. Validate recognized flags before auth or network.
- API key comes only from non-empty `LINEAR_API_KEY`; never store, print, log, or place it in generated integrations.
- Endpoint precedence: CLI, environment, project config, global config, Linear default. Remote endpoints require HTTPS; loopback HTTP exists for tests.
- Modeled read-only requests retry bounded transient failures. Mutations, uploads, raw API, raw pagination, and GraphQL errors never retry.
- Default rendering truncates strings after 240 Unicode code points; `--full` disables truncation.
- Unit tests stay beside local logic. End-to-end CLI/API/setup behavior belongs in `tests/integration.rs`.
- Bare `setup` installs Claude Code, Codex, OpenCode, and Pi; explicit target flags restrict installation.
- Pi root precedence: `--path ROOT/.pi/agent`, non-empty `PI_CODING_AGENT_DIR`, `HOME/.pi/agent`, then relative fallback.
- CLI, output, retry, mutation-limit, and setup changes require matching public-documentation updates.

## ANTI-PATTERNS (THIS PROJECT)

- Never add prompts, pagers, TTY-only flows, or decorative stdout.
- Never expose tokens in transport previews, errors, hooks, benchmark artifacts, or diagnostics.
- Never loosen HTTPS enforcement for non-loopback endpoints.
- Never retry writes or ambiguous raw operations automatically.
- Never replace per-field config overlay with whole-file precedence or ignore malformed existing config.
- Never duplicate resource-family GraphQL plumbing when `resource::run` covers operation.
- Never generate setup hooks with PATH-dependent executable names; use resolved absolute path.
- Never replace Pi system prompt; append bounded context only after successful AXI execution.
- Never inject partial Pi context after timeout, spawn failure, or nonzero exit.
- Never claim modeled mutation flags were sent without checking GraphQL variables and postconditions.
- Never publish or tag from dirty/unreviewed state; do not blind-retry unclear publication.

## UNIQUE STYLES

- `src/main.rs` delegates entirely to library process boundary.
- GraphQL documents live beside command logic rather than generated files.
- Generic resource families use thin adapters; issue commands remain specialized.
- Integration HTTP mocking uses standard-library `TcpListener`, not external mock server.
- Setup merges Claude/Codex config, atomically replaces dedicated OpenCode/Pi files, preserves unrelated state, and records absolute executable paths.

## COMMANDS

```bash
cargo +1.87.0 fmt --check
cargo +1.87.0 check --locked
cargo +1.87.0 test --locked
cargo +1.87.0 clippy --all-targets --all-features --locked -- -D warnings
cargo +1.87.0 build --release --locked

cd benchmarks/linear
npm ci
npm run build
npm test
```

## NOTES

- Global command aliases (`cy`, `m`, `init`, `pu`, `iu`, `l`, `docs`, `doc`) are public contracts.
- `api --paginate` follows first recursively discovered `nodes` plus `pageInfo` connection; variables must be an object.
- Setup changes must prove target selection, idempotence, preservation, absolute executable paths, no embedded key, and target-specific shape.
- Pi regression coverage verifies `--path`/environment precedence, default inclusion, key-free output, idempotence, and extension source shape for bounds, prompt append, and failure handling.
