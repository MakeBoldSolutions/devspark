# Project command support

**Status**: Complete
**Branch**: `001-work-project-command-support`
**Basis**: repository at `8599c11` (9.10.3)

## Intended outcome

A team can add its own command at `.devspark.work/commands/devspark.<name>.md`, run it as
`/devspark-<name>` in the agent it uses, and keep it through every upgrade.

A **project command** is a prompt at that team path whose `<name>` is not a stock command. Today
DevSpark resolves such a prompt but treats it inconsistently:

| Where | Today |
|---|---|
| Quickstart Step 7 (Step 4 for Copilot) | Creates entry points for stock commands only |
| `templates/commands/upgrade.md`, "Orphaned overrides" | Says a custom command is not orphaned |
| All six quickstarts, Step 11 "Orphaned overrides" | Recommends deleting or re-pointing any prompt without a stock default, so it flags custom commands |
| `upgrade.md` 7c, "Orphans" | For agents other than Copilot, lists every `devspark-<name>.<ext>` without a stock command for deletion |
| Quickstart orphan rule | Lists only generated forms, so an entry point copied from the documented form is still listed |

One yes to the upgrade's confirmation deletes every listed entry point. The prompt survives, but the
command stops working.

## Behavior

1. **Create.** Install, Update and Repair create a missing entry point for each project command, for
   the agent being set up. An unchanged generated one may be refreshed. At the current version, a
   missing project entry point is enough to start Repair; otherwise a new command would be ignored.
2. **Same form as stock.** The entry point uses that agent's existing generated form: Markdown, TOML
   or Copilot skill, with the same three-step resolution. Its description comes from the prompt's
   frontmatter. A prompt without a description is reported and skipped; the install continues.
3. **Keep.** An entry point whose `<name>` has a prompt in the team folder or any
   `.devspark.work/{git-user}/commands/` folder is never listed for deletion.
4. **Still clean up.** A generated entry point with no stock command and no prompt is an orphan and is
   handled as today, after confirmation.
5. **Never overwrite edits.** An existing entry point that is not a generated form is left alone.
6. **Report separately.** Project commands appear in their own list, not as orphaned overrides and
   with no advice to delete them.
7. **Show name clashes.** When a release adds a stock command with a project command's name, the team
   prompt still wins, and the upgrade says that it now hides the new stock command.
8. **Show retired stock commands.** When a team override outlives its stock command, it is kept as a
   project command and reported as formerly stock, so the team can decide.

Invariant: install and upgrade never add, change or delete a file in `.devspark.work/`.

Architectural constraint: "stock" means listed in the release manifest, not present in
`.devspark/defaults/commands/`. Retired prompts stay on disk until the prune in Step 9.5, which runs
after entry points are handled.

## Acceptance evidence

- [x] Fixtures cover a Markdown agent, a TOML agent and Copilot, each with a project command. Its entry
      point is absent from the deletion list, and three runs leave the same bytes.
- [x] A fixture with a generated entry point and no prompt still lists it as an orphan.
- [x] Fixtures cover an edited entry point, a personal-only prompt, a missing description, a name
      clash and a formerly stock command.
- [x] A contract test checks that all six quickstarts and `upgrade.md` state the same create, keep and
      report rules. It fails against the current wording.
- [x] With no project commands, the existing retirement and install tests pass with their expected
      results unchanged.
- [x] In a scratch repository, a real agent run of Update creates a project command's entry point, the
      command runs, and a second Update proposes no deletion.
- [x] The command-body snapshot changes only for `upgrade.md`. Markdown lint passes.

```text
Empirical verification: REQUIRED (end-to-end)
Reason: mock-substituted-behavior — the tests use an oracle, while an agent carries out the real steps
```

## Decisions

- **Change the prompts; ship no new script.** Agents already create entry points and retire old ones
  from prose, checked by `tests/legacy_retirement_oracle.py`. A generator would need matching Bash and
  PowerShell versions and a writer for every agent format. Reconsider if the real agent run is unreliable.
- **The prompt file protects the entry point, not a marker.** It is the thing the team owns, it needs no
  new format, and it also protects entry points teams wrote by hand.
- **Reuse the three-step form.** The stock path does not exist for a project command, which is harmless
  because the first existing file wins. If the name later becomes stock, nothing needs rewriting.
- **Personal-only prompts are protected but get no entry point.** Entry points are shared by the whole
  repository, so creating one would give the team a command that works for one person.

## Not included

- New stock commands, including any for writing or reviewing articles
- A command that scaffolds project commands, or a format for sharing them between repositories
- Support scripts or packages that a project command needs
- Entry points for agents other than the one being set up
- Changes to resolution order or to the `devspark-` prefix

## Assumptions

- Between upgrades, a team adds an entry point by running Repair or copying the documented form.
- Teams commit their entry points, as they do for stock commands.
- This is additive, so it ships as a minor release.

## Likely files

- `quickstart/devspark_quickstart_*.md` (all six) and `templates/commands/upgrade.md`
- `tests/legacy_retirement_oracle.py`, `tests/test_legacy_retirement_contract.py`,
  `tests/fixtures/upgrade/` and the command-body snapshot
- `.knowledge/architecture/distribution-and-update-model.md`
- `site/src/get-started/upgrade.md`, with a short "Add your own command" section

## Blockers

None.

## Evidence

- Full suite: 2734 passed, 51 skipped. Markdown lint: 0 errors.
- The wording tests failed against the old guides and pass now.
- Real runs of the Claude Code quickstart against a local copy of this branch, in scratch repositories:
  Update handled every case above and listed only the true orphan for deletion; a second Update proposed
  no deletion; a run at the current version created the entry point for a newly added command. The new
  command ran and received its input. No file in `.devspark.work/` changed.
- Not covered by a real run: Copilot, TOML agents, and `/devspark-upgrade` itself. Contract tests cover
  their written rules, and the oracle covers Copilot and TOML behavior.

## Next action

Commit, then `/devspark-create-pr`.
