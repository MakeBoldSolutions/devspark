# Roadmap closure and delivery evidence

**Status**: In Progress
**Branch**: `002-work-roadmap-closure`
**Basis**: repository at `da9f615` (9.11.0)

[spec.md](spec.md) covers when a Prospective Spec closes, where unfinished work goes, optional follow-ups and
audit gaps. The report of merged work against the roadmap has its own branch, `003-work-roadmap-evidence`,
which builds on this one.

## Intended outcome

A Prospective Spec closes when its development work merges, and nothing left unfinished can disappear
when it does.

## Material decisions

- Merge closes a spec. Basis: `Roadmap.audit` already reports `ps-closable` on that rule, while the
  prompts and template also demand post-deploy evidence.
- Follow-ups stay optional and small. An existing tracker reference is equally valid, because the
  product Vision rules out replacing issue tracking.
- A follow-up names its specs; a spec does not name its follow-ups. One direction cannot disagree with
  itself.
- `later slice` names no id, because it can only mean the spec the record already delivers.
- No new slash command and no new layout key. Released checkers reject unknown layout keys outright.

## Unresolved decisions

None block delivery. `spec.md` lists choices to confirm, with the default that applies otherwise.

## Current implementation status

- Slice A of `spec.md` (audit gaps) is implemented: `leftover-moved-to-itself` and `ps-idle`, with tests,
  the `/devspark-roadmap` prompt, the roadmap guide, Knowledge and an Unreleased changelog entry.
- Slice B (one closing rule, `later slice`, `tracked in`) is implemented in the audit, the prompts, the
  template, the guide and the changelog.
- Slice C (follow-ups) is implemented: parsing, findings, payload keys, `--as-of`/`-AsOf`, link upkeep on
  repair and release, `tracked in fu-NNN` validation, the `/devspark-roadmap` requests, the template, the
  closeout contract, the guide, Knowledge and the changelog. The Bash wrapper needed no change because it
  passes every argument through; the PowerShell one declares its parameters.
- Live agent runs of the released and changed prompts (2026-12-27) covered specify, audit, closeout, ready
  and follow-ups, plus PR review of a record that loses leftovers. They led to three prompt and message
  corrections. The PR review of a clean closing record is still to be read.

## Next useful action

Read the last PR review results, then open the PR with the live-run evidence.
