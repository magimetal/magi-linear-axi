# Agent Overrides

- Minimum supported Rust version is 1.87; CI and release gates use Rust 1.87.0.
- `blood/` holds an experimental second implementation in Blood 0.0.22. The Rust crate stays the supported version; keep the two separate.
- CLI contract changes go into both versions. Verify with `sh blood/scripts/contract.sh` and `blood/scripts/differential.py` (see `blood/README.md`).
- Keep the version in `blood/package.blood` and `blood/cli/schema.blood` equal to `Cargo.toml`.
