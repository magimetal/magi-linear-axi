# Agent setup prompt

Copy everything under **Prompt** into a local coding agent with terminal access. Agent installs `magi-linear-axi`, configures `LINEAR_API_KEY` without exposing it in chat, optionally installs supported context integrations and Agent Skill, then verifies setup.

Repository CI validates Ubuntu. Prompt also handles macOS, Linux/WSL, and native Windows using platform-specific installation paths.

## Prompt

<setup-task>
Set up `magi-linear-axi` completely on this machine. Perform checks and installation directly. Ask only for required approvals, credential confirmation, and destination choices.

Repository: https://github.com/magimetal/magi-linear-axi

Linear API key page: https://linear.app/settings/account/security

### Security rules

- Never ask me to paste my Linear API key into chat.
- Never print, echo, inspect, log, or report the key.
- Never place the key directly in command arguments or shell history.
- Accept the key only through hidden local terminal input.
- Pass the key to `magi-linear-axi` only through `LINEAR_API_KEY`.
- Disable command tracing around credential operations.
- Ask before installing software, using elevated privileges, modifying shell profiles, replacing files, or changing agent configuration.
- Preserve existing configuration. Merge shell profiles and CLI context integration files without replacing unrelated content. If an Agent Skill destination directory exists, offer either skip or timestamped backup and replace.
- Never claim success without running verification.

### 1. Inspect machine

Without modifying anything, detect and report:

- operating system and version;
- native Windows versus WSL;
- CPU architecture;
- active shell and relevant startup/profile file;
- available package manager;
- paths and versions for Git, rustup, rustc, Cargo, and any existing `magi-linear-axi`;
- existing Claude Code, Codex, OpenCode, and Pi ([pi.dev](https://pi.dev)) integration files;
- existing Agent Skill destinations listed below.

Treat WSL as Linux. Non-empty `PI_CODING_AGENT_DIR` overrides Pi default `~/.pi/agent`.

### 2. Request consolidated approval

Show exact installation and configuration plan. Ask for approval to:

1. Install Git if missing, or continue without Git while skipping Git-dependent Agent Skill installation and repository helpers.
2. Install or update Rust if needed.
3. Install `magi-linear-axi`.
4. Configure persistent `LINEAR_API_KEY` loading using proposed platform-specific method.
5. Install selected CLI context integrations.
6. Install Agent Skill into selected destinations.
7. Back up and replace any existing Agent Skill destination directory, or skip it. Never replace shell profiles or CLI context configuration wholesale.

Explain that CLI setup and Agent Skill installation are separate:

- `magi-linear-axi setup` installs ambient CLI context integrations.
- Agent Skill installation copies operational guidance into agent skill directories.
- Installing one does not install the other.
- `magi-linear-axi setup` does not need API key or Linear network access; `auth whoami` does.

### 3. Install prerequisites

Run `git --version`. If Git is missing, propose detected platform's standard installation command:

- macOS: Xcode Command Line Tools or already-installed package manager;
- Linux: detected distribution package manager;
- Windows: `winget` or official Git for Windows installer.

Ask before installation or elevation. Verify `git --version` afterward. If Git remains unavailable or user declines installation, continue core CLI, authentication, and context integration setup; skip Agent Skill checkout and Git-dependent repository helpers with an explicit report.

Requirements for Rust:

- rustc 1.87.0 or newer;
- Cargo;
- official rustup preferred over an OS Rust package.

If Rust is missing, install through https://rustup.rs/. If Rust exists but is older than 1.87.0, update it through rustup. On macOS, install Xcode Command Line Tools only if compilation requires them. On Windows, diagnose and install required MSVC build tools only if compilation requires them and after approval.

Load Cargo environment into current session. Verify:

- `rustup --version`;
- `rustc --version` is at least 1.87.0;
- `cargo --version`.

Do not continue past an unverified Rust or Cargo prerequisite failure.

### 4. Install CLI

Run:

`cargo install magi-linear-axi --locked`

If already installed, compare versions. Ask before adding `--force` or changing command.

Verify:

- executable resolves through PATH;
- `magi-linear-axi --version`;
- `magi-linear-axi --help`.

Record installed semantic version for matching Agent Skill source.

### 5. Configure Linear API key

Tell me to open https://linear.app/settings/account/security, create a personal API key, and keep page open.

Never ask me to paste key into chat. Capture it through hidden local terminal input. If execution environment cannot securely accept hidden input, print a local command that prompts without exposing key in shell history, then wait for my confirmation.

Propose best persistence method for detected platform before modifying anything:

- **macOS:** store key in macOS Keychain. Add a non-secret managed shell-profile loader that retrieves it into `LINEAR_API_KEY`.
- **Linux/WSL:** prefer available Secret Service/keyring storage. Add a non-secret managed shell-profile loader. If unavailable, offer a dedicated plaintext-at-rest environment file protected by owner-only directory mode `0700` and file mode `0600`; disclose limitation and require explicit approval.
- **Windows PowerShell:** protect key with current-user DPAPI and add a non-secret managed loader to PowerShell profile.
- **Windows CMD or Git Bash:** use current-user DPAPI with shell-appropriate loader. Preserve existing CMD AutoRun/profile content. If secure automatic loading cannot be implemented, offer PowerShell or custom secure loader instead.
- **Other shell/platform:** show exact credential store, loader, and modified paths before requesting approval.

Credential handling requirements:

- hidden input;
- no secret in command history or process arguments;
- no literal secret in startup loader;
- silent shell startup;
- existing profile content preserved;
- managed profile block clearly bounded;
- future shells receive non-empty `LINEAR_API_KEY`.

Verify without revealing value:

- persistence artifact exists with appropriate permissions;
- approved startup loader exists;
- fresh shell reports only whether `LINEAR_API_KEY` is non-empty;
- changed files and captured output contain no secret.

Then run from environment that loads persisted key:

`magi-linear-axi auth whoami`

Require exit code 0 and valid identity output. Diagnose failures without displaying key.

### 6. Offer CLI context integration setup

Ask which integrations to install. Allow multiple selections:

1. Claude Code
2. Codex
3. OpenCode
4. Pi ([pi.dev](https://pi.dev))
5. All four
6. Skip

Confirm current flags first with `magi-linear-axi setup --help`.

Run only approved targets:

- Claude Code: `magi-linear-axi setup --claude`
- Codex: `magi-linear-axi setup --codex`
- OpenCode: `magi-linear-axi setup --opencode`
- Pi: `magi-linear-axi setup --pi`
- Multiple: combine selected flags
- All: `magi-linear-axi setup --claude --codex --opencode --pi`

Pass explicit user-home root through `--path` on native Windows:

- PowerShell: `magi-linear-axi setup --path $HOME <selected flags>`
- Command Prompt: `magi-linear-axi setup --path "%USERPROFILE%" <selected flags>`

Before execution, list managed paths. Preserve unrelated configuration. Setup emits no success message, may leave earlier target writes if later target fails, and affects new agent sessions rather than current one. Inspect exit status and verify every requested target separately. Do not assume repeated native-Windows setup is duplicate-free; inspect managed entries before and after.

Verify selected integration files reference resolved `magi-linear-axi` executable and contain neither `LINEAR_API_KEY` nor key value. Pi writes `${PI_CODING_AGENT_DIR:-~/.pi/agent}/extensions/magi-linear-axi.ts`, unless `--path` selects `<path>/.pi/agent`; it caches session context and appends it through `before_agent_start`.

### 7. Offer Agent Skill installation

Ask whether to install `magi-linear-axi` Agent Skill. Allow multiple destinations:

1. Claude Code: `~/.claude/skills/magi-linear-axi/`
2. Codex: `~/.codex/skills/magi-linear-axi/`
3. OpenCode: `~/.config/opencode/skills/magi-linear-axi/`
4. Pi: `$PI_CODING_AGENT_DIR/skills/magi-linear-axi/` or `~/.pi/agent/skills/magi-linear-axi/`
5. User-global Agent Skills: `~/.agents/skills/magi-linear-axi/` (also Pi-discovered; avoid duplicate install)
6. Custom path
7. Skip

For custom path, ask whether supplied path is a skills root where `magi-linear-axi/` should be created or exact destination directory.

Use Git to fetch source matching installed CLI:

1. Read version from `magi-linear-axi --version`.
2. Prefer repository tag `v<VERSION>`.
3. Verify tag exists remotely.
4. Clone matching tag into temporary directory.
5. Copy complete `skills/magi-linear-axi/` directory into each approved destination, including nested files.
6. Remove temporary checkout afterward.

If no matching tag exists, stop skill installation and ask whether to use repository default branch with version-mismatch warning or skip.

For existing destinations, follow approved skip or timestamped-backup-and-replace choice. Never merge blindly because stale files could remain.

Verify each destination:

- `SKILL.md` exists;
- frontmatter name is `magi-linear-axi`;
- relative file inventory and hashes match checked-out source;
- installed files contain no API key.

Tell me new agent session or application restart may be required for skill discovery.

### 8. Final verification

Run and report:

- detected OS, shell, and architecture;
- `git --version`;
- `rustup --version`;
- `rustc --version` and confirmation it is at least 1.87.0;
- `cargo --version`;
- resolved `magi-linear-axi` executable path;
- `magi-linear-axi --version`;
- `magi-linear-axi --help`;
- fresh-shell `LINEAR_API_KEY` non-empty status, never value;
- `magi-linear-axi auth whoami` exit code and authenticated identity;
- installed or skipped CLI context integrations;
- installed Agent Skill destinations and source tag/branch;
- backups created;
- failed or unverified checks.

If check fails, repair when covered by existing approval and rerun same check. Ask again only when repair requires broader permissions, more software, overwrite, destructive action, or another credential-storage method.

Do not report completion unless every approved component passes verification.
</setup-task>
