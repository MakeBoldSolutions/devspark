# Upgrade DevSpark

Upgrades refresh framework-owned files while preserving repository-owned work and truth.

## Ownership Boundary

| Root | Upgrade behavior |
|---|---|
| `.devspark/` | Refresh from the versioned distribution manifest, and remove any file the manifest does not list |
| `.devspark.work/` | Preserve active plans, overrides, configuration, and operational work products |
| `.knowledge/` | Preserve all current authoritative knowledge, including published guidance under `.knowledge/guides/` |
| `.archive/` | Preserve; never read, listed, or modified by upgrade |

Use the agent-specific [quickstart](quickstart.md) as the canonical manifest-driven install and upgrade procedure. Run `/devspark-upgrade --dry-run` to inspect a local upgrade before applying it. The four roots are described in [How It Works](how-it-works.md#four-roots).

The manifest is the complete list of framework files. After an Update or Repair, `.devspark/defaults/`, `.devspark/templates/` and `.devspark/scripts/` hold exactly the files the manifest lists, so an upgraded install matches a fresh one. Files that a release dropped or renamed are removed. Customizations are never affected, because they live in `.devspark.work/`.

## Upgrading to 9.9.0

Run your agent's [quickstart](quickstart.md) in Update Mode. No migration or new dependency is
required. Existing `ready` roadmap items remain valid in DevSpark; other tools may require changing
them to `proposed`. The roadmap and test-portability changes were already included in 9.8.0.

## Upgrading to 9.8.0

Run your agent's [quickstart](quickstart.md) in Update Mode. No migration, schema or dependency is
required. Two commands are added, `/devspark-release-hotfix` and `/devspark-cherry-pick`.

- **Release and hotfix branches.** `/devspark-quickfix` and `/devspark-merge-from-main` now stop on
  `release/*` and `NNN-hotfix-*` branches; use the hotfix command for a deployed fix. See
  [Releases and production hotfixes](../guides/release-management.md).
- **macOS.** The Bash helper scripts run on the system `/bin/bash`, so Homebrew `bash` on `PATH`
  is no longer needed.
- **Spec closeout.** Repositories that never name a Prospective Spec see no change.

## Upgrading to 9.7.0

Run your agent's [quickstart](quickstart.md) in Update Mode. No migration, new command, schema or
dependency is required.

- **Roadmap Vision.** Existing roadmaps without `vision.md` keep working unchanged. Ask
  `/devspark-roadmap` to define the Vision when you want one; it writes `vision.md` only after you
  confirm it. A shared roadmap that uses another filename names it with `vision` in
  `.devspark-roadmap.json`; see the [roadmap guide](../guides/roadmap-guide.md).
- **PR review.** A review can now list outstanding non-blocking conditions, such as a pending
  pipeline. The host's branch policies and pipelines still decide whether the PR can merge.

## Upgrading to 9.6.0

Run your agent's [quickstart](quickstart.md) in Update Mode. No migration, new command, schema or
dependency is required.

- **Shared roadmaps.** A repository that sets `roadmap.root` to a shared roadmap now works with the
  stock `/devspark-roadmap`, `/devspark-specify` and `/devspark-release`. If the roadmap keeps
  existing paths or two-digit ids, its owner adds `.devspark-roadmap.json`; see the
  [roadmap guide](../guides/roadmap-guide.md). Team overrides that only bridged to the source checker
  can be deleted after the upgrade.
- **PowerShell 7.** Every PowerShell helper script declares `#requires -Version 7.0`. Automation
  that ran the thin Python wrappers from Windows PowerShell 5.1 must use `pwsh` or the Bash twin.
- **Archive outside the repository.** Setting `archive.root` is optional. Keep the same root for every
  run of one release, and commit the archived files in the repository that owns that folder.

## Upgrading to 9.5.2

Run your agent's [quickstart](quickstart.md) in Update Mode. No migration is required.

Team overrides of `pr-review` that restart full discovery on every re-review now diverge from the
stock prompt, which continues an existing review as a terminal UPDATE. Reconcile them deliberately.

## Upgrading to 9.5.1

Run your agent's [quickstart](quickstart.md) in Update Mode. No migration is required. This patch
updates the stock scope, review, remediation and evidence-reuse instructions; existing mandatory
gates and independent-review requirements remain in force.

Team and personal command overrides in `.devspark.work/` are preserved and can shadow the new stock
instructions. Compare overrides for `pr-review` and `address-pr-review`, and any team test policy,
with the updated defaults. Reconcile requirements for every review dimension, per-fix test reruns,
automatic HIGH test failures or blanket evidence invalidation after merges. Keep deliberate
repository requirements explicit rather than silently removing them. Also carry explicit operating
assumptions through customized Specify, Implement and Create PR prompts.

See [Review and Audit](../guides/review-and-audit.md) for the resulting workflow. A single-user,
single-environment scope applies when explicitly declared; it is not a new default for every project.

## Upgrading to 9.4.1

Run your agent's [quickstart](quickstart.md) in Update Mode. Step 9.5 then removes framework files the manifest no longer lists, such as the `create-new-feature` and `validate-knowledge-coverage` scripts left behind by earlier upgrades, and reports each file it removes. Nothing outside `.devspark/` changes. If a team script or CI step still calls a removed file, rebuild it on the current stock script or keep a copy as an override in `.devspark.work/scripts/`.

## Upgrading to 9.4

DevSpark 9.4 needs no conversion script, and existing work is never migrated into the new format. Run your agent's [quickstart](quickstart.md) in Update Mode, or install it fresh. Afterwards:

- **New work** starts with `/devspark-specify` on a `NNN-work-*` branch, with no route question and no planning file. In a later session `/devspark-next` resumes it.
- **Active v9.3 work continues as it was.** A full-spec bundle keeps its plan, tasks and Planning Review route, a quick spec continues to implementation, and an open quickfix record continues to `/devspark-implement`. `/devspark-next` resolves each one from its recorded files, and nothing is rewritten.
- **Retired creation paths.** DevSpark no longer creates a new full-spec or quick-spec bundle. `create-new-feature.sh` and `.ps1` are no longer shipped, and `new-branch` accepts only `--type work` and `--type fix`; any other type exits `1` with `type must be one of: fix, work` and creates nothing. No 9.4 command calls them, and the quickstart's Update Mode removes the copies in `.devspark/scripts/` because the manifest no longer lists them. A team override or CI step that calls them, or passes `spec` or `quick` to `new-branch`, must be rebuilt on the current stock `/devspark-specify`. `/devspark-upgrade` lists such an override as orphaned.
- **`create-pr` exit codes.** `create-pr.ps1` create and update mode now exit `1` on a refusal or failure and `0` only on `status: ok`, as `create-pr.sh` already did. The JSON output is unchanged, so a PowerShell caller that treated exit `0` as "the script ran" should read the JSON on a non-zero exit too.
- **Required obligations need evidence.** When `work.md` declares `## Required Obligations`, delivery is refused until each entry is checked with its `Authority:` and a traceable reference to the satisfying evidence or decision, such as a repository path, commit, review or approval id, or link. See [Assurance as needed](how-it-works.md#assurance-as-needed).
- **Drift.** `/devspark-upgrade --dry-run` reports a stale version stamp, missing or orphaned skills, and overrides that shadow a changed stock command. Re-run the quickstart in Repair Mode to restore missing framework files.
- **Rollback.** The upgrade changes only framework-owned files, so revert the commit that applied it to return to 9.3. Your work, Knowledge and overrides are untouched either way.

## Upgrading to 9.3

DevSpark 9.3 needs no conversion script and no rewrite of existing specifications, tasks or Knowledge. Run your agent's [quickstart](quickstart.md) in Update Mode. Existing artifacts stay readable:

- Per-requirement Knowledge stubs (`knowledge/fr-NNN.md`) and `code_ref` / `knowledge_ref` task suffixes from earlier versions are ignored, not rejected, and are not required for archiving. Delete them whenever convenient.
- `last_verified` stays valid on Knowledge documents and is now optional. A date alone never blocks a change.
- `index.json` and `coverage.json` are optional build output. If your CI or scripts compare them, switch to `python scripts/build_knowledge_index.py --repo-root . --check`, which now only confirms the Knowledge builds.
- Scripts that read `/devspark-release` context (`KNOWLEDGE_INDEX_PRESENT`, `KNOWLEDGE_INDEX_CURRENT`) should read `KNOWLEDGE_BUILDS`, and scripts that read the `INDEX_FRESH` field of `explain-context` output should drop it. The `/devspark-create-pr` readiness result is now `ready`, `not-applicable`, `unknown` or `blocked`, and `check-planning-references` no longer emits `linkage_findings`.
- `validate-knowledge-coverage.sh` and `.ps1` are no longer shipped. No 9.3 command calls them, and the quickstart's Update Mode removes the copies in `.devspark/scripts/` because the manifest no longer lists them. Remove any CI step that invokes them.

## Upgrading from 8.x

DevSpark 9.0 is a breaking release: every skill is invoked with a `/devspark-<command>` slash command (for example `/devspark-plan`), and GitHub Copilot installs each one as a native Agent Skill under `.github/skills/`. The 8.x entry points (`.github/agents/devspark.<command>.agent.md` and `.github/prompts/devspark.<command>.prompt.md` for Copilot, or `devspark.<command>.<ext>` in another agent's commands directory) would list every skill twice, so the upgrade retires them. There is no dotted alias, fallback, or compatibility mode.

Run your agent's [quickstart](quickstart.md). When it detects an 8.x install it:

1. installs the 9.0 skill entry points (native Agent Skills for Copilot, platform-specific command or prompt shims for other agents) first, and never blocks that install on a retirement problem;
2. lists exactly what it will retire and asks **once** for confirmation, and changes nothing without a yes;
3. deletes unmodified managed entry points, and prunes only the managed `chat.promptFilesRecommendations` keys in `.vscode/settings.json`;
4. moves any entry point you edited, byte-for-byte, to `.devspark.work/migration/8.x-entry-points/` instead of deleting it, and reports it;
5. reports any conflict, such as an existing `devspark-<command>` skill folder that is not DevSpark's, for you to rename or remove. It never overwrites it.

Your customizations are not touched. `.devspark.work/commands/` (team) and `.devspark.work/{git-user}/commands/` (developer) keep resolving before the distributed default, and `.knowledge/`, `.archive/` and your active plans are left alone. To keep an edit from a quarantined entry point, recreate it as a customization in `.devspark.work/commands/devspark.<command>.md` (team) or `.devspark.work/{git-user}/commands/devspark.<command>.md` (developer).

Running the upgrade again lists nothing and changes nothing. The upgrade leaves no marker or flag behind.

## Add your own command

A team can add a command that DevSpark does not ship, such as a release-notes writer or a content review.

1. Write the prompt at `.devspark.work/commands/devspark.<name>.md`. Start it with frontmatter that has a `description`:

   ```markdown
   ---
   description: Review a draft article against our style guide.
   ---

   Review the article the user names below.

   $ARGUMENTS
   ```

2. Run your agent's [quickstart](quickstart.md) again. It creates the entry point, so the command runs as `/devspark-<name>`.
3. Commit the prompt and the entry point.

Upgrades keep both. The upgrade report lists your commands separately and tells you when a new stock command has the same name as one of yours: your prompt still wins, so rename it if you want the stock one. If you delete the prompt, the next upgrade offers to remove its entry point.

If your team uses several agents, run each agent's quickstart once. A prompt in `.devspark.work/{git-user}/commands/` is personal, so it does not get a shared entry point.

## After Upgrade

Check that:

- `.devspark/VERSION` reports the installed version;
- all stock skills have `/devspark-<command>` slash-command entry points (for GitHub Copilot, `.github/skills/devspark-<command>/SKILL.md`);
- no unmodified 8.x entry point remains, and anything you edited is in `.devspark.work/migration/8.x-entry-points/`;
- team and personal overrides still resolve before stock files;
- overrides contain no legacy root references;
- both PowerShell and Bash script adapters are present;
- `.devspark/defaults/`, `.devspark/templates/` and `.devspark/scripts/` contain no file the manifest does not list;
- `.devspark/templates/skills/` is complete;
- `.devspark.work/devspark.user.json` is ignored by Git;
- the constitution resolves from `.knowledge/governance/constitution.md`.

Never copy repository-owned files into `.devspark/` to make an upgrade pass. Fix path resolution or
migrate ownership explicitly.
