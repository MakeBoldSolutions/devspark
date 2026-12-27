---
source: "DevSpark — © 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com"
devspark_version: "9.11.0"
classification: full-spec
risk_level: medium
target_workflow: specify-full
required_artifacts: spec, plan, tasks
recommended_next_step: plan
required_gates: checklist, analyze, critic
depends_on: []
supersedes: []
participants:
  owner: human
  planner: ai
  implementer: ai
  reviewer: human
  critic: ai
  scribe: ai
---

# Feature Specification: Close specs on merge without losing work

**Feature Branch**: `002-work-roadmap-closure`
**Created**: 2026-12-27
**Status**: Complete
**Input**: Improve how DevSpark roadmaps close Prospective Specs, track rollout work and account for leftovers.

## Product Owner TLDR

A roadmap item should close when its code is merged. Today DevSpark says that, but also says the item
must wait for evidence that only exists after deployment, so finished work can look unfinished for weeks.
This change makes merging the only closing rule and gives the remaining work a visible place: a later
slice, another roadmap item, or a follow-up with an owner and a review date. It also fixes gaps that let
unfinished work vanish without a warning. Roadmaps that do not use the new options keep working.

## Rationale Summary

### Core Problem

DevSpark gives two answers to "is this Prospective Spec (PS) finished?", and its audit accepts records
that lose unfinished work.

Observed at `da9f615`. The audit cases were reproduced against `scripts/roadmap-check.py` in a scratch
repository:

| # | Situation | Today |
|---|---|---|
| 1 | Final PR merged, a post-deploy check is still open | `roadmap-check audit` reports `ps-closable`. `roadmap-template.md`, `roadmap.md`, `closeout.md`, `specify.md` and the guide say to wait for the evidence. |
| 2 | `closes_ps: yes`, leftover `moved to` the same PS | No finding about the leftover. Once the PS is `complete`, the audit is clean and the work is gone. |
| 3 | `closes_ps: no`, leftover `moved to` the same PS | No finding. Authors use this to mean "next PR", because nothing else says it. |
| 4 | A leftover belongs to a later PR of the same PS | No valid wording. A `Complete` record fails with `disposition-incomplete` unless the author invents a new PS. |
| 5 | Every record for an active PS is `Complete` with `closes_ps: no` | No finding. The PS stays `active` with nobody working on it. |

### Decision Summary

1. **Merge closes a PS.** Deployment, activation, approval and monitoring never hold one open.
2. **Two new dispositions.** `later slice` keeps work in the same PS. `tracked in <reference>` hands
   non-development work to a follow-up or an existing tracker.
3. **Follow-ups are optional.** `follow-ups.md` holds small `fu-NNN` entries, each with an owner and a
   review date.
4. **Links run one way.** A follow-up lists its specs. `locate` works out the reverse, so no second list
   can fall out of date.
5. **The audit reports contradictions and stalls.** Certain contradictions are errors. Situations a
   person must judge are warnings.

### Key Drivers

- The engine and the prose must state one rule, or different agents will act on different ones.
- A tracker without review dates collects entries nobody closes.
- The product Vision excludes replacing issue tracking, so an external reference must be enough.

### Source Inputs

- `scripts/roadmap-check.py`: `audit`, `load`, `parse`, `documents`, `next_id`, `payload`, `roadmap_layout`
- `templates/roadmap-template.md`, section "Status"
- `templates/commands/`: `specify.md` (Continuity), `roadmap.md` (Close from delivery), `closeout.md`,
  `pr-review.md` (section 6e, `PRD7`)
- `templates/closeout-contract.md` section 4.1 and `templates/verification-contract.md` section 2.3
- `site/src/why/vision.md`, sections "What DevSpark is not" and "Nonnegotiable constraints"

### Reviewer Guidance

- Check that no rule here weakens a pre-merge obligation. Only post-merge work moves out of the PS.
- Check FR-024: an existing file that happens to be called `follow-ups.md` must stay untouched and
  unreported.
- Check that every place stating the closing rule changes in the same PR (FR-005).

## Minimum Sufficient Change

```yaml
minimum_sufficient_change:
  minimum_valuable_outcome: "A PS closes on merge, and every leftover has a valid, audited destination"
  explicitly_not_required:
    - "A new slash command, a dashboard or progress percentages"
    - "Creating or updating work items in an external tracker"
    - "Checking that an external tracker reference exists"
    - "A configurable follow-ups file name"
    - "Automatic status changes, or automatic clearing of blockers"
    - "Migrating existing roadmaps or removing the ready status"
    - "Reporting merged work that no record names; branch 003-work-roadmap-evidence specifies that"
  acceptable_manual_operations:
    - "The developer confirms every PS closure and every follow-up change"
    - "Teams reword old self-moves when they next touch the record"
```

## User Scenarios & Testing

### User Story 1 - The audit catches work that would disappear (Priority: P1)

A developer finishes a branch and records what is left. If the record contradicts itself, the audit says
so before the PS closes.

**Why this priority**: It fixes a defect in released behavior, needs no new concept, and can ship alone.

**Independent Test**: Run `audit` on fixture records with self-moves and idle specs; compare the findings.

**Acceptance Scenarios**:

1. **Given** a record for `ps-001` with `closes_ps: yes`, **When** a leftover is `moved to ps-001`,
   **Then** the audit reports the error `leftover-moved-to-itself`.
2. **Given** the same record after `ps-001` is `complete`, **When** the audit runs, **Then** it still
   reports that error.
3. **Given** a record with `closes_ps: no`, **When** a leftover is `moved to` its own PS, **Then** the
   audit reports a warning that suggests `later slice`, and still exits `0`.
4. **Given** an active PS whose records are all `Complete` with `closes_ps: no`, **When** the audit runs,
   **Then** it reports the warning `ps-idle`.
5. **Given** a roadmap with `legacy_ids`, **When** a `ps-007` record says `moved to PS-07`, **Then** it
   counts as a self-move.

---

### User Story 2 - A spec closes when its code merges (Priority: P1)

A tech lead merges the final PR for a PS and closes it that day, although production enablement is
scheduled for next month.

**Why this priority**: This is the main outcome. Without it the roadmap misstates what is left to build.

**Independent Test**: Read every prompt, template and guide that states the closing rule and confirm they
agree; run a closing record with an open post-deploy item through the flow.

**Acceptance Scenarios**:

1. **Given** a merged final PR and an open `stage: post-deploy` item with a durable record, **When** the
   developer asks which specs should close, **Then** the PS is offered for closure and the open item is
   named as carried forward.
2. **Given** a required pre-merge check that failed, **When** closeout runs, **Then** it still blocks.
3. **Given** a PS that needs another PS to be live, not only merged, **When** it is planned, **Then** the
   guidance says to record that as a `blockers` entry, because `depends_on` means merged.

---

### User Story 3 - One spec, several pull requests (Priority: P1)

A developer delivers a PS in three PRs. Each says what it leaves for the next, without inventing specs.

**Why this priority**: Slice delivery is common, and today it has no valid wording.

**Independent Test**: Audit a sequence of three records for one PS, checking the findings after each.

**Acceptance Scenarios**:

1. **Given** a `Complete` record with `closes_ps: no`, **When** a leftover is `later slice`, **Then** the
   audit accepts the row and PR review raises no `PRD7`.
2. **Given** `closes_ps: yes`, **When** a leftover is `later slice`, **Then** the audit reports the error
   `later-slice-in-closing-record`.
3. **Given** an earlier record left "bulk import" for a `later slice`, **When** a closing record does not
   list "bulk import" and no other completed record settles it, **Then** the audit reports the warning
   `later-slice-unsettled` with that text.
4. **Given** the closing record, or a completed slice before it, lists "bulk import" as `done`, **When** the audit runs, **Then** that
   warning is gone.

---

### User Story 4 - Rollout work stays visible after closure (Priority: P2)

A PS is closed, but someone still has to enable the feature and confirm it works. That duty has an owner
and a date, and it surfaces when the date passes.

**Why this priority**: It makes closing on merge safe for teams with no other tracker. Teams with one can
use `tracked in` and skip the file.

**Independent Test**: Create a `follow-ups.md` with valid, invalid and overdue entries; run `check`,
`locate` and `audit`.

**Acceptance Scenarios**:

1. **Given** `fu-001` exists, **When** a leftover is `tracked in fu-001`, **Then** the audit accepts it.
2. **Given** no `fu-009`, **When** a leftover is `tracked in fu-009`, **Then** the audit reports the error
   `leftover-target-missing`.
3. **Given** a leftover `tracked in AB#1234` or a URL, **When** the audit runs, **Then** it accepts the
   reference without any network access.
4. **Given** an open entry whose `review_by` has passed, **When** `check` runs, **Then** it reports the
   warning `follow-up-overdue` and still exits `0`.
5. **Given** an entry marked `done` with no evidence, **When** `check` runs, **Then** it reports an error.
6. **Given** a completed PS, **When** `locate` runs for it, **Then** the output lists its follow-ups.

---

### User Story 5 - Existing roadmaps are unaffected (Priority: P1)

A team upgrades and changes nothing. Its roadmap still checks, repairs and archives as before.

**Why this priority**: Backward compatibility is a nonnegotiable principle of the constitution.

**Independent Test**: Run the existing roadmap contract tests unchanged except where this spec names a
deliberate difference.

**Acceptance Scenarios**:

1. **Given** a roadmap without `follow-ups.md`, **When** any command runs, **Then** existing output fields
   keep their values and only the new fields are added.
2. **Given** items with status `ready`, **When** `check` runs, **Then** they remain valid.
3. **Given** an existing `follow-ups.md` of ordinary notes with a broken link, **When** `check` runs,
   **Then** nothing about that file is reported and `repair` does not change it.

### Edge Cases

- **Target already resolved.** A leftover moved to a PS that is now `complete` or `dropped` gets no audit
  finding: the audit cannot tell whether the target resolved before or after the move. PR review can, so
  it asks the author to confirm a target that is already resolved.
- **Archived work records.** Releases archive work records and nothing reads the archive. `ps-idle` and
  `later-slice-unsettled` therefore use only the records scanned. The PS scope stays the lasting
  description of what remains.
- **Partial scan.** For a shared roadmap, a PS can look idle because one repository was not scanned.
  `ps-idle` is a warning and its message says so.
- **Changed wording between slices.** `later-slice-unsettled` compares text, ignoring case and repeated
  spaces. A reworded leftover produces a warning that the author clears by listing the original text.
- **Umbrella specs.** A PS with `slices` keeps its existing rules and is never `ps-idle`.
- **Impossible date.** PyYAML raises `ValueError`, not `YAMLError`, for `review_by: 2027-02-30`. The
  check reports it as malformed and does not crash.
- **Loose date.** `2027-1-5` parses as text, not a date. It is malformed.
- **Due today.** `review_by` equal to today is not overdue.
- **Untracked file.** Where `.devspark.work/` is git-ignored, `follow-ups.md` does not survive a clone. It
  then is not a durable record for closeout (FR-029).
- **Mixed versions.** An older checker ignores `follow-ups.md`, but reports the new dispositions as
  `disposition-incomplete`. The upgrade notes say to upgrade every repository that shares a roadmap first.
- **Example entries.** A heading inside a fenced code block is not an entry.

## Requirements

### Functional Requirements

#### Closing rule

- **FR-001**: A PS MUST be closable when the work records that deliver it are merged and one says
  `closes_ps: yes`.
- **FR-002**: Deployment, activation, approval, monitoring and `stage: post-deploy` items MUST NOT be
  described anywhere as a reason to keep a PS open.
- **FR-003**: Pre-merge obligations, high-risk acceptance (`accepted_by`) and the durable-record rule in
  closeout contract section 4.1 MUST NOT change.
- **FR-004**: Closing a PS MUST still require the developer's confirmation. No script changes a status.
- **FR-005**: Every statement of the closing rule MUST change in one PR: `roadmap-template.md`,
  `roadmap.md`, `specify.md`, `closeout.md`, `pr-review.md` and `site/src/guides/roadmap-guide.md`.
- **FR-006**: The guidance MUST say that `depends_on` means the prerequisite is merged. A PS that needs a
  prerequisite to be live records that in `blockers`, naming the follow-up or tracker item.

#### Leftover dispositions

- **FR-007**: The accepted dispositions MUST be exactly these, matched without regard to case:

  | Disposition | Meaning | Allowed when |
  |---|---|---|
  | `done` | Finished on this branch | Always |
  | `moved to ps-NNN` | New development that belongs to another PS | The PS exists and is not this one |
  | `dropped: <reason>` | Deliberately not doing it | A reason is given |
  | `later slice` | A later PR of this same PS will do it | `closes_ps: no` |
  | `tracked in <reference>` | Not development: rollout, approval, monitoring or another owner's work | A reference is given |

- **FR-008**: `<reference>` MUST be a `fu-NNN` id or any other non-empty text, such as a work item id or
  URL. Only `fu-NNN` ids are validated.
- **FR-009**: Text after `later slice` or after a valid `fu-NNN` id MAY explain the row and is ignored.
- **FR-010**: The prompts MUST direct unfinished development to `later slice` or `moved to`, never to
  `tracked in`. PR review judges this, because a script cannot.

#### Audit

- **FR-011**: The audit MUST report these new findings:

  | Code | Severity | Condition |
  |---|---|---|
  | `leftover-moved-to-itself` | error | `moved to` names the record's own PS and `closes_ps` is `yes` |
  | `leftover-moved-to-itself` | warning | The same, when `closes_ps` is `no` or missing |
  | `later-slice-in-closing-record` | error | `later slice` with `closes_ps: yes` |
  | `later-slice-unsettled` | warning | A `Complete` closing record exists, and another scanned record for the PS has a `later slice` row, or a self-move, whose leftover text no `Complete` record lists as finished or given another owner |
  | `ps-idle` | warning | An `active` PS without `slices` is named by at least one scanned record, every such record is `Complete`, and none has `closes_ps: yes` |

- **FR-012**: `leftover-target-missing` MUST also cover a `tracked in fu-NNN` whose entry does not exist.
- **FR-013**: `disposition-incomplete` MUST accept the two new dispositions, and its message MUST list all
  five.
- **FR-014**: Self-moves and `later slice` contradictions MUST be reported whatever the record's status,
  as `leftover-target-missing` is today.
- **FR-015**: The `ps-idle` message MUST list the remaining `later slice` leftovers, or say that none
  remain and the PS may be ready to close. It MUST also say that only scanned records were considered.
- **FR-016**: Existing finding codes and severities MUST NOT change. Warnings MUST NOT affect the exit code.

#### Follow-ups

- **FR-017**: `follow-ups.md`, directly in the roadmap root, MUST be optional. Its absence is never a
  finding, and no command creates it without the developer's agreement.
- **FR-018**: An entry MUST be a level-two heading `## fu-NNN: <title>` followed by one fenced `yaml`
  block, then optional prose:

  ````markdown
  ## fu-001: Enable CSV export in production

  ```yaml
  status: open
  owner: platform team
  review_by: 2027-01-31
  specs: [ps-004]
  ```

  Turn on the export setting after the January release, then export one sample project.
  ````

- **FR-019**: The fields MUST be:

  | Field | Required | Rule |
  |---|---|---|
  | `status` | Always | `open`, `blocked`, `done` or `dropped` |
  | `owner` | Always | A role or team |
  | `review_by` | When `open` or `blocked` | A date written `YYYY-MM-DD` |
  | `specs` | No | PS ids, in any status, including archived ones |
  | `evidence` | When `done` | One or more links or references |
  | `reason` | When `blocked` or `dropped` | Plain text |

- **FR-020**: `check` MUST report these findings against `follow-ups.md`, naming the entry:

  | Code | Severity | Condition |
  |---|---|---|
  | `follow-up-duplicate-id` | error | Two entries share an id |
  | `follow-up-malformed` | error | No YAML block, invalid YAML, or a field of the wrong type or format |
  | `follow-up-missing-field` | error | A field required by FR-019 is absent or empty |
  | `follow-up-invalid-status` | error | A status outside the four allowed |
  | `follow-up-unknown-ps` | error | `specs` names an id that is neither live nor archived |
  | `follow-up-overdue` | warning | `open` or `blocked`, and `review_by` is before today |
  | `unsupported-field` | warning | A field not listed in FR-019 (existing code) |

- **FR-021**: `fu-NNN` ids MUST be permanent. The next id is one above the highest id written anywhere in
  the file. Resolved entries stay in the file, so their ids are never reused.
- **FR-022**: Links in the file MUST be checked, repaired and updated on release archival, as for other
  roadmap documents. The file itself is never archived.
- **FR-023**: Symbolic links and paths outside the roadmap root MUST be refused, as for other roadmap files.
- **FR-024**: A `follow-ups.md` with no `fu-NNN` entry heading, or one already configured as the overview
  or Vision, MUST be treated as if follow-ups were not in use: no findings, link checks or rewrites.
- **FR-025**: Release MUST never be blocked by a follow-up, whatever its state.

#### Interfaces

- **FR-026**: Every payload that lists `ITEMS` MUST also include:

  | Key | Value |
  |---|---|
  | `FOLLOW_UPS_FILE` | `follow-ups.md` |
  | `FOLLOW_UPS_PRESENT` | Whether follow-ups are in use (FR-024) |
  | `FOLLOW_UPS` | Entries with id, title and fields; dates as `YYYY-MM-DD` text |
  | `NEXT_FOLLOW_UP_ID` | For example `fu-002` |

  For `locate`, `FOLLOW_UPS` contains only the entries that name the item.
- **FR-027**: `check` MUST accept `--as-of YYYY-MM-DD` (`-AsOf` in PowerShell) to replace today's date, so
  tests and reruns are repeatable. An invalid value is a usage error (exit `2`).
- **FR-028**: The Bash and PowerShell entry points MUST accept the same options and return the same output.

#### Prompts and records

- **FR-029**: Closeout contract section 4.1 MUST name a follow-up as a valid `captured_as` record only
  when `follow-ups.md` is tracked by Git.
- **FR-030**: `/devspark-roadmap` MUST handle requests to add, update, resolve and list follow-ups,
  leading with overdue ones, and MUST write only after the developer agrees.
- **FR-031**: The prompt MUST keep entries short, and MUST NOT record personal, patient or secret data or
  assert an approval, deployment or check that the evidence does not show.
- **FR-032**: When a team already uses a tracker, the prompt MUST offer `tracked in <reference>` before
  offering to create `follow-ups.md`. It MUST NOT create a work item.
- **FR-033**: PR review's `PRD7` table MUST use the FR-007 dispositions, block self-moves and `later slice`
  in a closing record, and stop asking for post-deploy evidence before closure.
- **FR-034**: `/devspark-release` and other commands MUST NOT mention follow-ups when none are in use.

#### Compatibility and documentation

- **FR-035**: The `ready` status, exact path lookup in `locate` and `reused-archived-id` MUST keep working.
- **FR-036**: `.devspark-roadmap.json` MUST NOT gain a key in this change. Released checkers reject unknown
  keys, so a new one would break shared roadmaps on mixed versions.
- **FR-037**: The upgrade notes MUST cover the new warning for old self-moves and the order for upgrading
  repositories that share a roadmap.
- **FR-038**: `.knowledge/tooling/roadmap-checks.md`, the prompt mapping, the roadmap guide, the template,
  the changelog and the release notes MUST be updated in the same change.

### Key Entities

- **Prospective Spec (PS)**: one shippable development outcome. It closes on merge.
- **Work record**: a branch's `work.md`. It names one PS, says whether it closes it, and lists leftovers.
- **Leftover**: PS scope the branch did not finish. It has exactly one disposition.
- **Follow-up**: non-development work with an owner, a review date and links to any number of specs. It
  never affects a spec's status.

Domain invariant: every leftover of a `Complete` record has exactly one owner that can still act on it.

Domain invariant: no follow-up state can keep a PS open or reopen it.

### Delivery Slices

Each slice leaves DevSpark releasable and is a separate commit series on this branch.

| Slice | Contents | Requirements |
|---|---|---|
| A. Audit gaps | Self-moves and `ps-idle`; until slice B lands, the self-move warning suggests a separate PS | FR-011 (self-move, `ps-idle`), FR-014 to FR-016 |
| B. Closing rule and dispositions | `later slice`, `tracked in` with external references, one closing rule everywhere | FR-001 to FR-010, the rest of FR-011, FR-013, FR-033 |
| C. Follow-ups | `follow-ups.md`, new payload keys, `--as-of`, prompt requests | FR-012, FR-017 to FR-032, FR-034 |

FR-035 to FR-038 apply to every slice. Slice A can ship first as a patch release. B and C fit a minor
release: they add options and relax a rule, and existing valid records stay valid.

### Verification Approach

| Area | Evidence |
|---|---|
| Audit rules | A table-driven test over disposition, `closes_ps` and record status, plus one multi-record test each for `ps-idle` and `later-slice-unsettled` |
| Follow-up parsing | One malformed-file fixture that yields every code; separate tests for the impossible date and an unrelated `follow-ups.md` |
| Compatibility | Existing cases in `tests/test_roadmap_contract.py` pass; a payload comparison shows only added keys |
| Script parity | Extend the existing wrapper tests with `--as-of` and `-AsOf` |
| Release | A follow-ups link to an archived PS is updated; an invalid follow-ups file does not block release |
| Closing rule | A test that no prompt, template or guide ties PS closure to post-deploy evidence |
| Command text | Changes to `specify`, `pr-review` and `closeout` are recorded in `NAMED_DELTAS`; the hash baseline is not regenerated |

```text
Empirical verification: REQUIRED (golden, end-to-end)
Reason: prompt change — specify, roadmap, closeout and pr-review must apply the new dispositions the same way
```

This branch's route has no gate chain, so the golden and end-to-end evidence is recorded in the PR.

### Risks

| Risk | Response |
|---|---|
| Teams use `tracked in` to hide unfinished development | FR-010, checked in PR review; closed specs keep their work records until release |
| `follow-ups.md` grows into an issue tracker | Few fields, short entries, required review dates, tracker references offered first |
| New warnings annoy existing teams | Warnings never change the exit code, and each message says how to clear it |
| `roadmap-check.py` (875 lines) gets harder to maintain | Put follow-up parsing in one self-contained section; split the file only if the plan shows a need |

### Decisions to Confirm

The default applies unless the developer chooses otherwise.

| Decision | Default | Alternative |
|---|---|---|
| Name of the file and ids | `follow-ups.md`, `fu-NNN` | `rollout.md`, `ro-NNN`; narrower, but approvals and monitoring fit less well |
| Self-move with `closes_ps: no` | Warning, because released versions accepted it | Error from the next major version |
| Release of slice A | Ships with B and C | Its own patch release first |

## Success Criteria

### Measurable Outcomes

- **SC-001**: Each of the five situations under Core Problem gives one documented result, proven by a test.
- **SC-002**: No published prompt, template or guide states a closing condition other than merge.
- **SC-003**: A spec delivered in three pull requests passes the audit at every step without an invented
  spec.
- **SC-004**: A roadmap that uses none of the new options sees no new errors after upgrading, except for a
  self-move in a closing record.
- **SC-005**: One command lists every overdue follow-up, with its owner and specs.
- **SC-006**: Checking a roadmap of 100 specs and 100 follow-ups takes under 5 seconds on a developer
  machine.
