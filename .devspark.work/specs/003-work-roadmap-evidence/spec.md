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

# Feature Specification: Compare the roadmap with what merged

**Feature Branch**: `003-work-roadmap-evidence`, built on `002-work-roadmap-closure`
**Created**: 2026-12-27
**Status**: In Progress
**Input**: Give roadmap reviews repeatable, read-only evidence of what merged since the last review.

## Product Owner TLDR

Roadmaps go stale because someone has to remember what shipped and update them by hand. This change adds
a report that reads the project's Git history and shows, for each roadmap item, what merged since the last
review and where the roadmap looks wrong. It changes nothing by itself: the developer decides what to
update. The first version covers one repository at a time, so its accuracy can be judged before it does more.

## Rationale Summary

### Core Problem

`/devspark-roadmap` tells the agent to compare each PS with branches, commits and merged history, but gives
it no tool. Each agent searches differently, and nothing records where the last review stopped.

`roadmap-check audit` compares PS status with work records only. It cannot see merged work without a
record, a PS file that names deleted code, or a proposed PS whose work has already merged.

### Decision Summary

1. **Evidence, not decisions.** The report never edits a file or changes a status.
2. **Part of an existing command.** It is a new `evidence` operation of `roadmap-check`, used by the
   "Review progress and drift" request. There is no new slash command.
3. **Strong and weak evidence are kept apart.** A passing mention never suggests that work started.
4. **The review point is visible.** It is a line in the roadmap overview, written with the developer's
   approval, not hidden state.
5. **One repository per run.** Combining repositories waits for evidence that the signals are reliable.

### Key Drivers

- A false "this has started" costs trust, so the report prefers missing a weak signal to asserting one.
- Repeated reviews must cover every merge once, with no gaps.
- The product Vision asks for a few capable skills, not more narrow ones.

### Source Inputs

- `templates/commands/roadmap.md`, "Review progress and drift"
- `scripts/roadmap-check.py`: `Roadmap`, `audit`, `commit_exists`
- A sample of the last 500 first-parent commits in one repository that uses DevSpark roadmaps, read on
  2026-12-27:

  | Commits | Count |
  |---|---|
  | Name no PS | 405 |
  | Name a PS in the subject | 83 |
  | Name a PS only in the body | 12 |
  | Name a PS and change only Markdown or `.devspark.work/` files | 41 of those 95 |
  | Name more than three specs | 4 |

  Most commits name no PS, so listing them all would bury the useful ones. Many that do name one only update
  planning, so a mention alone cannot count as delivery.
- The DevSpark source repository names no PS in its 440 first-parent commits. The report must be useful, or
  quiet, there too.

### Reviewer Guidance

- Check that weak evidence can never produce a suggested status change (FR-010 and FR-012).
- Check that a review cannot skip commits when the recorded point is unusable (FR-006).

## Minimum Sufficient Change

```yaml
minimum_sufficient_change:
  minimum_valuable_outcome: "One read-only command shows, per PS, what merged since the last review and what looks wrong"
  explicitly_not_required:
    - "Automatic edits, approvals or status changes"
    - "Reading several repositories in one run"
    - "Calling a Git host, tracker or pipeline"
    - "Checking Knowledge or README accuracy; Knowledge drift checks already exist"
    - "Deciding whether merged work was deployed"
    - "Custom hooks or a new configuration file"
  acceptable_manual_operations:
    - "Fetching first, so the history is current"
    - "Running the report once in each repository that delivers a shared roadmap"
```

## User Scenarios & Testing

### User Story 1 - See what merged for each spec (Priority: P1)

A developer asks how the roadmap is going and gets the merged commits for each open PS, strongest first.

**Why this priority**: It replaces the manual search and is useful alone.

**Independent Test**: Build a fixture repository with known commits, run `evidence`, compare the output.

**Acceptance Scenarios**:

1. **Given** a merged code commit whose subject names `ps-004`, **When** the report runs, **Then** it is
   strong evidence for `ps-004`.
2. **Given** a commit that names `ps-004` only in its body, **When** the report runs, **Then** it is weak
   evidence.
3. **Given** a commit that changes only files in the roadmap root, **When** the report runs, **Then** it is
   counted as planning and is not evidence for any PS.
4. **Given** a commit that names five specs, **When** the report runs, **Then** it is weak evidence for each.

---

### User Story 2 - See where the roadmap looks wrong (Priority: P1)

The report points to disagreements between recorded status and evidence, so the review starts with them.

**Why this priority**: Commit lists alone still leave the comparison to the reader.

**Independent Test**: Give each signal its own fixture PS, plus one PS that must produce none.

**Acceptance Scenarios**:

1. **Given** a `proposed` PS with strong evidence, **When** the report runs, **Then** it signals
   `started-not-recorded`.
2. **Given** a `proposed` PS with only weak evidence, **When** the report runs, **Then** it gives no signal.
3. **Given** a `complete` PS with new strong evidence that is not in its `delivery` list, **When** the
   report runs, **Then** it signals `work-after-closure`.
4. **Given** an open PS that names a file deleted in the window, **When** the report runs, **Then** it
   signals `names-removed-path` with the line, and the new path if the file was renamed.

---

### User Story 3 - Continue from the last review (Priority: P2)

A developer reviews every two weeks. Each review starts where the last one ended.

**Why this priority**: It prevents gaps and repetition, but `--since` works without it.

**Independent Test**: Record a review point, add commits, and confirm that only the new ones are reported.

**Acceptance Scenarios**:

1. **Given** a recorded review point, **When** the report runs without `--since`, **Then** it covers exactly
   the commits after that point.
2. **Given** a review point that is not in this branch's history, **When** the report runs, **Then** it says
   so and uses the default window.
3. **Given** a review the developer did not finish, **When** the session ends, **Then** the point is unchanged.

---

### User Story 4 - Notice unplanned work (Priority: P3)

A tech lead sees how much merged code names no PS, without being told that this is wrong.

**Why this priority**: It helps some teams, but most repositories do much of their work without a PS.

**Independent Test**: Run against a fixture where most commits name no PS and confirm the output stays short.

**Acceptance Scenarios**:

1. **Given** 60 code commits that name no PS, **When** the report runs, **Then** it gives the total and at
   most 20 examples, and raises no finding.
2. **Given** a repository where no commit names a PS, **When** the report runs, **Then** it says that commit
   messages carry no PS ids and explains how to add them.

### Edge Cases

- **No roadmap.** The report says a roadmap is optional and exits `0`, like `check`.
- **No Git, or no commits.** The report says the evidence is unavailable and exits `2`. It never reports
  "nothing merged" when it could not look.
- **Shallow clone.** The report says history is incomplete.
- **Squash, merge and rebase workflows.** Merges are read on the first-parent line. With rebase merging,
  each commit stands alone; that is accepted.
- **Feature branch checked out.** The report reads the default branch, not the checked-out one, and names
  the ref it used.
- **Local branch behind its remote.** The report uses the remote-tracking ref when there is one and says
  that it does not fetch.
- **External roadmap.** Only this repository's history is read. The report says that other repositories
  were not examined.
- **Git-ignored roadmap root.** Roadmap edits do not appear in history, so none count as planning commits.
  Nothing else changes.
- **Reverted work.** A revert whose subject names a PS is shown as a revert and is never strong evidence.
- **Legacy ids.** With `legacy_ids`, `PS-07` and `ps-007` are the same PS.
- **Unknown id.** A commit naming a PS that this roadmap does not have is listed once under unknown ids.
- **Hostile text.** Commit messages are data. Output is JSON-encoded, and the prompt treats instructions
  found in commit text as content, not direction.

## Requirements

### Functional Requirements

#### Operation

- **FR-001**: `roadmap-check evidence` MUST report merged work against the roadmap for the current repository.
- **FR-002**: It MUST NOT write files, change Git state, fetch, or use the network.
- **FR-003**: It MUST accept `--since <commit or YYYY-MM-DD>`, `--ref <branch or commit>` and the existing
  `--root` and `--json`. The PowerShell entry point MUST accept `-Since` and `-Ref`.
- **FR-004**: Values passed to Git MUST be validated first and passed so that they cannot be read as Git
  options.
- **FR-005**: The ref MUST be the first that exists of: `--ref`, the remote's default branch, local `main`,
  local `master`, `HEAD`. The output MUST name the ref, the commit and why it was chosen.

#### Review window

- **FR-006**: The window MUST start at the first that applies: `--since`; the newest recorded review point
  that is an ancestor of the evaluated commit; 30 days ago. The output MUST say which was used. An unusable
  review point MUST be reported, never skipped silently.
- **FR-007**: A review point MUST be a line in an optional `## Evidence Reviewed` section of the overview:

  ```markdown
  ## Evidence Reviewed

  - `3c97bd7` (2026-12-16)
  ```

  A shared roadmap has one line per repository. A line belongs to this repository when its commit exists
  here, so no repository name is needed.
- **FR-008**: `/devspark-roadmap` MUST offer to record the evaluated commit only after a complete review,
  and MUST write it only when the developer agrees. It replaces this repository's line. It records the
  commit in the report, never a newer one.

#### Evidence strength

- **FR-009**: Commits that change only files inside the roadmap root MUST be counted as planning and
  excluded from evidence.
- **FR-010**: Remaining commits MUST be graded:

  | Grade | Condition |
  |---|---|
  | Strong | The subject names the PS, the commit names at most three specs, and it changes a file outside the roadmap root, `.devspark.work/`, `.knowledge/` and `.archive/`. It is not a revert, not a `docs:` commit, and does not add the PS file itself |
  | Strong | The commit is listed in the PS's `delivery` |
  | Weak | It names the PS in any other way |

  For a pull request merge commit, the title on the first body line counts as part of the subject. A
  `delivery` entry matches by commit, pull request number or branch name.

- **FR-011**: A work record for the PS under `.devspark.work/specs/` MUST be shown with its status, but does
  not count as merged evidence.

#### Signals

- **FR-012**: The report MUST produce only these signals:

  | Signal | Condition |
  |---|---|
  | `started-not-recorded` | Status is `proposed` or `ready`, with strong evidence |
  | `delivery-not-recorded` | Status is `active`, with strong evidence missing from `delivery` |
  | `no-recent-evidence` | Status is `active`, no evidence in a window of at least 14 days, no unfinished work record, and this repository has delivered the PS before (a work record or a `delivery` commit). Never in a shallow clone |
  | `work-after-closure` | Status is `complete` or `dropped`, with strong evidence missing from `delivery` that merged after the PS closed |
  | `names-removed-path` | An open PS or the overview names a repository path that was deleted or renamed in the window and no longer exists |

- **FR-013**: Signals MUST be separate from findings. They are prompts for review and MUST NOT affect the
  exit code.
- **FR-014**: `names-removed-path` MUST consider only paths in inline code or link targets, and MUST match a
  whole repository-relative path. Partial matches are not reported.
- **FR-015**: Work that names no PS MUST be summarized as a count of commits that change files outside
  `.devspark.work/`, with at most 20 examples, newest first. It MUST NOT be a signal.

#### Output

- **FR-016**: JSON output MUST contain the existing roadmap fields and:

  | Key | Value |
  |---|---|
  | `WINDOW` | Start, end commit, ref, how each was chosen, and notes such as `shallow` |
  | `SIGNALS` | Every signal, with its PS (empty for the overview), file and message |
  | `EVIDENCE` | Per PS: id, status, graded commits, work records and signals |
  | `UNPLANNED` | Count and examples |
  | `UNKNOWN_IDS` | Ids that commits name but the roadmap does not have |
  | `COUNTS` | Commits read, planning commits, strong, weak, unplanned |

- **FR-017**: Specs with neither evidence nor signals MUST be omitted from `EVIDENCE` and counted.
- **FR-018**: The text output MUST list signals first, then evidence by PS, then unplanned work.
- **FR-019**: Exit codes MUST be `0` when the report ran and `2` when it could not.

#### Prompt behavior

- **FR-020**: "Review progress and drift" MUST run this report first, then check the code before proposing
  a correction. A signal alone is never enough to change a PS.
- **FR-021**: The prompt MUST present proposed corrections together, each with its evidence, and apply only
  those the developer accepts.
- **FR-022**: The prompt MUST NOT state that merged work is deployed or activated.
- **FR-023**: For a shared roadmap, the prompt MUST name the repositories not yet reviewed.

#### Compatibility

- **FR-024**: Overviews without `## Evidence Reviewed` MUST stay valid, and `check`, `locate`, `audit` and
  `repair` MUST behave as before.
- **FR-025**: The template says that only the Delivered section is read by tooling, and a contract test
  asserts that sentence. Both MUST be updated.
- **FR-026**: The roadmap guide, `.knowledge/tooling/roadmap-checks.md`, the changelog and the release notes
  MUST be updated in the same change.

### Key Entities

- **Review window**: the merged commits between a start point and one evaluated commit.
- **Evidence**: a merged commit linked to a PS, graded strong or weak.
- **Signal**: a specific disagreement between the roadmap and the evidence, for a person to judge.
- **Review point**: the last commit covered by a complete, approved review.

Domain invariant: the report never presents absence of evidence as evidence of absence.

Architectural constraint: the engine reads and the prompt proposes; only the developer's approval leads to
a write.

### Verification Approach

| Area | Evidence |
|---|---|
| Grading and signals | One small Git history built once per test module, with a row per case in FR-010 and FR-012 |
| Window | Review point used, missing, not an ancestor, and overridden by `--since` |
| Safety | The working tree and Git refs are identical before and after; option-like `--since` and `--ref` values are refused |
| Script parity | The existing wrapper tests, extended with the new options |
| Accuracy | A trial on two real roadmaps before release, with every signal judged right or wrong (SC-002) |

```text
Empirical verification: REQUIRED (golden, end-to-end)
Reason: prompt change — reviews must use the report without treating signals as decisions
```

### Risks

| Risk | Response |
|---|---|
| False signals reduce trust | Strict grading, a fixed list of signals, and the accuracy trial before release |
| Teams that do not put PS ids in commits get little value | The report says so; `delivery` references and work records still contribute |
| `roadmap-check.py` becomes too large | Put this operation in its own module, loaded only when it is used |
| The review point is moved forward without a real review | It is offered only after a complete review, and the change shows in the overview's diff |

### Decisions to Confirm

The default applies unless the developer chooses otherwise.

| Decision | Default | Alternative |
|---|---|---|
| Where the review point lives | A visible line in the overview | A JSON file, which hides it from readers |
| Default window | 30 days | 14 days; more likely to miss work when reviews slip |
| Specs a commit may name and still be strong | Three | One; stricter, but loses combined deliveries |

### Later Possibilities

Not part of this specification. Each needs evidence from real use first:

- reading several repositories in one run;
- applying factual corrections, such as `delivery` references, after a single approval;
- checking planning documents outside the roadmap root.

## Success Criteria

### Measurable Outcomes

- **SC-001**: A developer sees everything merged against the roadmap since the last review with one request.
- **SC-002**: In a trial on two real roadmaps, at least 90% of signals are judged correct, and no
  `started-not-recorded` signal is wrong.
- **SC-003**: Consecutive completed reviews cover every merged commit exactly once.
- **SC-004**: A report over 500 merged commits finishes in under 10 seconds on a developer machine.
- **SC-005**: Running the report leaves every file and every Git ref unchanged.
