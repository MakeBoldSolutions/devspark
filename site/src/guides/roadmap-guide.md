# Roadmap Guide

`/devspark-roadmap` keeps an optional roadmap for your application. It covers where you want the product to end up (the **Vision**), what exists today, the gap between the two, and the best path across it, divided into right-sized increments. Each increment is a **Prospective Spec** (PS), a short planning document that describes one outcome you could ship on its own.

> The Vision defines the destination. The Roadmap discovers the journey.

The roadmap is not a project-management system, a second delivery lifecycle, or a gate. DevSpark works exactly the same without one: no change, fix, experiment, or release needs a roadmap. Use it when you want to think ahead before you start building, then deliver each piece through the normal `/devspark-specify` path.

## When to use it

Use a roadmap when:

- you are planning more than one change toward a larger goal, and want to agree the order and boundaries first;
- several people, or several repositories, need a shared picture of what comes next and why;
- you want to check, later, whether what you shipped still matches what you meant to ship.

Skip it when you already know the one change you want. Run `/devspark-specify` directly.

## The lifecycle at a glance

```mermaid
flowchart TD
    subgraph Planning["Planning: /devspark-roadmap"]
        V[Vision: you confirm the destination] --> CR[Current reality from repository evidence]
        CR --> DL[Vision Delta]
        DL --> AP[Alternative paths and strategy]
        AP --> A[Add a PS]
        A --> R{Right-sized?}
        R -->|split or merge| A
        R -->|you accept the boundary| RD[proposed]
    end
    subgraph Delivery["Delivery: the normal path"]
        S["/devspark-specify ps-NNN"] --> D[Implement, verify, PR]
    end
    RD -->|you start it| S
    D --> P[Review progress]
    P -->|you confirm| C[complete or dropped]
    C --> REL["/devspark-release offers to archive"]
```

The roadmap command only writes roadmap files. Delivery starts only when you run `/devspark-specify`; the roadmap never starts it for you.

## Quick start

Ask in plain language. Each step below is one prompt; the agent proposes, and writes only after you agree.

1. **Create the Vision and the roadmap.** The agent talks through what the finished product should be: its purpose, attributes, capabilities, boundaries, and success. It contributes ideas as well as recording yours, and writes `vision.md` only after you confirm a summary. It then reads the application to establish what exists today, shows the gap, compares a few possible paths, and proposes the strategy and the first increments.

   ```text
   /devspark-roadmap establish a roadmap for this application
   ```

2. **Add a Prospective Spec** for each outcome you have in mind. It is created as `proposed` with the next free id.

   ```text
   /devspark-roadmap add a Prospective Spec for exporting tasks as CSV
   ```

3. **Right-size it.** The agent applies the right-sizing test (below) and suggests a merge or split if needed. Accepted items remain `proposed` until you start delivery.

   ```text
   /devspark-roadmap is ps-001 right-sized?
   ```

4. **Pick what to start.** The agent lists items whose dependencies are delivered and that have no recorded blockers, and recommends one, with reasons. You choose.

   ```text
   /devspark-roadmap what is ready to start?
   ```

5. **Start delivery** through the normal path. Specify reads the PS as context and creates the work branch.

   ```text
   /devspark-specify ps-001
   ```

6. **Review progress** once work is underway or merged. The agent compares the roadmap with branches, commits, code, tests, and Knowledge.

   ```text
   /devspark-roadmap review progress against what we delivered
   ```

7. **Resolve the item** when the evidence shows it shipped (or you decide not to pursue it).

   ```text
   /devspark-roadmap mark ps-001 complete
   ```

8. **Release.** `/devspark-release` offers to archive resolved items with the release. Saying no changes nothing else.

## Vision and roadmap

The roadmap keeps two documents with different jobs:

| Document | Answers | Changes when |
|---|---|---|
| `vision.md` | What are we building, why does it matter, and what does success look like? | The destination changes, and only after you confirm it |
| `roadmap.md` and its Prospective Specs | Given what exists today, what is the best path to the Vision? | Delivery is verified, an experiment produces evidence, an assumption fails, or a better path appears |

Delivery specifications created by `/devspark-specify` own what you are implementing now. Each layer links the one above instead of repeating it.

When it establishes or rethinks the path, the agent works through these steps, only as far as your request needs:

1. **Vision.** A conversation about the finished product. The agent asks focused questions, challenges contradictions, separates outcomes from implementation choices, and suggests capabilities you may have missed. It uses what the code already does to ask better questions, but the current code never limits what the product could become.
2. **Current reality.** What the application demonstrably does today, each finding backed by evidence and marked verified, partial, documented but unverified, missing, or unknown. A greenfield product simply has nothing yet.
3. **Vision Delta.** Each gap is classified as Keep, Improve, Add, Remove, or Investigate. The Delta says what must change, not how.
4. **Alternative paths.** For consequential choices, a few genuinely different approaches, plus an inversion check on how the path could go wrong. For a foundation in question, it weighs evolving, selectively modernizing, or replacing each part: *if we were building this today, would we choose this architecture?* Uncertain answers lead to a small experiment, not a rewrite.
5. **Journey.** Increments that each close a named gap and say what they must teach. Near-term work is concrete; distant work stays directional.

Routine requests, such as adding a PS, checking what is ready, or marking an item complete, use the existing Vision and skip all of this. A roadmap without `vision.md` keeps working; the agent offers to create one only when you revise direction. The roadmap template (`.devspark/templates/roadmap-template.md`) holds the shape of both documents.

## Where the roadmap lives

By default the roadmap lives in your repository, under `.devspark.work/roadmap/`:

```text
.devspark.work/roadmap/
  vision.md                       product intent: purpose, attributes, capabilities, boundaries, success
  roadmap.md                      vision link, current reality, delta, strategy, journey, decisions, delivered records
  specs/
    ps-002-share-a-list.md        live items: proposed, active
    ps-003-export-pdf.md
    complete/
      ps-001-export-tasks.md      resolved items (complete or dropped), staged until release
  follow-ups.md                   optional; work that remains after the development merges
```

The command finds the roadmap in this order:

1. `--root <path>` in your request, for example `/devspark-roadmap --root ../planning/roadmap review progress`;
2. `roadmap.root` in `.devspark.work/devspark.json` (repository-relative or absolute);
3. the default `.devspark.work/roadmap/`.

```json
{
  "roadmap": {
    "root": "../planning/roadmap"
  }
}
```

A location outside the repository (a separate planning repository or folder) is used only when you name it with `--root` or configure it. That explicit choice is what allows the command to write there; it never searches for a nearby planning folder. If you mention a location without `--root`, the agent re-runs the check with `--root` rather than guessing.

If there is no roadmap at the resolved location, the command says so, notes that a roadmap is optional, and stops, unless you asked it to establish one. A **configured** roadmap outside the repository that is missing (for example, the shared planning repository is not checked out beside yours) is reported and the command stops, even for an establish request. It never recreates a missing shared checkout. Check out the planning repository, or name a location with `--root` if you really mean to create a roadmap there.

## What you can ask

One request can combine several of these.

| Request | Example | What happens |
|---|---|---|
| Establish | `establish a roadmap for this application` | Discovers and confirms the Vision with you, assesses the application, shows the gap and the paths across it, and writes the Vision and roadmap after you agree |
| Define or revise the Vision | `help me define the vision for this product` | Holds the Vision conversation, writes `vision.md` only after you confirm, then proposes any roadmap changes that follow |
| Rethink the path | `should we evolve or replace the sync engine?` | Compares the realistic options against the Vision, recommends one, suggests an experiment if the answer is uncertain, and records the decision you approve |
| Add a PS | `add a Prospective Spec for exporting reports` | Creates `specs/<id>-<slug>.md` as `proposed` and links it from its theme |
| Right-size a PS | `is ps-004 right-sized?` | Applies the right-sizing test; proposes a merge or split; accepted boundaries stay `proposed` until start |
| Dependencies and future health | `what does ps-004 depend on?` | Explains delivered prerequisites, debt it should leave cleaner, and options it must not close off |
| What is ready | `what is ready to start?` | Lists unblocked items and recommends one; you choose |
| Review progress and drift | `review progress against what we delivered` | Compares items with delivery evidence and proposes corrections |
| Record a decision | `record that we will support CSV before PDF` | Adds an approved decision, with its basis, to Decisions or to the PS it shapes |
| Resolve an item | `mark ps-002 complete` or `drop ps-003` | Sets the status after you confirm, then stages the file under `specs/complete/` |
| Close from delivery | `which specs should be closed?` | Runs `roadmap-check audit` over your work records and reports specs whose final work merged but whose status is still open |
| Manage follow-ups | `which follow-ups are overdue?` or `add a follow-up to enable export in January` | Lists overdue entries first, and writes a new or changed entry after you agree |
| Check structure | `check` | Runs the structural check and reports findings |

## Writing a Prospective Spec

A PS is the smallest cohesive, independently verifiable and shippable increment that advances the roadmap.

> **Tasks divide implementation work. Prospective Specs divide deliverable outcomes.**

Each PS is a Markdown file with YAML metadata and six short sections:

```markdown
---
id: ps-001
title: Export tasks as CSV
status: proposed        # proposed | active | complete | dropped
order: 10               # optional; lower comes first
depends_on: []          # ids of delivered prerequisites, e.g. [ps-001]
blockers: []            # optional non-PS prerequisites or decisions, in plain language
delivery: []            # branch, commit, or pull request references once delivery starts
slices: []              # optional; an umbrella lists the ids of the slice PSs that deliver it
---

# ps-001: Export tasks as CSV

## Outcome
A user can download their task list as a CSV file they can open in a spreadsheet.

## Current Reality
Tasks are visible only in the app; there is no export (see the task list page and its tests).

## Scope and Independence
In scope: one CSV export of the current user's tasks. Out of scope: scheduled exports, other formats.
If this shipped and nothing else on the roadmap did, the app would still be complete and releasable.

## Future Health
Keep the export behind the existing task query so a later PDF export can reuse it.

## Dependencies and Decisions
None. CSV first was agreed before PDF (see Decisions in roadmap.md).

## Completion Expectations
A user can export, the file opens cleanly, and existing task views are unchanged.
```

Keep it short. A PS never contains task lists, file-by-file plans, test inventories, line-level instructions, or status audits. Once delivery starts, the branch and its code, tests, and Knowledge own the detail. Keep only the current assessment in the PS; Git keeps its history.

Ids are permanent and never reused. The agent takes the next free id from the structural check, so do not pick one by hand.

### Dependencies and blockers

- `depends_on` lists other Prospective Specs that must be delivered first. `depends_on` means merged, not live. If the work needs a prerequisite to be deployed or switched on, record that in `blockers`.
- `blockers` lists anything else that genuinely stops the work today, described in plain language: a decision not yet made, an access request, another team's change. For example: `blockers: ["Security sign-off on the export format"]`.

Record only blockers that are actually outstanding, and remove each one when it is resolved. An item with a blocker is not offered as ready to start. If part of the work can begin anyway, describe that portion in the PS rather than inventing a gate.

## Right-sizing

The test is one question:

> *If this PS were completed and every later roadmap item were canceled, would the application remain healthy, complete, and releasable?*

A right-sized PS is:

- **Complete and verifiable.** It delivers a whole capability or technical outcome, with an observable completion boundary.
- **Autonomous and shippable.** No unfinished future PS is needed to complete, repair, or activate it. A complete capability may ship intentionally inactive.
- **Right-sized.** Neither a fragment nor a bundle of separately shippable outcomes.
- **Future-preserving and technically responsible.** It keeps credible future options open, avoids unnecessary coupling, adds no unjustified debt, and leaves what it touches at least as healthy as it found it.

An **undersized** PS usually depends on unfinished work; the agent proposes merging it into the outcome it serves. An **oversized** PS combines outcomes that could ship separately; the agent proposes a split, with ids, before delivery starts. Items are never split to hit a size, duration, or repository-count target.

## Status

| Status | Meaning | Location |
|---|---|---|
| `proposed` | Captured (including right-sized) before active delivery | `specs/` |
| `active` | Explicitly handed to `/devspark-specify` | `specs/` |
| `complete` | Delivery evidence shows the outcome shipped (merged, at minimum) | `specs/complete/` |
| `dropped` | Intentionally not pursued; the reason stays in the PS | `specs/complete/` |

Existing `ready` items remain valid and follow the same blocker and dependency checks; no migration is required by DevSpark. Other tools may require changing them to `proposed`. New items stay `proposed` until delivery starts.

A roadmap that [preserves published paths](#sharing-one-roadmap-across-repositories) keeps every item where it is, whatever its status.

Planning status is not delivery evidence. Merged is not necessarily deployed, deployed is not necessarily activated, and a complete capability may legitimately ship inactive. When code and Git disagree with the roadmap, code and Git win.

**What counts as ready to start.** The check lists `proposed` and existing `ready` items with no recorded `blockers` whose dependencies are complete, either live in the roadmap or recorded as complete in its Delivered section. A dropped or unknown dependency does not count.

## From roadmap to delivery

When you want to build a PS, start it yourself:

```text
/devspark-specify ps-001
```

You can also name the PS file, and add the same `--root` you used for the roadmap. Specify then:

- reads the PS as intake context and checks its "current reality" against the code;
- also reads a supporting document, if that is what you named, while treating its primary PS as the item;
- tells you if the PS is missing, ambiguous, has open blockers, or depends on something not yet complete, and lets you decide; this is context, not a gate;
- tells you if the PS is already `complete` or `dropped`, instead of offering to deliver it again, and lets you choose any distinct follow-on;
- suggests `/devspark-roadmap` to right-size it if the outcome looks bigger than one shippable increment;
- carries on with the normal workflow and creates the work branch, using the PS id and title (for example `ps-001 export tasks as CSV`) as the branch description.

Specify never edits the roadmap. Recording progress is the roadmap's job: a later progress review can add the branch or pull request to `delivery` and set `status: active` once you confirm.

**The branch says whether it finishes the PS.** When you name a PS, `work.md` carries a `## Spec disposition` section: the PS id, `closes_ps: yes | no`, and a table of leftovers (scope in the PS this branch does not finish). The record cannot be marked `Complete` while a leftover is blank or open. Each one gets a disposition:

| Disposition | Use it when |
|---|---|
| `done` | This branch finished it |
| `later slice` | A later PR of this same PS will do it. Only with `closes_ps: no` |
| `moved to ps-NNN` | It is development that belongs to another existing PS |
| `tracked in <reference>` | It is not development: rollout, approval or monitoring, recorded somewhere such as a work item, a URL or a [follow-up](#follow-ups) (`tracked in fu-001`) |
| `dropped: <reason>` | You decided not to do it |

When a later branch finishes something an earlier one left as `later slice`, list it again with its new disposition. `/devspark-pr-review` blocks a PR whose disposition is missing or incomplete, or that finishes the PS without naming the spec closeout (finding `PRD7`).

Specify only reads a roadmap when you name a PS. Otherwise it never looks for one and never mentions roadmaps.

**Where the PS id may appear.** The id is a planning reference. It can appear in a commit message, a pull request description, the branch description, or `work.md`, but never in shipped code, tests, or `.knowledge/`.

## Reviewing progress and drift

A progress review compares each affected PS with delivery evidence: branches, commits, merged history, code, tests, and current Knowledge. For a shared roadmap it inspects the repository or repositories the item affects, and reports any it cannot reach as missing evidence. It separates two kinds of drift:

- **Tracking drift.** The recorded status or `delivery` references disagree with the evidence, for example a `ready` item that already has a merged pull request.
- **Product drift.** What was delivered, or what is being prioritized, has moved away from the intended outcomes and direction.

The review starts with a read-only report, [`roadmap-check evidence`](#merged-work-evidence). For each difference, the agent shows the evidence and recommends a correction. It records only what the evidence shows, never inventing deployment or activation. It updates only the affected items, replacing their current assessment rather than appending a review log, and never rewrites direction, decisions, or priorities on its own.

### Merged-work evidence

`roadmap-check evidence` reads your Git history and shows what merged for each PS. It changes nothing.

```text
roadmap-check.sh evidence
roadmap-check.sh evidence --since 2026-12-01
```

It reads the remote's default branch as you last fetched it, starting from your last recorded review or, without one, 30 days ago. Use `--ref` to read another branch. To link work to a PS, put its id in the commit subject, pull request title or branch name.

| Signal | What it asks |
|---|---|
| `started-not-recorded` | Work merged for a `proposed` or `ready` PS. Should its status change? |
| `delivery-not-recorded` | Work merged for an `active` PS but is not in its `delivery` list. |
| `work-after-closure` | Work merged for a PS after it closed. Does it belong to another one? |
| `no-recent-evidence` | An `active` PS that this repository has worked on before has been quiet for at least two weeks. |
| `names-removed-path` | An open PS or the overview names a file that was removed or renamed. |

A signal is a question, not an error, and never changes the exit code. Commits that only mention a PS are marked `weak` and never raise a signal. So are reverts, `docs:` commits, commits naming more than three specs, and commits that change only planning, Knowledge or archive files. Work that names no PS is counted for information; that is normal.

When a review is finished, the agent offers to record where it stopped, so the next one continues from there:

```markdown
## Evidence Reviewed

- `3c97bd7a10` (2026-12-16)
```

A shared roadmap has one line per repository. Run the report in each repository that delivers it.

## A final merged PR closes the spec

A PS is one shippable outcome, so the PR that finishes it closes it. `complete` is set once the work records that deliver it are merged. Deployment, activation, approval or monitoring work never keeps a PS open; it stays visible wherever you track it. There is no partial status: before the PS closes, every leftover is finished, has another owner, or is dropped with a reason.

A PS that bundles several shippable outcomes becomes an **umbrella**. It lists its slice PS ids in `slices`, keeps no remaining-work list of its own, and closes when every slice is `complete` or `dropped`.

`roadmap-check audit` reports what should already be closed. Point it at the repositories whose work records deliver the roadmap:

```text
roadmap-check.sh audit --work-root '../*/.devspark.work/specs'
```

It reports a closing work record whose PS is still open (`ps-closable`), a `Complete` record with an unhomed leftover (`disposition-incomplete`, `leftover-target-missing`), an umbrella whose slices are all resolved (`ps-open-after-slices`), an active PS no work record names (`ps-active-without-work`, a warning), and the ways work can go missing:

- **`leftover-moved-to-itself`**: a leftover is "moved" to the same PS its record delivers. This is an error when the record closes that PS, because nothing would track the leftover afterward. Otherwise it is a warning. Use `later slice` or move the leftover to another PS.
- **`later-slice-in-closing-record`**: the record closes the PS but still leaves work for a later slice.
- **`later-slice-unsettled`** (a warning): the PS was closed, but nothing says what happened to an earlier slice's leftover. List it in the closing record, with the same wording.
- **`ps-idle`** (a warning): the PS is active, but every record that names it is `Complete` and none closes it. The message lists what is still to do. Start the next slice, or close the PS. If another repository delivers it, add that repository with `--work-root` first.

The audit reads only and never changes a status; closing a PS is still the confirmed `mark ps-NNN complete`.

## Follow-ups

Some work remains after the code merges: switching a feature on, getting an approval, checking a dashboard in a month. It does not keep a PS open, but it should not be forgotten either. If your team has a tracker, record it there and write `tracked in <reference>` in the work record. If not, keep it in an optional `follow-ups.md` in the roadmap folder:

````markdown
## fu-001: Enable CSV export in production

```yaml
status: open            # open | blocked | done | dropped
owner: platform team    # a role or team
review_by: 2027-01-31   # needed while open or blocked
specs: [ps-001]         # optional; the specs it relates to
```

Turn on the export setting after the January release, then export one sample project.
````

A `done` entry needs `evidence`, and a `blocked` or `dropped` one needs a `reason`. Ids are permanent, so leave resolved entries in the file. Do not put personal, patient or secret data in it.

The structural check warns when an open or blocked follow-up has passed its `review_by` date. Follow-ups never block a release, and the file is never archived. The check ignores a `follow-ups.md` that has no `## fu-NNN` heading, so an existing file with that name is left alone.

To use a follow-up as the durable record for a post-deploy item at closeout, `follow-ups.md` must be tracked by Git. It is not if your repository ignores `.devspark.work/`.

## Resolving and archiving

1. **Resolve.** With your confirmation, the agent sets `status: complete` (citing at least one `delivery` reference) or `status: dropped` (keeping the reason in the PS).
2. **Stage.** A structural repair moves the file to `specs/complete/` and fixes links to it, unless the roadmap preserves published paths. Staged items stay there until a release.
3. **Archive with a release.** When resolved items are staged, `/devspark-release` offers to archive them. Only if you agree does it move them to `.archive/{YYYY-MM-DD}/roadmap/specs/complete/` with the rest of the release, repoint roadmap links at the archived copies, and add one permanent line per item to the `## Delivered` section of the roadmap overview (normally `roadmap.md`):

   ```markdown
   - [ps-001-export-tasks](<path to archived copy>) — complete; archived with release 1.4.0
   ```

Do not edit these links by hand. The Delivered line is what keeps a dependency on an archived item satisfied: `complete` still counts, `dropped` does not. A bare archive link with no status is `unknown`; confirm its status from current code and Git history, then record it in Delivered. Nothing ever reads the archived copy.

The roadmap stays in place, untouched, when:

- a staged item is malformed, not resolved, a symbolic link, or would relink a roadmap file with uncommitted changes (it is listed for your decision);
- the roadmap preserves published paths;
- the roadmap is outside the repository; archive it from its own planning repository;
- the release archive is outside the repository (`archive.root`), because a link to a file outside the repository would break for everyone else.

The roadmap never blocks a release.

## Sharing one roadmap across repositories

When several repositories deliver toward one product, keep one roadmap in a planning repository and point each delivering repository at it, rather than copying it.

1. **Point at the shared roadmap.** In each delivering repository, set `roadmap.root` in `.devspark.work/devspark.json` to the shared folder, for example `"../planning/roadmap"` when the planning repository is checked out beside yours. Every developer needs that checkout in the same relative place.
2. **Keep ownership in the planning repository.** The roadmap, its layout, and its archival belong to the planning repository. A delivering repository never archives or rewrites it during a release.
3. **Review across repositories.** A progress review inspects the repositories each item affects. Have them checked out, or the review reports the missing evidence.

### Keeping an existing layout

An existing roadmap does not have to be reorganized to fit the default layout. Add an optional `.devspark-roadmap.json` at the roadmap root:

```json
{
  "overview": "00-roadmap.md",
  "vision": "00-vision.md",
  "legacy_ids": true,
  "preserve_paths": true,
  "supporting_files": {
    "specs/complete/PS-07-intake.md": "ps-007"
  }
}
```

| Setting | Effect |
|---|---|
| `overview` | The overview file to use instead of `roadmap.md`. It must be a Markdown file directly in the roadmap root. |
| `vision` | The Vision file to use instead of `vision.md`. It must be a different Markdown file directly in the roadmap root. |
| `legacy_ids` | Accepts existing two-digit, case-insensitive ids and file names: `PS-07` and `ps-007` are the same item. New items still get the next `ps-NNN` id. |
| `preserve_paths` | Keeps every item at its published path, whatever its status. Repair does not move items, and release does not archive them. |
| `supporting_files` | Links an existing supplementary document to its primary item, without counting it as an item or archiving it. Each file must already exist directly in `specs/` or `specs/complete/`. |

Every primary item still needs the standard metadata, and no two primary files may share an id. An invalid layout file is reported, never silently ignored. With `--json`, the check reports the overview it chose as `ROADMAP_FILE`, the Vision file as `VISION_FILE` (and whether it exists as `VISION_PRESENT`), path preservation as `PRESERVE_PATHS`, and supporting documents in `SUPPORTING`.

### Team script override

If a delivering repository needs its own way to reach the checker (for example, to run the copy in a shared checkout), put an override at `.devspark.work/scripts/bash/roadmap-check.sh` or `.devspark.work/scripts/powershell/roadmap-check.ps1`. `/devspark-roadmap` and `/devspark-specify` use the override when present, and fall back to `.devspark/scripts/` otherwise.

## The structural check

Every `/devspark-roadmap` request starts with a deterministic check, and runs it again after any edit. You can also run it yourself:

```bash
.devspark/scripts/bash/roadmap-check.sh check
.devspark/scripts/bash/roadmap-check.sh locate ps-001
.devspark/scripts/bash/roadmap-check.sh evidence          # what merged since the last review
.devspark/scripts/bash/roadmap-check.sh repair            # plan only; writes nothing
.devspark/scripts/bash/roadmap-check.sh repair --apply    # perform the planned repairs
```

```powershell
pwsh .devspark/scripts/powershell/roadmap-check.ps1 check
pwsh .devspark/scripts/powershell/roadmap-check.ps1 repair -Apply
```

The PowerShell scripts need PowerShell 7 (`pwsh`), and both versions need Python. Add `--root <path>` (`-Root <path>`) for a roadmap elsewhere, and `--json` (`-Json`) for machine-readable output. `--as-of YYYY-MM-DD` (`-AsOf`) compares follow-up review dates with that date instead of today. The exit code is `0` when there are no errors, `1` when there is at least one error, and `2` for a usage error. Warnings never fail the check.

`locate` accepts an id or a file path. A path must name a file in the selected roadmap: if it does not, the command reports it as not found instead of returning another item with the same id. For a file in a different roadmap, add that roadmap's `--root`.

Sample output for a completed item that has not yet been staged:

```text
roadmap check: /src/todo-app/.devspark.work/roadmap (default)
  ps-001 [complete] Export tasks as CSV
  ps-002 [proposed] Share a list
  ERROR misplaced-item: specs/ps-001-export-tasks.md - a complete item belongs in specs/complete/
  unblocked: ps-002; next id: ps-003
  result: NOT OK
```

And the repair plan for it:

```text
  would repair (move): specs/ps-001-export-tasks.md -> specs/complete/ps-001-export-tasks.md
  would repair (relink): roadmap.md
```

### Findings

| Finding | Severity | What to do |
|---|---|---|
| `misplaced-item` | error | A status and folder disagree. Repairable: run `repair`. |
| `broken-link` | error | A local link points nowhere. Repairable when a move caused it; otherwise fix the link. |
| `duplicate-id`, `invalid-id`, `id-filename-mismatch` | error | Each file needs a unique `ps-NNN` id that matches the start of its file name. |
| `missing-field`, `malformed-metadata`, `invalid-status` | error | Fix the YAML metadata. `id`, `title`, and `status` are required; `blockers` must be a list of non-empty descriptions. |
| `missing-dependency`, `dependency-cycle` | error | A `depends_on` id does not exist, or items depend on each other in a loop. |
| `orphaned-supporting-file` | error | A `supporting_files` entry names an item that does not exist. |
| `reused-archived-id` | error | The id already belongs to a different archived item in Delivered. Ids are permanent; give the live item the suggested next id. |
| `conflicting-archived-status` | error | Delivered records the same id as both complete and dropped. Keep the correct one. |
| `unsafe-path` | error | A symbolic link, or a path outside the roadmap root. It is never read or written. |
| `complete-without-delivery` | warning | Add the branch, commit, or pull request that delivered it. |
| `status-behind-delivery` | warning | A `proposed` or `ready` item already has delivery references; confirm its status. |
| `unresolved-delivery-ref` | warning | A recorded commit hash is not in the repository you ran the check from. Expected when a shared roadmap's work landed in another repository. |
| `depends-on-dropped` | warning | A prerequisite was dropped; rethink the dependency. |
| `unknown-dependency-status` | warning | A prerequisite was archived without a recorded status; confirm it from evidence and record it in Delivered. |
| `follow-up-malformed`, `follow-up-missing-field`, `follow-up-invalid-status`, `follow-up-duplicate-id` | error | Fix the named entry in `follow-ups.md`. See [Follow-ups](#follow-ups) for the fields. |
| `follow-up-unknown-ps` | error | A follow-up names a PS that is not in the roadmap or its archive records. |
| `follow-up-overdue` | warning | The review date has passed. Record the outcome, or agree a new date. |
| `unsupported-field` | warning | The metadata has a key the roadmap does not use. |

Repair only moves resolved items and fixes the links those moves break. It never changes a status, rewrites a decision, reprioritizes, touches application files, or writes outside the roadmap root. The agent always shows the plan and runs `--apply` only after you agree. Everything else is fixed by hand, with you, or left reported.

## What it never does

The roadmap command plans; it never delivers. It may read anything relevant (source, tests, configuration, `.knowledge/`, Git history, branches), but it:

- writes only roadmap files, and only inside the resolved roadmap root;
- never changes application code, tests, configuration, dependencies, deployment files, `.knowledge/`, or anything under `.devspark.work/specs/`;
- never builds, runs tests, or applies a quick fix it notices; it records a defect or concern as a finding or a proposed PS instead;
- never resets, stashes, overwrites, or cleans your working-tree changes;
- never runs `/devspark-specify` or any delivery command;
- never writes or changes the Vision without your explicit confirmation, and never changes it just because the path got harder;
- never decides priorities, direction, sizing, or status without your approval in the conversation.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "No roadmap exists at …" | Nothing is at the resolved location. That is fine; a roadmap is optional. Ask to establish one, or pass `--root` if it lives elsewhere. |
| The configured shared roadmap is reported missing | The planning repository is not checked out where `roadmap.root` expects it. Check it out there; the command will not recreate it. |
| The agent will not write to my planning folder | A location outside the repository must be named with `--root` or set in `roadmap.root`. |
| An item is not listed as ready to start | A dependency is not `complete` (live or in Delivered), or the item still has `blockers`. Resolve the dependency, or remove blockers that no longer apply. |
| Release did not archive my roadmap | You declined the offer, nothing was staged in `specs/complete/`, the layout preserves paths, the roadmap is outside the repository, or the release archive is outside the repository. |
| Specify ignored my roadmap | Specify reads a roadmap only when you name a PS, for example `/devspark-specify ps-001`. |
| A PowerShell script stops because it requires version 7.0 | You ran it in Windows PowerShell 5.1. Run it with `pwsh`, or use the Bash script. |

## Related

- [Skill Catalog](prompt-lifecycle-mapping.md): every skill and where `/devspark-roadmap` fits.
- [How It Works](../get-started/how-it-works.md): the single delivery path a PS hands off to.
- [Troubleshooting Your App](troubleshooting-usage.md): where you are on the delivery path.
- [Knowledge](knowledge-management.md): the current-state record a progress review reads.
