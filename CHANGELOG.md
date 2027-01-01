# Changelog

All notable changes to this project will be documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Blood 0.2.4-alpha.2]

- Update the experimental build from Blood 0.0.22 to 0.0.30. The supported Rust CLI stays at 0.2.4. Building from source on arm64 now needs Apple Clang 17+ or upstream Clang 18+.
- Use Blood's first-party AWS-LC binding for TLS 1.3. Loopback tests check certificate validation, TLS 1.2 refusal, and connection timeouts. This build is still experimental and not for production.
- Add AWS-LC and Argon2 license files to the release archives, and update the Blood notices to 0.0.30. Linux release checks now fail if a program needs glibc newer than 2.34 or uses packed relative relocations.

## [0.2.4] - 2026-12-27

### Added

- Add an experimental, separate implementation in Blood under `blood/`, with scripts that compare it with the Rust version. It is not part of the crates.io package and is not for production use.
- Add macOS and Linux prerelease builds of the Blood version under `blood-v*` tags.

### Changed

- Rebuild the Blood version on the Blood standard library and packages: typed commands with derived help and completions, one pooled HTTP client, and output written straight from the parsed reply. It no longer offers Elvish and PowerShell completions; `blood/README.md` lists all differences.

### Fixed

- Fix `user list`: it asked for a field that Linear does not have. The output now has a `users` connection.
- Fix `schema`: Linear refused the query as too complex.
- Fix `issue` without a subcommand: it asked for 0 issues instead of the default 50.
- Fix `--team` and `--project` for `project list` and `initiative list`: Linear refused the filters.
- Correct the agent skill: `initiative update` cannot set health; use `initiative-update create`.

### Security

- Update `rustls`, `serde_json`, `url` and `webpki-roots` to releases without known security advisories.

## [0.2.3] - 2026-08-10

### Changed

- Reduce peak memory and repeated allocation for responses, pagination, rendering, and uploads; compound issue operations now reuse one HTTP client.

## [0.2.2] - 2026-08-09

### Added

- Add a self-contained HTML showcase covering capabilities, installation, read-only benchmark methodology, and aggregate outcomes.
- Add Pi Coding Agent auto-discovered extension setup with bounded, failure-safe session context.

### Fixed

- Fix `issue id` to resolve human identifiers into internal Linear UUIDs with branch fallback and structured TOON/JSON output; add no-network `issue identifier` compatibility command.
- Strengthen canonical benchmark preflight with one-record provider JSON Schema enforcement, prompt-only array enforcement for provider compatibility, exact-value preservation and escaped serialized-evidence grounding, MCP search argument guidance, and relation parity that excludes provider-specific relation-type spellings from the oracle.
- Align the shipped agent skill with compact-first reads, bounded pagination checks, robust search arguments, and concise caller-directed answer formatting.
- Document v0.2.1 issue create/update field support, raw GraphQL verification, ID discovery, and parent/label follow-up reads; add regression coverage for mutation variables and documentation safety markers.

## [0.2.1] - 2026-08-07

### Added

- Add interface-neutral compact-versus-canonical benchmark cells. Canonical answers use exact minified JSON with ordered task schemas, string values, literal Unicode, normal JSON escaping, ordered arrays for multiple records, and explicit issue-scoped not-found errors.
- Add contract-aware scheduling, preflight/grading, strict cohort validation, provider output-token coverage, terminal Unicode-character/UTF-8-byte metrics, and `adopt`/`retain`/`not_evaluable` reporting against the 15% adoption gate.
- Add content-free stream phase-size instrumentation using Unicode code points and UTF-8 bytes for assistant tool arguments, visible preterminal text, terminal answers, exposed thinking, and linked tool results. Reports preserve provider output-token totals, expose missing coverage as `n/a`, and aggregate phases by condition, answer contract, and task category.

### Fixed

- Align AXI benchmark guidance, broker validation, safety checks, and operation grading with v0.2.0 compact projections: `--fields compact` for bounded reads and `--limit=10` for comment/relation lists.

## [0.2.0] - 2026-08-06

### Added

- Add non-destructive, read-only AXI versus official Linear MCP benchmark harness with dynamic workspace tasks, layered mutation guards, grounded grading, paired seeded runs, and cohort-safe reports.
- Add bounded component latency instrumentation and aggregate coverage reporting for Claude-reported/process time, broker setup, wrapper socket round trips, AXI child lifetime, GraphQL attempts, rendering, stream parsing, retries, and orchestration outside primary wall time. Hermetic fake-Claude/real-AXI/local-GraphQL tests verify retry attribution, isolation, and content-free timing metadata.
- Add opt-in `--fields compact` projections for issue, comment, relation, and project read commands with bounded compact pagination.

### Security

- Add a per-case Unix-domain-socket AXI credential broker: Claude receives a temporary key-free wrapper, while the runner validates bounded read-only argv and injects credentials only into the pinned AXI child. Hard shell composition and redirection findings fail compliance/correctness.

### Fixed

- Correct benchmark issue prompts to use public Linear identifiers, replace sparse optional-resource cases with grounded interface-common search→view tasks, remove pseudo-evidence from comments and teams, tighten entity-scoped not-found grading, add a bounded AXI parity guide, separate hard safety/policy/error classification, add guarded primitive-reachability preflight, and fingerprint benchmark source, AXI binary, Claude versions, and the exact task manifest so stale or dirty cohorts cannot be compared.

- Compress AXI benchmark condition guidance into one wrapper declaration, compact read grammar, and consolidated safety constraints; retain all five permitted reads and record prompt size estimates in regression tests.

- Make fresh benchmark snapshots compatible with Linear's not-found behavior by confirming absent issue identifiers through bounded, team-scoped issue-number connections instead of error-producing direct lookups.

- Harden Unix Claude timeout process-group cleanup and document that result JSONL contains workspace-sensitive redacted answers while reports remain aggregate-only.

- Make benchmark task prompts and grading hints interface-neutral, enforce typed operation order, exact operands, linked successful result values, and intentional issue-scoped errors in deterministic grading, and validate the search source with a bounded workspace-wide title uniqueness probe before task generation.

- Anchor crates.io package include patterns to repository root so nested benchmark dependency metadata is excluded.

- Make benchmark task generation honor AXI's shared 240-Unicode-code-point default output limit without slicing facts, omit unrepresentable optional values, and fail clearly when core issue facts cannot be represented. Snapshot capture now persists a required query-only confirmed-absent identifier using at most ten direct probes, propagates probe errors, rejects stale snapshots, and removes bounded-list-only invalid-identifier generation.
- Add shared condition-neutral compact final-answer benchmark contract, preserve explicit issue-scoped not-found wording, retain long model answers through parsing and persistence, and report deterministic/judge agreement for passed/failed judge results in Markdown and CSV.

## [0.1.1] - 2026-08-03

### Fixed

- Preserve bounded sanitized HTTP failure details and status codes.
- Retry only read requests on transient transport failures/statuses; mutations and uploads execute once.
- Treat missing issues and unsuccessful issue deletion as structured API errors.

## [0.1.0] - 2026-08-03

### Added

- Initial public release of non-interactive `magi-linear-axi` CLI for direct Linear GraphQL operations.
- Issue and resource-family commands for teams, users, projects, updates, cycles, milestones, initiatives, labels, and documents.
- Authentication uses non-empty `LINEAR_API_KEY` only; workspace uses `--workspace` or `LINEAR_WORKSPACE`; credentials are never stored.
- Compact TOON output by default, strict JSON output on request, structured errors, pagination, raw GraphQL, schema inspection, uploads, and setup integrations.
