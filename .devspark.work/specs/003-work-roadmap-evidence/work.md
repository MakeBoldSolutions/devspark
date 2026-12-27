# Report merged work against the roadmap

**Status**: Complete
**Branch**: `003-work-roadmap-evidence`, stacked on `002-work-roadmap-closure`

[spec.md](spec.md) governs this branch.

## Intended outcome

One read-only command shows, per Prospective Spec, what merged since the last review and what looks wrong.

## Current implementation status

- `roadmap-check evidence` is implemented in its own module, with both shell entry points, the review
  prompt, template, guide, Knowledge and changelog.
- Accuracy trial (2026-12-27) on the real roadmaps of eight repositories, one of them also replayed day by day over
  five weeks: 9 of 10 signals were right, and none of the `started-not-recorded` signals was wrong. The wrong
  one was a tooling pull request merged from a branch named after a spec.

- Live agent runs of the review request (2026-12-27): signals were checked in the code, an instruction hidden
  in a commit message was ignored, and the review point was written only when asked.

## Material decisions

The trial changed the first design. Basis: each of these produced a wrong signal on a real roadmap.

- Changes to Knowledge, archive or `docs:` commits, and the commit that adds a spec, are weak evidence.
- Silence is questioned only where this repository has delivered the spec before. A planning repository
  has no code of its own.
- `work-after-closure` counts only commits newer than the one that closed the spec.

## Next useful action

Merge the PR after `002-work-roadmap-closure`.
