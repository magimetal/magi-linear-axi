# RUST SOURCE GUIDE

## OVERVIEW

Rust runtime uses separate schema, transport, command-document, rendering, and process-exit boundaries.

## WHERE TO LOOK

| Change | Local owner | Inspect together |
|---|---|---|
| Parse and dispatch | `cli.rs`: `Cli`, `Command`, `Cli::execute` | `read_query`, clap debug assertions |
| Build authenticated context | `lib.rs`: `CommandContext::from_cli` | command-local `ctx` and `resource::run_impl` |
| Classify network operation | `client.rs`: `Operation`, `send` | `should_retry`, `failure_detail` |
| Traverse raw connection | `client.rs`: `raw_paginate` | `find_connection`, `path_value_mut` |
| Resolve issue reference | `commands/issue.rs`: `resolve_issue_identifier`, `resolve_issue_id` | Git branch fallback tests |
| Route shared family | `commands/resource.rs`: `run_impl`, `document` | `vars`, `normalize_variables` |
| Change setup integration | `commands.rs`: `setup`, `pi_extension`, merge helpers | target selection, path precedence, managed files, atomic writes |
| Render successful value | `output.rs`: `render_timed`, `truncate_value` | Unicode code-point tests |
| Render application failure | `error.rs`: `print` | parser boundary in `lib.rs::main_exit` |

## CONVENTIONS

- Command handlers return `Result<(), AppError>`; select existing error category at trust boundary.
- GraphQL operation wrapper carries retry meaning: `query` may retry; `mutation`, `raw`, and upload must remain non-retryable.
- `CommandContext::from_cli` is not universal: issue and generic-resource paths build local client/output state. Inspect both paths when changing context setup.
- `resource::Kind` plus operation string selects document and variable normalization; adapter modules only translate typed Clap variants.
- Pagination mutates first recursively discovered object containing `nodes` and `pageInfo`; preserve path and page merge semantics together.
- Parser failures bypass requested format and render through fixed TOON path in `main_exit`; application failures use requested format.
- Claude/Codex merge helpers repair stale managed command paths without removing unrelated entries; OpenCode/Pi own dedicated generated files.
- Pi generation uses resolved executable directly without shell, loads once on `session_start`, appends on `before_agent_start`, caps output/time, and injects nothing after subprocess failure.
- Unit tests for pure helpers remain in same module; executable behavior uses root `tests/integration.rs` mock protocol.

## ANTI-PATTERNS

- Do not assume changing `CommandContext` updates issue or generic-resource execution.
- Do not call `query` for writes to gain retries; operation classification is safety behavior.
- Do not add request/retry/redaction code inside command handlers; transport owns it.
- Do not place resource-specific fields into adapters when shared document/normalization handles them.
- Do not alter connection discovery without tests for nested path mutation and cursor-page retry.
- Do not treat parser and application error rendering as one path.
- Do not parse token-bearing response previews outside client sanitization.
- Do not rewrite unrelated Claude/Codex configuration or embed credentials in any generated integration.
- Do not replace Pi's system prompt, accept nonzero/partial subprocess output, or omit settlement guards around timeout/error/close paths.
