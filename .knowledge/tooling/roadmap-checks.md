---
id: roadmap-checks
type: authoritative-reference
title: "Roadmap consistency checks"
appliesTo:
  - scripts/roadmap-check.py
  - scripts/bash/roadmap-check.sh
  - scripts/powershell/roadmap-check.ps1
  - templates/commands/roadmap.md
---

<!-- markdownlint-disable MD025 -->

# Roadmap consistency checks

A roadmap is optional. `scripts/roadmap-check.py` checks the structure of one when it exists, and treats
a missing roadmap as normal. The roadmap, specify and pull request review commands use it, through Bash
and PowerShell entry points.

- `check` lists the Prospective Specs and reports structural problems.
- `locate <id>` reports one Prospective Spec and the status of its dependencies.
- `audit` compares each Prospective Spec's status with the work records that deliver it. It also reports
  unfinished work that has no owner, and active specs that no scanned record is still delivering.
- `repair` plans mechanical fixes to item placement and broken local links. It writes only with
  `--apply`, and only inside the roadmap folder.

A Prospective Spec closes when its development work merges. Deployment, activation, approval and
monitoring never keep it open. Until it closes, each piece of unfinished work is left for a later slice of
the same spec, moved to another spec, tracked in an existing record, or dropped with a reason.

The roadmap folder is `--root` when given, then `roadmap.root` in `.devspark.work/devspark.json`, then
`.devspark.work/roadmap/`. The script never reads the network, changes Git state, or advances a status.
People and the roadmap command decide what a status should be.
