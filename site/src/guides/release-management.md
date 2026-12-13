# Releases and production hotfixes

A hotfix is **the deployed release plus one small fix**, not a deployment of everything now
on `main`. Deploying a complete package is fine; it is the source delta that must stay small.

| Skill | Use it for |
|---|---|
| `/devspark-release` | Standard release from `main`: tests, Knowledge gates, CHANGELOG, version/tag, cleanup and archival |
| `/devspark-release --cut <tag>` | Cut a retained `release/<tag>` branch later from that exact standard-release tag |
| `/devspark-release --publish-docs` | Build and publish the approved document corpus through the configured site workflow |
| `/devspark-release-hotfix start <problem>` | Start one fix from a verified deployed commit on a live release line |
| `/devspark-release-hotfix pr` | Verify its scope and open a PR to the release branch |
| `/devspark-release-hotfix finish` | Verify the merged fix, tag the release branch, and start ports |
| `/devspark-cherry-pick <commit-or-merged-PR> --to <branch>` | Port one change on a fresh branch with source-SHA attribution |
| `/devspark-quickfix` | Record a small fix for a future standard release, never a production hotfix |

## Standard release

Continue work on `main` through normal PRs. When ready, run `/devspark-release` on `main`.
It retains the existing full archive plan/apply/validate process, cleanup, Knowledge checks,
versioning and CHANGELOG. The final offer cuts `release/<tag>` from the release tag, not from
whatever `main` contains later. Declining that offer does not undo the standard release.

The new line is a **candidate**, not deployed. Build the release branch, validate its exact
artifact in the accessible test environment, and have authorized operators promote that pinned
artifact. A successful build or tag does not prove deployment.

For document-only releases or software releases that publish documentation, see
[Document Publishing](document-publishing.md). The same release skill owns publication; existing
site tooling and document-version conventions continue to apply.

## Maintain the deployed line

Keep its release branch open while any production target runs that line. Protect `release/*`
with the same applicable PR, reviewer and build policies as `main`. Never merge `main` into a
release or hotfix branch, and never merge the whole release branch back to `main`.

For a hotfix, the agent reads deployment pipeline metadata, not production applications.
It follows each target's successful deployment through the release's pinned build to its source
commit. If targets differ, select the target explicitly. If a live branch is ahead of deployment,
review and explicitly confirm its additional commits before building that line.

Start the fix at the deployed SHA, agree exact files/directories in scope, and keep it single-purpose.
After verification, open its PR to the live release branch and use an allowed squash merge.
The single non-merge squash SHA is the source for finish and subsequent ports; if host policy
disallows squash, stop for a process decision. After merge, verify that branch and
create the next patch/build tag under the repository's existing scheme. Do not archive planning
work or update `main`'s version/CHANGELOG as part of this hotfix.

Resolve the exact release-branch build and pinned artifact for promotion; never choose the default
latest `main` build. The agent does not deploy production.

After every target supersedes a line, lock and retain its branch and immutable tags. Do not delete
or archive the branch. A rollback makes the restored line live again.

## Existing deployed code without a release branch

Bootstrap from the verified deployed SHA, without running a new standard release:

```bash
.devspark/scripts/bash/release-branch.sh bootstrap \
  --tag v1.2.3 --evidence /path/to/verified-evidence.json --dry-run
```

Inspect the exact commit and deployment/build IDs. After confirmation, rerun with `--yes`.
PowerShell uses `release-branch.ps1` with `-DryRun` or `-Yes`.
The helper creates the branch and tag only. It never pushes, deploys, archives, or changes the
source tree with a new commit. The source tree remains the deployed revision.

## Evidence input

The agent verifies latest successful deployments **immediately before each operation** and
passes a sanitized JSON projection. This is an input contract, not an independent proof of
deployment. The helper validates its shape, repository and commit consistency; it cannot
authenticate or refresh a file supplied by a caller.

```json
{
  "repository": "example-app",
  "deployments": [
    {
      "target": "primary",
      "deploymentId": 101,
      "releaseId": 102,
      "buildId": 103,
      "sourceSha": "1111111111111111111111111111111111111111",
      "commit": "1111111111111111111111111111111111111111",
      "status": "succeeded",
      "timestamp": "2000-01-01T00:00:00Z",
      "timestampField": "completedOn"
    }
  ]
}
```

`sourceSha` is the artifact's original SHA; `commit` is the verified SHA in the current repository.
For migrated history, preserve the mapping evidence. Keep one latest successful record per target;
use `--target <name>` when their commits differ. For recovered soft-deleted attempts, explicitly
identify `lastModifiedOn` instead of claiming a completion timestamp. Missing independent build
checks remain unavailable; never replace the pinned build.

Persist cumulative sanitized evidence in the configured canonical docs repository and generate
per-repository history from it. Retention in the deployment service must not erase already recovered
history. Do not copy credentials, identities, request bodies or raw service responses into it.
Automatic service querying and history generation are not implemented by the local Git helper;
the calling agent must use the repository's configured evidence collection/publishing workflow
and report unavailable automation explicitly.

## Port the fix

Run `/devspark-cherry-pick <merged-sha> --to main` and separately for any newer candidate.
The helper checks whether the patch already exists, creates a fresh target-based work branch,
and runs `git cherry-pick -x`. It compares stable patch IDs and never picks directly onto a
protected branch.

On conflict it reports the files and aborts the pick. Nothing is resolved automatically.
An authorized person can choose a manual retry with close review, or track the deferred port.
Run the target's tests/build before opening its PR. Track each port as open, merged, or
not needed with a reason; an open PR is not a merged port.

## Local helper examples

Global flags may precede or follow the subcommand. All mutation requires confirmation.
`--dry-run` writes nothing, including when combined with `--yes`.

```bash
.devspark/scripts/bash/release-branch.sh cut --tag v1.2.3 --dry-run
.devspark/scripts/bash/release-branch.sh hotfix-start \
  --release release/v1.2.3 --evidence /path/to/verified-evidence.json \
  --name repair --scope src/component --scope tests/component --dry-run
.devspark/scripts/bash/release-branch.sh hotfix-check \
  --record .devspark.work/hotfixes/001-hotfix-repair.json \
  --evidence /path/to/verified-evidence.json
.devspark/scripts/bash/release-branch.sh cherry-pick \
  --source <one-commit-sha> --to origin/main --dry-run
```

Helpers run offline against fetched local Git refs and verified evidence. Refresh refs before
using them. They do not run project-specific tests, open PRs, push refs, enforce host policies,
or deploy; the skill performs those separate steps with explicit authorization.
