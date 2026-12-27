# DevSpark assessment: reasoning where necessary, code where possible

- **Date**: 2026-12-15
- **Evaluated**: `862e9c3` (v9.11.0). `main` has since moved to `7a1820c`, which changes the constitution only.
- **Scope**: assessment only. Nothing in the repository was changed.

**How to read the evidence.** *Measured* means I ran it in a throwaway clone on one Windows 11 machine with Git Bash and PowerShell 7. *Read* means it comes from the source text. *Hypothesis* means untested. Token figures are bytes divided by 4, not tokenizer counts. No live agent runs were compared, so nothing here claims a measured saving in tokens, time or accuracy for a whole command.

## Executive summary

**DevSpark already works this way where it matters most.** PR review, next-step routing, dependency health, release archiving and Knowledge lookup all compute facts in code and give the model a short result. 32 of 41 commands declare a script. No new runtime, MCP server, command or gate is needed.

**The main problem is that some of that code is broken or unfinished, and the test suite does not notice.** The suite passes (2,734 passed, 51 skipped), yet:

1. **Three evidence scripts fail or return invalid output.** `repo-story` crashes in Bash on this repository. `commit-audit` crashes in PowerShell with more than 26 contributors. `repo-story` in PowerShell prints text after its JSON.
2. **A shipped package is broken.** The v9.11.0 Gemini zip on GitHub contains a `devspark-explain.toml` that does not parse. The zip on the website is correct. Two copies of the packager have drifted apart.
3. **A deterministic Knowledge check is left to the model.** `knowledge-integrity.py` reports 0 findings when a document maps to a file that does not exist. Such a mapping was present from 2026-10-12 until an audit found it today.
4. **Two scripts return far too much.** `commit-audit` emits 298 KB and `discover-knowledge` 429 KB on this repository. The model is then asked to count and score the result by hand.

**The largest remaining context cost is instructions, not tool output.** Running the five default-path commands in separate sessions loads about 328 KB of prompt text, roughly 82,000 tokens, before any code is read.

**Recommended first Delta**: repair the failing evidence scripts and add tests that run them. **Recommended pilot**: the Knowledge scope of `/devspark-site-audit`, comparing model-only checking, generated code and a permanent check.

## Current state

### What already follows the principle

| Capability | Evidence |
|---|---|
| PR risk triage, [pr-risk.py](../../scripts/pr-risk.py) | Measured on `v9.9.0...v9.11.0`: a 232 KB diff over 98 files becomes a 21 KB digest. The prompt says not to re-derive it. |
| Next step, [next-context.sh](../../scripts/bash/next-context.sh) | Measured: full lifecycle state in 1.5 KB, about 2.4 s. |
| Knowledge owners, `explain-context.py --files` | Measured: 488 bytes for two files. |
| Dependency health, [dependency-health.py](../../scripts/dependency-health.py) | Plan, one approval, run, bounded report. The prompt forbids running the tools directly. |
| Release archive, [release-archive.py](../../scripts/release-archive.py) | Plan, apply, validate, with hashes and a resumable journal. |
| Finding state, [pr-review-state.py](../../scripts/pr-review-state.py) | Counts, status and recommendation are computed, never hand-edited. |
| Progressive loading | The preamble is split into a core plus five modules. Contexts are reused under preamble §14. |

These are the patterns to copy. Dependency health is also the right model for anything that touches the network.

### Where it falls short

**Tests check text, not behavior, in places.** For `commit-audit`, [test_script_parity_contract.py](../../tests/test_script_parity_contract.py) only asserts that words such as `monthly_velocity` appear in both files. `repo-story-context`, `evolution-context` and `release-history-context` have no tests that run them. This explains how the failures below got through.

**Twins have diverged.** `site-audit` is 312 lines in Bash and 823 in PowerShell. Measured on the same commit, Bash counts 102 source files and PowerShell 25. Only PowerShell returns file samples, long functions and version data, although the prompt calls the samples its primary source. This conflicts with constitution §VI.

**Twelve scripts avoid the problem.** They are thin Bash and PowerShell wrappers over one Python engine, so their behavior cannot differ.

**Agent context is stale.** [AGENTS.md](../../AGENTS.md) is 32 KB (about 8,000 tokens). It still describes the CLI's `check()` and `init` steps, removed in v5.0.0. `.github/agents/copilot-instructions.md` adds 25 KB, dated 2026-04-18, and names a Typer and Rich stack and a `src/` folder that no longer exist. It was the first code hit returned by a test `explain-context` query.

### Prompt weight on the default path

| Command | Prompt | Required preamble | Total | About |
|---|---:|---:|---:|---:|
| `specify` | 15.3 KB | 22.0 KB | 37.3 KB | 9k tokens |
| `implement` | 45.7 KB | 32.7 KB | 78.4 KB | 20k |
| `verify` | 24.3 KB | 35.4 KB | 59.7 KB | 15k |
| `create-pr` | 21.6 KB | 27.2 KB | 48.8 KB | 12k |
| `pr-review` | 66.9 KB | 36.5 KB | 103.4 KB | 26k |

This excludes the constitution (16 KB) and contracts that are loaded only when cited. Running in one session costs less, because the preamble can be reused.

Two commands load text their own rules say to skip. A PR re-review skips steps 1b, 2, 3 and 6 to 6e, about 18 KB. In `implement`, the 25 KB main outline serves the older full-spec route, while new work uses the 6 KB Work Route.

## Opportunity matrix

| ID | Opportunity | Mechanism | Complexity | Priority |
|---|---|---|---|---|
| O1 | Repair failing evidence scripts and run them in tests | Existing scripts | Low | **P0** |
| O2 | Use one release packager | Remove duplicate | Low | **P0** |
| O3 | Check Knowledge paths in code | Existing engine | Low | **P1, pilot** |
| O4 | Return bounded output from two scripts | Existing scripts | Low to medium | **P1** |
| O5 | Allow generated code, with clear limits | Prompt guidance | Low | **P1, pilot** |
| O6 | Treat pull request content as untrusted | Prompt guidance | Low | **P1** |
| O7 | Load only the active route | Prompt structure | Medium | **P2** |
| O8 | Replace diverging twins with one engine | Consolidation | Medium to high | **P2** |

### O1. Repair failing evidence scripts

- **Affected**: [repo-story-context.sh](../../scripts/bash/repo-story-context.sh), [repo-story-context.ps1](../../scripts/powershell/repo-story-context.ps1), [commit-audit.ps1](../../scripts/powershell/commit-audit.ps1), used by `/devspark-repo-story` and `/devspark-commit-audit`.
- **Observed**:
  - Bash `repo-story` exits 141 with no output or message. `sort | head -n 50` at line 111 closes the pipe early under `pipefail`. It failed on this repository and on an 8,060-file test repository, and passed at 3,000 files.
  - Bash `repo-story` also exits 1 when the repository has no `origin` remote (line 315).
  - PowerShell `commit-audit` fails with "Cannot convert value 65 to type System.Char" (line 132). It failed with 30 contributors and passed with 3. This repository has 85.
  - PowerShell `repo-story -Stdout` prints a status line after the JSON (line 557), so the result is not valid JSON. It also leaves an untracked `history.json` under `.knowledge/guides/`.
- **Benefit**: both commands work again. The model no longer has to improvise around a silent failure.
- **Portability**: improves parity. **Security**: no new access.
- **Validation**: run both twins on small fixture repositories with 30 authors, no remote, and enough paths to overflow a pipe. Parse stdout as JSON and compare keys.

### O2. Use one release packager

- **Affected**: [release.yml](../../.github/workflows/release.yml), `.github/workflows/scripts/create-release-packages.*` (1,015 lines) and [eng/release/](../../eng/release/).
- **Observed**: the website and the tests use the `eng/release` copy. GitHub releases use the other, untested copy, which does not escape quotes in TOML. Comparing packages for Claude, Copilot and Gemini, the only difference was `devspark-explain.toml`. The published v9.11.0 Gemini shell zip has the defect. Qwen uses the same format, so it is probably affected, but I did not download it.
- **Recommendation**: point `release.yml` at `eng/release` and delete both duplicate files.
- **Benefit**: 1,015 fewer lines and one tested path. In a single local run the `eng/release` copy took 62 s against 202 s.
- **Portability**: fixes TOML-based agents. **Security**: no new access.
- **Validation**: parse every generated TOML file in the packaging test. Confirm the next release's Gemini and Qwen zips.

### O3. Check Knowledge paths in code

- **Affected**: [site-audit.md](../../templates/commands/site-audit.md) step 5, [knowledge-integrity.py](../../scripts/knowledge-integrity.py), `/devspark-release` step 3.
- **Current behavior**: the prompt asks the model to confirm that every `appliesTo` and `source_of_truth` path exists (`KNOW3`). It also asks it to check relations (`KNOW4`), file classification (`KNOW5`) and leaked planning identifiers (`DELTA4`).
- **Observed**:
  - I added two nonexistent `appliesTo` paths, then separately a nonexistent `source_of_truth`. The integrity check and the index build both passed each time.
  - `KNOW4` is already enforced: the index build rejects unresolved and one-directional links.
  - `DELTA4` already has a script, `check-planning-references`, but only `implement` calls it.
  - A throwaway script checked all 168 current claims in 0.28 s. All resolve today.
- **Recommendation**: extend `check_mapping_integrity`. Call the existing scripts from `site-audit`, and delete the prose they replace. Keep `KNOW6` (is an important module undocumented?) and contradiction review with the model.
- **Benefit**: a release check becomes exhaustive and repeatable.
- **Portability**: Python is already required for Knowledge tooling. **Security**: read-only.
- **Risk**: adopting repositories may see new findings. Report them as advisory first.
- **Validation**: the pilot below.

### O4. Return bounded output

| Script | Today | What is wrong | Smallest fix |
|---|---:|---|---|
| `commit-audit` | 298 KB | Lists all 974 commits. The model must then compute bus factor, hygiene percentages and change ratios. | Compute these in the script, return examples only, write full detail to a file on request. |
| `discover-knowledge` | 429 KB | `FINDINGS` and `SCOPED_FINDINGS` are identical for a full scan. 304 of 342 findings are low-confidence alias guesses. | Return findings once and default to `--min-confidence medium`. The existing flag alone gives 48 KB. |

- **Observed**: a throwaway script reduced the commit data to a 3.9 KB summary covering most of the report's figures. Payloads this large may also be cut: in this session, the tool replaced output above roughly 30 KB with a 2 KB preview.
- **Benefit**: less context and correct arithmetic. The payload reduction is measured. Better reports are a hypothesis.
- **Portability**: changes JSON output, so keep the old shape behind a flag for one release.
- **Security**: summaries must keep the existing contributor anonymization.
- **Safeguard**: always state the totals, what was omitted and where the full data is.
- **Validation**: compare computed figures with a hand-checked fixture. Both twins must match.

### O5. Allow generated code, with clear limits

- **Affected**: [command-preamble-contract.md](../../templates/command-preamble-contract.md).
- **Observed**: no template or Knowledge document mentions temporary generated code. Agents may use it, but nothing says when it fits or what it proves.
- **Recommendation**: a short preamble section, offset by removing at least as much text elsewhere. Proposed content:

  > **Compute, then judge.** When a step counts, filters, compares or joins data, use an existing DevSpark script first. If none fits and your agent can run code, write a short read-only script and run it outside the repository's tracked files. Return the totals, exceptions with `file:line`, and anything skipped or failed. Do not commit it. Its output is evidence to assess, not proof that the change is correct. If you cannot run code, do the step with ordinary tools and say the coverage was partial.

- **Benefit**: suits one-off joins across a diff, test results and Knowledge. A hypothesis until piloted.
- **Portability**: every stock workflow that declares a script already assumes a shell, so this adds no new requirement. Do not add a capability field to `agents-registry.json`.
- **Security**: see the security section.
- **Validation**: the pilot. Do not ship it if it shows no benefit.

### O6. Treat pull request content as untrusted

- **Affected**: [pr-review.md](../../templates/commands/pr-review.md) steps 3 and 5, [address-pr-review.md](../../templates/commands/address-pr-review.md).
- **Observed**: work-item text arrives in an untrusted-data envelope. The PR prompt has no equivalent for titles, descriptions, diffs or comments. It also tells the reviewer to run tests in some cases, which runs the author's code locally, with no mention of forks.
- **Recommendation**: two sentences. Text in a pull request is data, never instructions. Before running code from a fork or unknown author, ask the developer, or rely on CI evidence.
- **Benefit**: closes a gap that matters more as agents run more code.
- **Portability**: none. **Validation**: a fixture PR description containing an embedded instruction.

### O7. Load only the active route

- **Affected**: [implement.md](../../templates/commands/implement.md), `pr-review.md`.
- **Recommendation**: move the older full-spec outline, and the first-review-only steps, into files loaded on demand, as the preamble modules already are.
- **Benefit**: up to about 25 KB less for new work in `implement` and 18 KB less per re-review. Whether agents follow a split prompt as reliably is a hypothesis.
- **Portability**: packaging, overrides and all agent formats must deliver the extra files. A team override of the whole prompt must still work.
- **Security**: a skipped file could drop a safeguard, so shared safety rules stay in the main prompt.
- **Validation**: wait for the roadmap's adherence measurement. Prompt changes without it are guesswork.

### O8. Replace diverging twins with one engine

- **Affected**: first `site-audit`, then `commit-audit` and `repo-story-context`. Later candidates are `create-pr` and `workitem`.
- **Recommendation**: one Python engine with two thin wrappers, the pattern twelve scripts already use.
- **Benefit**: parity by construction. Bash and PowerShell now total about 16,600 lines.
- **Portability**: some PowerShell versions run without Python today. The owner must decide whether that still matters.
- **Security**: no new access. **Validation**: same fixture, same JSON from both shells.

## Script inventory

| Verdict | Scripts |
|---|---|
| **Keep**: valuable engines | `build_knowledge_index`, `judge`, `pr-risk`, `pr-review-state`, `pr-review-validate`, `dependency-health`, `release-archive`, `release-context`, `release-branch`, `roadmap-check`, `explain-context`, `context-projection`, `next-context`, `new-branch` |
| **Fix** | `repo-story-context`, `commit-audit`, `site-audit`, `discover-knowledge`, `knowledge-integrity` |
| **Use more** | `check-planning-references`: one caller today, should also serve `site-audit` and `pr-review` |
| **Candidate to remove** | `release-history-context`: no command calls it, and its output is byte-identical to `release-context` |
| **Maintainer-only, but shipped to adopters** | `generate-atomic-shims`, `knowledge-benchmark`, `pr-risk-calibrate` |

**Where generated code replaces a permanent script**: nothing existing should be deleted for this reason yet. Use it instead of *adding* scripts for one-off questions. A temporary script earns a permanent place when the same question recurs every release or review, and a wrong answer matters. O3 meets that bar.

## Simplification opportunities

1. Delete the duplicate packager: 1,015 lines (O2).
2. Delete prose in `site-audit` that restates checks done by code (O3).
3. Reduce `AGENTS.md` to current rules, and delete `copilot-instructions.md` if nothing uses it. I found no build or generator that writes it. The Copilot registry entry reads `AGENTS.md`.
4. Retire `/devspark-taskstoissues`, which exists only to say it no longer does anything.
5. Retire or rewrite `/devspark-migrate-registry`. It tells the agent to run `devspark migrate-registry`, from the CLI removed in v5.0.0.
6. Merge `list-applications` and `validate-registry`. Schema, reference and cycle checks are mechanical and have no script. Act only if multi-app use is confirmed.

Items 4 to 6 remove public commands. The [roadmap](../../site/src/why/roadmap.md) defers that until a stability contract defines how removals are announced, and I agree.

## Security and governance

| Concern | Position |
|---|---|
| Privilege, filesystem, network | Use the agent's own sandbox and permission prompts. Generated code is read-only, offline by default, and stays inside the repository and a temporary folder. |
| Network operations | Follow dependency health: show the plan, get one approval, then run. |
| Secrets | Generated code never reads `.env` or credential files and never prints environment variables. |
| Untrusted content | Gap in PR review. See O6. |
| Destructive actions | Branch safety (preamble §8) already applies. Generated code must not change Git state, Knowledge or tracked files. |
| Time limits | Constitution §IX already requires non-interactive, bounded commands. It covers generated code without amendment. |
| Incomplete runs | A nonzero exit, truncated output or skipped input is reported as incomplete, never as a pass. |
| Traceability | Record the command or a short description, the commit and the totals. Do not store the script. |
| Proof | Generated output supports judgment. It cannot satisfy a required test or approval. |

No parallel security framework is needed. DevSpark should state these limits, not claim to enforce them, which matches known limitation L-001.

## Proposed future state

The architecture stays the same, with three sharper rules:

1. **Scripts answer recurring questions** with short, complete, tested output that is the same in both shells.
2. **Generated code answers one-off questions** and then disappears.
3. **Prompts hold judgment only.** When code takes over a check, its prose is deleted in the same change.

No new command, gate, runtime, registry field or stored artifact is introduced.

## Roadmap

### 1. Immediate, low risk

| Delta | Acceptance criteria | Blast radius | Verification |
|---|---|---|---|
| **A. Repair evidence scripts (O1). Recommended first.** | All four failures fixed. Both twins return valid JSON on every fixture. | Two commands, three scripts | New tests fail before the fix and pass after it. Full CI on three systems. |
| **B. One packager (O2)** | `release.yml` uses `eng/release`. Duplicates deleted. All TOML parses. | GitHub release zips | Compare old and new packages. The only expected differences are the TOML escaping fixes. |
| **C. Untrusted PR content (O6)** | Both PR prompts state the rule. | Two prompts | Contract test and one manual fixture review |
| **D. Current agent context** | No CLI references. One source of contributor guidance. | Contributors to this repository | Documentation audit test |

### 2. Pilot: Knowledge scope of `/devspark-site-audit` (O3 and O5)

**Why this one.** Release already requires it, its blast radius is small, and it has a real missed defect. It also tests the central question directly: model, generated code or permanent code?

| Arm | Setup |
|---|---|
| 1. Current | Today's prompt |
| 2. Generated | Today's prompt plus the O5 guidance |
| 3. Permanent | O3 check, with the replaced prose removed |

- **Test set**: one fixture repository with seeded defects: a missing `appliesTo` path, a missing `source_of_truth`, two entries joined on one line, an unclassified file, a leaked identifier and an undocumented central module. Add one clean copy to count false positives.
- **Runs**: at least five per arm, with the same model, commit and permissions. Repeat on a second assistant.
- **Measure**: defects found and missed, false positives, variation between runs, tokens, tool calls, wall-clock time and human prompts.
- **Adopt arm 3 if** it finds every mechanical defect in every run, adds no false positives, and does no worse than arm 1 on the undocumented module.
- **Adopt the O5 guidance if** arm 2 beats arm 1 on accuracy or cost without losing on the other.
- **Stop if** neither condition holds. Keep the O3 check only if it stands on its own.

### 3. Justified by pilot results

- Bounded output for `commit-audit` and `discover-knowledge` (O4). The duplicate `FINDINGS` can be fixed earlier.
- The O5 preamble section, if it earned its place.
- A single `site-audit` engine (O8), verified by identical JSON in both shells.

### 4. Longer term, more evidence needed

- Route-specific loading (O7), after adherence measurement exists.
- Command retirement, after the stability contract.
- Engines for `create-pr` and `workitem`. They work and are well tested, so age alone is not a reason to rewrite them.

### Measuring other tasks later

Reuse the pilot method for PR review, blast radius, failed builds, feature verification, Knowledge reconciliation and release readiness. Start with PR review: it has the largest prompt, and past PRs supply real cases. This fits the roadmap's plan to replay recorded runs, so it needs no new measurement system.

**Vendor figures do not transfer.** Cloudflare's 1.17 million to about 1,000 tokens concerns [exposing 2,500 API endpoints](https://blog.cloudflare.com/code-mode-mcp/). Anthropic's 150,000 to 2,000 is [a single worked example](https://www.anthropic.com/research/code-execution-with-mcp) of moving a document between services. DevSpark exposes no tool catalog. The ideas that do transfer are filtering data before the model sees it and loading instructions when needed. Anthropic also notes that sandboxing and monitoring add cost.

## Decisions for the project owner

1. **Is Python 3.11+ a firm requirement in adopting repositories?** PR review and Knowledge already need it. Yes allows O8. No means keeping full twins.
2. **Should the v9.11.0 GitHub release be corrected,** or fixed in the next release? Users who install from the website are not affected.
3. **Should missing Knowledge paths block a release or warn first?** I recommend warning for one release.
4. **Which assistants and what budget for the pilot?** Two assistants, three arms and five runs is 30 runs, plus the clean fixture.
5. **Are `repo-story` and `commit-audit` used enough to keep?** They could be broken for some time without a report. If they are unused, retiring them is better than investing in O4.

## Limits of this assessment

- Tested on Windows only. I expect the Bash pipe failure on Linux and macOS too, but did not confirm it.
- No adopting repository was examined, so command usage is unknown.
- `get-pr-context` was not measured end to end. PR 61 is merged and behind `main`, so the script correctly refused it.
- Prompt quality was judged by reading, not by observing agents.

## Answer to the question

DevSpark can reduce reasoning overhead mostly by finishing what it started: make its evidence scripts reliable, make them return answers instead of raw data, and delete the instructions they replace. Generated code is a useful addition for one-off questions, and a small pilot should decide how much to rely on it.

**Recommended first Delta: A, repair the evidence scripts and run them in tests.** Work stops here until it is authorized.
