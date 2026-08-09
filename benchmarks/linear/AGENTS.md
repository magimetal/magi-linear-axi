# Benchmark package guide

## OVERVIEW

Read-only evidence system whose trust boundary spans capture, brokered execution, trajectory audit, grading, and cohort reporting.

## STRUCTURE

- `src/cli.ts`: command parsing and command ownership.
- `src/snapshot.ts`, `src/tasks.ts`: live oracle capture and task manifest generation.
- `src/broker.ts`, `src/claude.ts`, `src/safety.ts`: credential boundary, process execution, trajectory audit.
- `src/runner.ts`, `src/grader.ts`, `src/preflight.ts`: cases, deterministic grading, reachability gates.
- `src/report.ts`: cohort validation and aggregate Markdown/CSV output.
- `tests/`: offline fixtures and unit/integration-style harness tests.
- `snapshots/`, `generated/`, `results/`, `dist/`: private or generated artifacts; gitignored or build output.

## WHERE TO LOOK

- Add/change command or flag: `src/cli.ts`, then update README examples.
- Change AXI grammar or allowed operation: `src/axi-argv.ts`, broker, safety, grader, and tests together.
- Change live Linear reads: `src/graphql.ts`, `src/snapshot.ts`; preserve query-only validation.
- Change task facts/operations: `src/tasks.ts`, `src/operations.ts`, `src/types.ts`.
- Change execution boundary: `src/broker.ts`, `src/claude.ts`, `src/paths.ts`.
- Change report/cohort semantics: `src/report.ts`; use report tests as contract.

## CONVENTIONS

- Keep ESM imports explicit with `.js`; preserve `strict`, `noUnused*`, and exact optional types.
- Live commands require read-only key, `--confirm-read-only`, and `LINEAR_BENCHMARK_READ_ONLY=1`.
- Use least-privilege Linear credential; broker alone holds AXI key and pinned endpoint.
- Keep per-case workspace, wrapper, socket, config, and cleanup isolation intact.
- Offline tests use fixtures only; never contact Linear, Claude, MCP, or depend on operator credentials.
- Results append; reports aggregate only redacted, shareable evidence.
- Preserve exact answer bytes, linked evidence, operation order, timing coverage, and provenance.
- Cohorts require matching run metadata, complete condition × contract × task × repeat cells, and one result per cell.
- Missing measurements stay uncovered/`n/a`; never synthesize zero coverage.

## ANTI-PATTERNS

- Never add mutation-capable tools, shell composition, persistent workers, shared sockets, or broad MCP access.
- Never overwrite unrelated results or reuse `matrixRunId` across separate/partial cohorts.
- Never merge stale snapshots or incomplete/mixed metadata into adoption evidence.
- Never put prompts, answers, tool results, workspace facts, endpoints, or credentials in aggregate reports.
- Never hand-edit `dist`, snapshots, generated tasks, raw results, or report output; regenerate them.
