# DevSpark Development Guidelines

<!-- DevSpark — © 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com -->

## Active Technologies

- Markdown with YAML frontmatter for commands, contracts and docs
- PowerShell 7+ and Bash for paired scripts, with Git Bash for the Bash scripts on Windows
- Python 3.11+ for shared engines and tests (PyYAML, `jsonschema`, pytest, ruff)
- `jq` and `zip` for the Bash scripts and the release packager

## Project Structure

```text
templates/commands/   Stock command prompts
scripts/              Python engines, plus paired bash/ and powershell/ scripts
eng/                  Release packager, skill generator and site tooling
quickstart/           Install, upgrade and repair prompts
tests/                Contract tests
.knowledge/           Current project truth
```

## Commands

```bash
pytest tests/ -q -n auto --dist loadgroup
npx --yes markdownlint-cli2@0.20.0 "**/*.md"
```

<!-- MANUAL ADDITIONS START -->

## Verification Command Discipline

Constitution Principle IX governs every command you run to verify your own work. The rules below
are the operational form of it. They exist because the expensive failure mode in this repo is not a
wrong edit — it is a verification loop that burns minutes proving something already known.

**Start narrow, widen only on green.**

- Invoke the thing under test directly before you reach for a suite. Running a helper once takes
  seconds; the workitem contract file takes roughly three minutes serially.
- When a suite is genuinely needed, filter it: a single file, then `-k` for the affected tests.
- Pass `-x` so the run stops at the first failure instead of finishing the remainder.
- Reserve the full suite for final confirmation, never for iterating on a change. Run it in
  parallel, as CI does: `pytest tests -n auto --dist loadgroup` (about 3.5 minutes locally versus
  roughly 27 serially).

**Bound every command.**

- Every command must be non-interactive and carry a timeout. `subprocess.run` calls in tests pass
  an explicit `timeout=`; keep them tight enough that a hang surfaces as a failure.
- If a command runs past what you expected, stop it and report that, rather than waiting it out.

**Stay offline.**

- Tests run against the recorded fixtures under `tests/fixtures/`. Nothing may reach a live
  service, require credentials, or depend on the network.

**Show the output.**

- Stream it. Do not pipe through `Select-Object -Last`, `tail`, or `Out-File` — those buffer until
  the command finishes, which hides both progress and the first failure, and makes a running
  command look hung. Use `Tee-Object` when you also want a log on disk.
- `Select-Object -First` terminates a pipeline early, which corrupts `$LASTEXITCODE`. Capture the
  exit code from an unpiped invocation.

## Running Things In This Repo

- The `bash` on PATH is WSL and cannot see `jq`. Run Bash twins with Git Bash at
  `C:\Program Files\Git\bin\bash.exe`.
- This pwsh session echoes late. Prefer single-line `;`-joined commands, and confirm a result with
  a separate read rather than trusting an empty inline response.
- Do not embed multi-step Python/YAML/Markdown parsing in a PowerShell `python -c` one-liner.
  PowerShell quoting and Markdown backticks make that form brittle. Prefer an existing contract
  test or validator; if custom parsing is genuinely needed, use a dedicated script file and run it
  once. After one shell-quoting failure, change command shape instead of retrying the same form.
- Markdown gate: `npx --yes markdownlint-cli2@0.20.0 "**/*.md"`.

## Writing Code Here

- Planning records are temporary. Never write a spec number, requirement id, or task id into
  shipped code, tests, or `.knowledge/`. Linkage points one way: planning documents cite code.
- Constitution VI: a PowerShell script and its Bash twin change in the same commit, always.
- Tests must stay safe to run in parallel. Write only under `tmp_path` or a fixture-owned
  directory, never the repository tree. Expensive shared setup belongs in a `session` or `module`
  fixture: `tests/conftest.py` keeps every test of such a fixture on one xdist worker, so it is
  built once. A module-level result cache needs `pytestmark = pytest.mark.xdist_group(...)` for
  the same reason. Before adding a subprocess call, check whether an existing test already
  produces that exact output and assert against it instead of invoking the shell again.

<!-- MANUAL ADDITIONS END -->

<!-- markdownlint-disable MD012 MD025 -->

<!-- DEVSPARK SHARED CONTEXT:START -->
# AGENTS.md

## About DevSpark

**DevSpark** is an Adaptive System Life Cycle Development (ASLCD) toolkit. It provides specification-driven workflows with constitution-powered quality gates, right-sized execution paths, and operational lifecycle guidance.

There is no DevSpark CLI or installable package. It is entirely prompt-first: an agent installs and
upgrades the framework by following the per-agent quickstart guide, which fetches stock prompts,
scripts, and templates directly from the release manifest into a project's `.devspark/` directory.

The toolkit supports multiple AI coding assistants, allowing teams to use their preferred tools while maintaining consistent project structure and development practices.

---

## Canonical Layout and Platform Shims

DevSpark uses a strict four-root ownership model:

- `.devspark/` holds framework-managed stock prompts, scripts, and templates
- `.devspark.work/` holds temporary plans, operations, configuration, and overrides
- `.knowledge/` holds current authoritative technical and governance truth, plus published
  user-facing guidance under `.knowledge/guides/`
- `.archive/` holds the landing place for all old work products, grouped by release; `archive.root`
  in `.devspark.work/devspark.json` can name an existing folder outside the repository instead

Platform-specific directories (`.claude/`, `.github/`, `.cursor/`, etc.) contain only thin shims plus hydrated agent context.

### Agent Registry (`agents-registry.json`)

To prevent hardcoding AI agent identifiers across different workflow scripts and command templates, DevSpark leverages a centralized `agents-registry.json` file located in the repository root.

**Key Features:**

1. **Centralized Configuration**: Defines available agents (e.g., Copilot, Claude Code, Cursor) and their capabilities.
2. **Cross-Editor Support**: Simplifies extending DevSpark to support new IDEs or agent implementations.
3. **Workflow Integration**: Used dynamically by `create-pr` and other workspace scripts to understand which agent platforms are available or active.

When adding a new AI assistant integration to DevSpark, simply append the agent's definition and configuration details to `agents-registry.json`.

### File Layout

```text
`.devspark/`
├── defaults/commands/           ← Stock command prompts (framework-managed)
├── scripts/                     ← Stock helper scripts
└── templates/                   ← Stock templates

.devspark.work/
├── commands/                    ← Team command overrides
├── scripts/                     ← Team script overrides
├── specs/                       ← Temporary planning bundles
├── devspark.json                ← Repository configuration
├── devspark.registry.json       ← Optional multi-app registry
└── {git-user}/commands/         ← Personal command overrides

.knowledge/                      ← Current authoritative project truth

site/
├── src/                         ← Authored public-site content
├── templates/                   ← DocFX presentation customizations
└── _site/                       ← Generated output (ignored)

.claude/commands/                ← Thin shims only
.github/skills/                  ← Thin skills only
.cursor/commands/                ← Thin shims only
```

### Shim Behavior

Each platform shim:

1. Resolves the current git user (`git config user.name`, slug-normalized)
2. Checks for a personalized override at `.devspark.work/{git-user}/commands/devspark.{cmd}.md`
3. Falls back to the shared default at `.devspark.work/commands/devspark.{cmd}.md`
4. Falls back again to `.devspark/defaults/commands/devspark.{cmd}.md`
5. Passes through user input (`$ARGUMENTS` / `{{args}}`) to the resolved prompt

### Multi-User Personalization

Team members can customize any command prompt without affecting others:

- Run `/devspark-personalize {command}` to create a user-scoped copy
- Personalized prompts live in `.devspark.work/{git-user}/commands/`
- Committed to git so team members can share and review customizations
- Delete the personalized file to revert to the shared default

### Personalize Command

The `/devspark-personalize` command creates per-user prompt overrides:

```bash
/devspark-personalize specify       # Personalize the /devspark-specify command
/devspark-personalize plan          # Personalize the /devspark-plan command
/devspark-personalize implement     # Personalize the /devspark-implement command
```

---

## Lightweight Workflow Commands

These commands support the Adaptive System Life Cycle Development (ASLCD) approach, providing right-sized processes for tasks of varying complexity.

### Quickfix Command

The `/devspark-quickfix` command enables rapid fixes without full spec overhead:

**Key Features:**

1. **Auto-Classification**: Automatically classifies tasks as bug-fix, hotfix, minor-feature, config-change, or docs-update
2. **Targeted Validation**: Only validates against constitution principles relevant to the task type
3. **Lightweight Records**: Creates minimal documentation at `/.devspark.work/quickfixes/QF-{YYYY}-{NNN}.md`
4. **Completion Tracking**: Supports marking quickfixes complete with commit/PR references
5. **Scope Detection**: Warns when work expands beyond classification limits

**Usage:**

```bash
/devspark-quickfix fix null pointer in UserService
/devspark-quickfix urgent: payment timeout in checkout
/devspark-quickfix complete QF-2026-001
/devspark-quickfix list
```

### Release Command

The `/devspark-release` command verifies and packages the durable Git delta at release boundaries:

**Key Features:**

1. **Durable Delta**: Builds release context from Git commits and durable changed files
2. **Planning Leak Check**: Blocks release when temporary plans remain in the durable delta
3. **Current-Truth Check**: Verifies affected `.knowledge/` content
4. **CHANGELOG Generation**: Updates release notes from shipped behavior
5. **Version Calculation**: Determines MAJOR/MINOR/PATCH from the durable change
6. **Dry Run Mode**: Previews release changes before committing
7. **Work Retention & Cleanup**: Sweeps `.devspark.work/` retention, archives completed specs/quickfixes, flags orphaned in-flight state, and backstops current-knowledge currentness. Release is the **sole** command that ever moves anything into `.archive/{YYYY-MM-DD}/` (or the same dated folder under `archive.root`).

**Usage:**

```bash
/devspark-release              # Auto-calculate version
/devspark-release 2.0.0        # Explicit version
/devspark-release --dry-run    # Preview only
```

### Constitution Evolution Command

The `/devspark-evolve-constitution` command facilitates constitution amendments:

**Key Features:**

1. **Pattern Analysis**: Scans PR reviews and audits for recurring violation patterns
2. **Gap Detection**: Identifies issues not mapped to existing principles
3. **Proposal Generation**: Creates CAP (Constitution Amendment Proposal) documents
4. **Current-Truth Update**: Applies an approved amendment directly to the constitution and affected knowledge
5. **Proposal Cleanup**: Archives applied or rejected proposals under `.archive/{YYYY-MM-DD}/governance/` instead of retaining a history tree in `.devspark.work/`

**Usage:**

```bash
/devspark-evolve-constitution                          # Full analysis
/devspark-evolve-constitution --from-pr #123           # From specific PR
/devspark-evolve-constitution suggest "API versioning" # Manual suggestion
/devspark-evolve-constitution approve CAP-2026-001     # Approve proposal
/devspark-evolve-constitution reject CAP-2026-002 "Too restrictive"
```

---

## PR Review Command

The `/devspark-pr-review` command is a special command that works independently of the spec-driven development workflow:

### Unique Characteristics

1. **Constitution-Only**: Requires only `/.knowledge/governance/constitution.md` - no spec, plan, or tasks needed
2. **Repository-Wide**: Works for any PR in any branch (main, develop, feature, etc.)
3. **Persistent Storage**: Reviews saved to `/.devspark.work/pr-review/pr-{id}.md` with metadata
4. **Version Tracking**: Tracks commit SHA and timestamp for each review
5. **Update Logic**: Handles multiple reviews of same PR with history
6. **GitHub Integration**: Uses GitHub CLI (`gh`) for PR data extraction

### Implementation Notes

- **Script**: Uses dedicated `get-pr-context.{sh,ps1}` scripts (not `check-prerequisites`)
- **No Feature Context**: Doesn't require feature branch or spec directory
- **JSON Output**: Scripts return PR metadata including commit SHA, files changed, diff availability
- **Error Handling**: Graceful degradation when constitution missing or GitHub CLI unavailable

### Agent Integration

When adding new agents, include `/devspark-pr-review` following the same pattern as other commands:

- Markdown format for most agents
- TOML format for Gemini/Qwen
- Script placeholders: `{SCRIPT}` replaced with `get-pr-context` script path
- Argument placeholder: `$ARGUMENTS` for PR number

See `templates/commands/pr-review.md` for the canonical template.

---

## Adding New Agent Support

This section explains how to add support for a new AI agent or assistant.

### Overview

DevSpark supports multiple AI agents through agent-specific entry points, which the quickstart and the release packager both create. Each agent has its own conventions for:

- **Command file formats** (Markdown, TOML, etc.)
- **Directory structures** (`.claude/commands/`, `.windsurf/workflows/`, etc.)
- **Command invocation patterns** (slash commands, CLI tools, etc.)
- **Argument passing conventions** (`$ARGUMENTS`, `{{args}}`, etc.)

### Current Supported Agents

> `agents-registry.json` is the source of truth (`release.commands_dir` per agent). This table is a human-readable mirror — if it ever disagrees with the registry, trust the registry and fix this table.

| Agent                      | Directory              | Format   | CLI Tool        | Description                 |
| -------------------------- | ---------------------- | -------- | --------------- | --------------------------- |
| **Claude Code**            | `.claude/commands/`    | Markdown | `claude`        | Anthropic's Claude Code CLI |
| **Gemini CLI**             | `.gemini/commands/`    | TOML     | `gemini`        | Google's Gemini CLI         |
| **GitHub Copilot**         | `.github/skills/` (`SKILL.md`)         | Markdown | N/A (IDE-based) | GitHub Copilot in VS Code   |
| **Cursor**                 | `.cursor/commands/`    | Markdown | `cursor-agent`  | Cursor CLI                  |
| **Qwen Code**              | `.qwen/commands/`      | TOML     | `qwen`          | Alibaba's Qwen Code CLI     |
| **opencode**               | `.opencode/command/`   | Markdown | `opencode`      | opencode CLI                |
| **Codex CLI**              | `.codex/prompts/`      | Markdown | `codex`         | Codex CLI                   |
| **Windsurf**               | `.windsurf/workflows/` | Markdown | N/A (IDE-based) | Windsurf IDE workflows      |
| **Kilo Code**              | `.kilocode/workflows/` | Markdown | N/A (IDE-based) | Kilo Code IDE               |
| **Auggie CLI**             | `.augment/commands/`   | Markdown | `auggie`        | Auggie CLI                  |
| **Roo Code**               | `.roo/commands/`       | Markdown | N/A (IDE-based) | Roo Code IDE                |
| **CodeBuddy CLI**          | `.codebuddy/commands/` | Markdown | `codebuddy`     | CodeBuddy CLI               |
| **Qoder CLI**              | `.qoder/commands/`     | Markdown | `qodercli`      | Qoder CLI                   |
| **Amazon Q Developer CLI** | `.amazonq/prompts/`    | Markdown | `q`             | Amazon Q Developer CLI      |
| **Amp**                    | `.agents/commands/`    | Markdown | `amp`           | Amp CLI                     |
| **SHAI**                   | `.shai/commands/`      | Markdown | `shai`          | SHAI CLI                    |
| **IBM Bob**                | `.bob/commands/`       | Markdown | N/A (IDE-based) | IBM Bob IDE                 |
| **Antigravity**            | `.gemini/commands/`    | Markdown | N/A (built-in)  | DeepMind Antigravity        |

### Step-by-Step Integration Guide

Follow these steps to add a new agent (using a hypothetical new agent as an example):

#### 1. Add to the shared registry

**IMPORTANT**: Use the actual CLI tool name as the key, not a shortened version.

Add the new agent to `agents-registry.json`. This is the single source of truth for installation, release packaging, and context generation, and no script keeps its own agent list:

```json
{
  "key": "new-agent-cli",
  "name": "New Agent Display Name",
  "folder": ".newagent/",
  "context_file": "AGENTS.md",
  "requires_cli": true,
  "install_url": "https://example.com/install",
  "release": {
    "commands_dir": ".newagent/commands",
    "extension": "md",
    "arg_format": "$ARGUMENTS"
  }
}
```

**Key Design Principle**: The key should match the actual executable name that users install. For example:

- ✅ Use `"cursor-agent"` because the CLI tool is literally called `cursor-agent`
- ❌ Don't use `"cursor"` as a shortcut if the tool is `cursor-agent`

This eliminates the need for special-case mappings throughout the codebase.

**Field Explanations**:

- `name`: Human-readable display name shown to users
- `folder`: Directory where agent-specific files are stored (relative to project root)
- `context_file`: File the agent reads for project guidance
- `install_url`: Installation documentation URL (`null` for IDE-based agents)
- `requires_cli`: Whether the agent needs its own command-line tool installed
- `release`: Where entry points go, their file extension and their argument placeholder. Agents with
  native skills use `skills_dir` instead.

The entry must satisfy `templates/agents-registry.schema.json`; check it with
`python eng/release/validate_agents_registry.py`.

#### 2. Add the quickstart

Add `quickstart/devspark_quickstart_<agent>.md`, following an existing quickstart for an agent with
the same file format. It is the only install, upgrade and repair path.

#### 3. Update the documentation

Add the agent to the table above and to the supported agents section of `README.md`.

#### 4. Build and check a package

```bash
AGENTS=new-agent-cli bash eng/release/create-release-packages.sh v0.0.0
```

The packager reads the registry, so it needs no edit unless the agent introduces a new file format.

## Agent Categories

### CLI-Based Agents

Require a command-line tool to be installed:

- **Claude Code**: `claude` CLI
- **Gemini CLI**: `gemini` CLI
- **Cursor**: `cursor-agent` CLI
- **Qwen Code**: `qwen` CLI
- **opencode**: `opencode` CLI
- **Amazon Q Developer CLI**: `q` CLI
- **CodeBuddy CLI**: `codebuddy` CLI
- **Qoder CLI**: `qodercli` CLI
- **Amp**: `amp` CLI
- **SHAI**: `shai` CLI

### IDE-Based Agents

Work within integrated development environments:

- **GitHub Copilot**: Built into VS Code/compatible editors
- **Windsurf**: Built into Windsurf IDE
- **IBM Bob**: Built into IBM Bob IDE

## Command File Formats

### Markdown Format

Used by: Claude, Cursor, opencode, Windsurf, Amazon Q Developer, Amp, SHAI, IBM Bob

**Standard format:**

```markdown
---
description: "Command description"
---

Command content with {SCRIPT} and $ARGUMENTS placeholders.
```

**GitHub Copilot Agent Skill format** (`.github/skills/devspark-<command>/SKILL.md`):

```markdown
---
name: devspark-command-name
description: "Command description"
user-invocable: true
disable-model-invocation: true
---

Prompt resolution and user-input instructions.
```

### TOML Format

Used by: Gemini, Qwen

```toml
description = "Command description"

prompt = """
Command content with {SCRIPT} and {{args}} placeholders.
"""
```

## Directory Conventions

- **CLI agents**: Usually `.<agent-name>/commands/`
- **IDE agents**: Follow IDE-specific patterns:
  - Copilot: `.github/skills/`
  - Cursor: `.cursor/commands/`
  - Windsurf: `.windsurf/workflows/`

## Argument Patterns

Different agents use different argument placeholders:

- **Markdown/prompt-based**: `$ARGUMENTS`
- **TOML-based**: `{{args}}`
- **Script placeholders**: `{SCRIPT}` (replaced with actual script path)
- **Agent placeholders**: `__AGENT__` (replaced with agent name)

## Testing New Agent Integration

1. **Build test**: Run package creation script locally
2. **Quickstart test**: Run the agent's quickstart guide against a scratch repo and confirm the new agent's shims/prompts install correctly
3. **File generation**: Verify correct directory structure and files
4. **Command validation**: Ensure generated commands work with the agent
5. **Context update**: Test agent context update scripts

## Common Pitfalls

1. **Using shorthand keys instead of actual CLI tool names**: Always use the actual executable name as the registry key (e.g., `"cursor-agent"` not `"cursor"`). This prevents the need for special-case mappings throughout the codebase.
2. **Forgetting update scripts**: Both bash and PowerShell scripts must be updated when adding new agents.
3. **Incorrect `requires_cli` value**: Set to `True` only for agents that actually have CLI tools to check; set to `False` for IDE-based agents.
4. **Wrong argument format**: Use correct placeholder format for each agent type (`$ARGUMENTS` for Markdown, `{{args}}` for TOML).
5. **Directory naming**: Follow agent-specific conventions exactly (check existing agents for patterns).
6. **Help text inconsistency**: Update all user-facing text consistently (help strings, docstrings, README, error messages).

## Future Considerations

When adding new agents:

- Consider the agent's native command/workflow patterns
- Ensure compatibility with the Spec-Driven Development process
- Document any special requirements or limitations
- Update this guide with lessons learned
- Verify the actual CLI tool name before adding it to `agents-registry.json`

---

*This documentation should be updated whenever new agents are added to maintain accuracy and completeness.*
<!-- DEVSPARK SHARED CONTEXT:END -->

