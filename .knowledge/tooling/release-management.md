---
id: release-management
type: authoritative-reference
title: "Release and hotfix safety"
appliesTo:
  - scripts/release-branch.py
  - scripts/release-context.py
  - scripts/release-archive.py
  - scripts/bash/new-branch.sh
  - scripts/powershell/new-branch.ps1
  - templates/commands/release.md
  - templates/commands/release-hotfix.md
  - templates/commands/cherry-pick.md
---

<!-- markdownlint-disable MD025 -->

# Release and hotfix safety

The standard release seals `main`, owns the full cleanup/archive workflow, and offers a branch
cut from its immutable tag. A delayed cut requires a tag reachable from `main`.

`scripts/release-context.py` is the read-only start of a standard release. It reports the Git changes
since the last tag, leaked planning references, stray release files, whether the Knowledge builds, and
which work bundles are complete enough to archive.

`scripts/release-archive.py` moves that completed work into the dated archive folder. It uses the
release context's eligibility rules instead of its own. `plan` writes nothing, `apply` records the moves
in a manifest before making them and can resume after an interruption, and `validate` checks the manifest
against the result. It never overwrites archived files, and it reports untracked files for a decision
instead of moving them. For an archive outside the repository, each file is copied and hash-checked
before the original is removed.

A hotfix starts at a verified deployed commit, never implicitly at `main` or an undeployed
release-branch tip. A legacy bootstrap creates refs at that commit without a new source commit
or archival. Deployment evidence is supplied by the calling agent after read-only verification
against the configured service; local helpers validate consistency, not authenticity or freshness.
Different deployed target commits require explicit target selection.

The shared Python release engine has Bash and PowerShell entry points. Branch creation reuses
the unified allocator with explicit bases. Explicit-base operations require a clean worktree.
Hotfix checks reject changes outside confirmed scope and undeployed commits from `main`.
Finishing verifies the merged patch before tagging. These helpers never deploy, push, open PRs,
run project-specific tests or change host policies; command prompts own those authorized steps.
Automatic deployment queries and cumulative history generation remain separate integrations.

Cherry-pick accepts one non-merge commit, checks ancestry and stable patch identity for duplicate
application, and creates a fresh target-based work branch before `cherry-pick -x`. Conflicts abort
without resolution; mismatched patches require human review. Ports remain open until merged or
explicitly marked not needed with a reason in the canonical history.

Quickfix and merge-from-main reject release/hotfix branches. Retain the release branch while any
target runs its line; then lock and retain it. Never merge a whole release branch back into `main`.
Keep hotfix records live until port decisions are reflected in canonical history; standard release
must request an owner decision for any unclassified work area rather than archive it blindly.
