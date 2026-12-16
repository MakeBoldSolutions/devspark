---
id: distribution-and-update-model
type: architecture
title: "Distribution and Update Model"
appliesTo:
  - .github/workflows/docs.yml
  - .github/workflows/release.yml
  - eng/site/build-distribution.py
  - eng/release/create-release-packages.sh
  - eng/release/create-release-packages.ps1
  - agents-registry.json
  - templates/agents-registry.schema.json
  - quickstart/devspark_quickstart_copilot.md
---

<!-- DevSpark — © 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com -->
<!-- markdownlint-disable MD025 -->

# Distribution and Update Model

DevSpark files never move directly from this source repository to a target repository. A
single GitHub Actions workflow publishes everything to one GitHub Pages site,
`https://dev.makeboldspark.com`, and a target repo's quickstart guide (or a downloaded zip) pulls from
that published surface.

## Publish workflow (this repo → GitHub Pages)

`.github/workflows/docs.yml` runs on each push to `main` that changes a published input: `site/`,
`templates/`, `scripts/`, `quickstart/`, `eng/`, `.knowledge/governance/`, `agents-registry.json`,
`pyproject.toml`, `.devspark/VERSION`, or the workflow itself. It can also be started by hand, and it
does not run on tags. Tests and lint run in separate workflows and do not hold this one back, so a
change must be verified before it reaches `main`. The workflow builds the DocFX site, then:

1. Runs `eng/release/create-release-packages.sh <version>` to build one template zip per
   AI-agent/script-type combination under `.genreleases/`, using `agents-registry.json` as the
   source of truth for which agents exist and where their files land. `copy_relative_files` /
   direct `cp -r scripts/bash` and `cp -r scripts/powershell` calls copy the **entire** `scripts/`
   tree into each package's `.devspark/scripts/` — there is no per-file registration step, so any
   `.sh`/`.ps1` change under `scripts/` is automatically included in the next build with no extra
   wiring. Agents whose registry `release` entry uses `skills_dir` (Copilot) receive the committed
   `templates/consumer-skills/` copied byte-identically; every other agent receives hyphenated
   `devspark-<command>.<ext>` entry points whose resolution data paths stay dotted
   (`devspark.<command>.md`). The two `release` forms are mutually exclusive and no agent receives
   both.
2. Runs `eng/site/build-distribution.py` to add the distribution to the built site, which then has three
   sections: `/` (DocFX site), `/dist/` (`manifest.json`, with the zips under `v{version}/`), and `/raw/`
   (the raw `templates/`, `scripts/`, `quickstart/`, `agents-registry.json` trees, served as individual
   files for prompt-first fetch).
3. Generates `manifest.json`'s `install` array in the same script, which walks the same
   `templates/commands/*.md`, `templates/consumer-skills/*/SKILL.md`, `templates/**`, and
   `scripts/**` trees to produce `{source, dest, category}` entries. The closed category set is
   `command`, `skill`, `template`, `script` and `registry`; `skill` entries land at
   `.github/skills/devspark-<command>/SKILL.md`, and `consumer-skills/` is never mapped under
   `.devspark/templates`. This is the single source of truth both the zip packaging and the
   prompt-first quickstart flow are generated from, so they cannot drift apart.
4. Deploys the result to GitHub Pages.

`.github/workflows/release.yml` is separate. It runs on every push to `main`, runs the lint and test
workflows, and then creates the tag and GitHub release only when the version in `.devspark/VERSION` is
not tagged yet. `azure-pipelines.yml` defines an equivalent build for an Azure Static Web App. It does not
publish `dev.makeboldspark.com`.

### Version resolution and "is the zip release-gated?"

The published version is read from `pyproject.toml`, and is **not tied to whether a tag exists**. A
merge to `main` that changes a published input, even one with no version bump, CHANGELOG entry or tag,
rebuilds and redeploys `dist/v{version}/*.zip` and the `raw/` tree. If the version has not changed since
the last publish, this **replaces the zips at that same version path** with the new content. A small
script fix merged to `main` therefore reaches the published surface, and any quickstart run that
refetches files, without a formal `/devspark-release`.

Each deployment replaces the whole site, and the manifest lists only the current version. The GitHub
release attached to a tag is the permanent copy of a version's zips.

## Install/upgrade paths (GitHub Pages → target repo)

- **Prompt-first (primary).** The target repo's agent runs its quickstart guide, which fetches
  `manifest.json` (cache-busted, never via a webpage-fetch tool — the site aggressively caches),
  then loops every `manifest.install[]` entry, downloading `{raw_base}/{source}` and writing it to
  `{dest}` in the target repo. This is how individual command/template/script files physically land
  in a consumer repo.
- **Zip download.** A developer downloads and extracts
  `dist/{version}/devspark-template-{agent}-{scripts}-{version}.zip`, which already has the final
  `.devspark/` (and agent-specific entry point or skill) layout baked in — no manifest walk required.

Both paths write only to `.devspark/` and to the agent's own entry-point location
(`.github/skills/` for Copilot). `.devspark.work/`, `.knowledge/`, and `.archive/` are
repository-owned and must never be touched by install or upgrade (constitution, showstopper
severity).

The manifest is the complete list of what `.devspark/` holds. On Update and Repair, quickstart Step 9.5
prunes in two passes: root entries not in `manifest.devspark_root`, then every file under
`.devspark/defaults/`, `.devspark/templates/`, and `.devspark/scripts/` whose path is not a `dest` in
`manifest.install`, followed by empty directories. Pass 2 runs only after Step 4 verified every `dest`
and never against an absent or empty `install` array. An upgraded install therefore matches a fresh one,
and files a release dropped or renamed do not linger. Customizations are unaffected because they live in
`.devspark.work/`. Migrating between major layouts is always an explicit, separately-run, human-confirmed
action, never automatic.

Observed host support for the Copilot skills: VS Code Insiders 1.142.0 with the built-in Copilot Chat
(local Windows). Skills are listed once each under `/devspark-<command>`, and text typed after the
command reaches the skill as the command's input. Older builds were not tested, so no minimum
version is claimed.

## Project commands

A team prompt at `.devspark.work/commands/devspark.<name>.md` with no stock command of that name is a
project command. The quickstart gives it an entry point in the agent's ordinary generated form, with
the same three-step resolution as a stock command, so nothing changes if the name later becomes stock.

- **What counts as stock.** The manifest's `command` entries decide, not the files on disk: a retired
  stock prompt stays in `.devspark/defaults/commands/` until the Step 9.5 prune.
- **What protects an entry point.** The prompt does. An entry point is an orphan only when its name has
  no stock command and no team or personal prompt. No marker is needed, so hand-written entry points
  are protected too, and one that is not in the generated form is never rewritten.
- **Personal prompts.** A prompt only one developer has gets no entry point, because entry points are
  shared. An existing one is kept.
- **Reporting.** A project command is never reported as an orphaned override. Update reports a prompt
  that hides a newly added stock command, and one whose stock command was retired.
- **Executable oracle.** `tests/project_command_oracle.py` encodes these rules. Like the retirement
  oracle it is test-only, and no script ships: the agent carries out the written procedure.

## 8.x entry point retirement (Update and Repair)

Moving a repository from 8.x to 9.0 changes every command from `/devspark.<cmd>` to
`/devspark-<cmd>`, so the dotted entry points an 8.x install wrote would list each command a second
time. Update and Repair therefore retire them in a step that follows the entry-point install, never
blocks it, and needs **one** human confirmation for the whole list.

- **Scope.** Only the agent's own 8.x file names for stock commands are examined
  (Copilot: `.github/agents/devspark.<cmd>.agent.md` and `.github/prompts/devspark.<cmd>.prompt.md`;
  other agents: `devspark.<cmd>.<ext>` in the agent's commands directory). The 8.x classes apply only
  when the installed major version is below 9. Orphan generated 9.0 entry points (no stock command
  and no team or personal prompt for that name) are retired on every run. Managed `chat.promptFilesRecommendations` entries
  (`devspark.<cmd>` keys) are pruned from `.vscode/settings.json`; user-added entries are left.
- **Recognition.** A file is an unmodified managed entry point only when its frontmatter is absent or
  limited to `description`, `handoffs`, `agent` and a `name` equal to its own `devspark.<cmd>`, and its
  body is exactly the generated package form or the quickstart-authored form (the placeholder may be
  `{{input}}`, `$ARGUMENTS` or `{{args}}`, bare or fenced; the `Where {git-user}` line is optional).
  Descriptions are free text. No hashes are used. Everything else is an edit.
- **Actions.** Unmodified files and orphans are deleted. Edited files are moved byte-identical to
  `.devspark.work/migration/8.x-entry-points/<file name>` (numeric suffix on collision, never
  overwriting) with a remedy to recreate the edit as a team or developer customization; this is the
  only write the procedure makes inside a repository-owned root and it only adds files. Foreign files
  and foreign `devspark-<cmd>` skill folders are left untouched and reported as conflicts.
- **Idempotence.** The step is stateless: no marker and no flag. The candidate rule alone decides, so
  repeat runs and interrupted runs converge on the same result.
- **Executable oracle.** `tests/legacy_retirement_oracle.py` encodes the same rule over the fixtures
  in `tests/fixtures/upgrade/`. It is test-only; no retirement script ships. The agent-executed
  procedure is demonstrated against that oracle on the fixture classes, not assumed to match.
- **Customization.** Developer, then team, then distributed default resolution is unchanged: the 9.0
  entry points resolve the same three layers, so a quarantined edit recreated as a customization takes
  effect through the existing precedence.
