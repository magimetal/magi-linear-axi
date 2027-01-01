# Agent Overrides

- Minimum supported Rust version is 1.87; CI and release gates use Rust 1.87.0.
- `blood/` holds an experimental second implementation in Blood 0.0.29. The Rust crate stays the supported version; keep the two separate.
- CLI contract changes go into both versions. Verify with `sh blood/scripts/contract.sh`, `python3 -I blood/scripts/tls-contract.py`, and `blood/scripts/differential.py` (see `blood/README.md`).
- Tags `blood-vVERSION-alpha.N` build the Blood programs and create a draft GitHub prerelease (`.github/workflows/blood-release.yml`). Check the files, then publish it as a prerelease, never as latest. Branch pushes that change the workflow file or `blood/scripts/**` build and test without creating a release.
- Keep the version in `blood/package.blood` and `blood/args.blood` equal to `Cargo.toml`.
