# Contributing to DevSpark

<!-- DevSpark — © 2026 Make Bold Solutions. Source: https://dev.makeboldspark.com -->

Hi there! We're thrilled that you'd like to contribute to DevSpark. Contributions to this project are [released](https://help.github.com/articles/github-terms-of-service/#6-contributions-under-repository-license) to the public under the [project's open source license](LICENSE).

Please note that this project is released with a [Contributor Code of Conduct](CODE_OF_CONDUCT.md). By participating in this project you agree to abide by its terms.

## Prerequisites for running and testing code

These are one time installations required to be able to test your changes locally as part of the pull request (PR) submission process.

1. Install [Python 3.11+](https://www.python.org/downloads/)
1. Install [uv](https://docs.astral.sh/uv/) for package management
1. Install [Git](https://git-scm.com/downloads)
1. On Windows, install [PowerShell 7+](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows) (`pwsh`) — the PowerShell scripts and their tests need it. Windows PowerShell 5.1 is not supported: every script under `scripts/powershell/` declares `#requires -Version 7.0` and stops with a version error on 5.1
1. Have an [AI coding agent available](README.md#-supported-ai-agents)
1. Install [`jq`](https://jqlang.org/download/) if you plan to run the bash-variant script tests locally (e.g. `tests/test_knowledge_document_contract.py`'s `*_bash` tests, and `add_devspark_metric` in `scripts/bash/common.sh`) — these tests skip cleanly without it, but won't exercise the bash code paths
1. If you're editing `scripts/bash/*.sh` on a Mac, see [scripts/README.md](scripts/README.md#bash-version-constraint) — those scripts must stay compatible with macOS's bash 3.2, not just whatever `bash` is first on your `PATH`

<details>
<summary><b>💡 Hint if you are using <code>VSCode</code> or <code>GitHub Codespaces</code> as your IDE</b></summary>

<br>

Provided you have [Docker](https://docker.com) installed on your machine, you can leverage [Dev Containers](https://containers.dev) through this [VSCode extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers), to easily set up your development environment, with aforementioned tools already installed and configured, thanks to the `.devcontainer/devcontainer.json` file (located at the root of the project).

To do so, simply:

- Checkout the repo
- Open it with VSCode
- Open the [Command Palette](https://code.visualstudio.com/docs/getstarted/userinterface#_command-palette) and select "Dev Containers: Open Folder in Container..."

On [GitHub Codespaces](https://github.com/features/codespaces) it's even simpler, as it leverages the `.devcontainer/devcontainer.json` automatically upon opening the codespace.

</details>

## Submitting a pull request

> [!NOTE]
> If your pull request introduces a large change that materially impacts the repository (e.g., you're introducing new templates, arguments, or otherwise major changes), make sure that it was **discussed and agreed upon** by the project maintainers. Pull requests with large changes that did not have a prior conversation and agreement will be closed.

1. Fork and clone the repository
1. Configure and install the dependencies: `uv sync`
1. Create a new branch: `git checkout -b my-branch-name`
1. Make your change, add tests, and make sure everything still works
1. Test any template/command changes against a sample project if relevant (see "Testing template and command changes locally" below)
1. Push to your fork and submit a pull request
1. Wait for your pull request to be reviewed and merged.

Here are a few things you can do that will increase the likelihood of your pull request being accepted:

- Follow the project's coding conventions.
- Write tests for new functionality.
- Update documentation (`README.md`, `site/src/`) if your changes affect user-facing features.
- Keep your change as focused as possible. If there are multiple changes you would like to make that are not dependent upon each other, consider submitting them as separate pull requests.
- Write a [good commit message](http://tbaggery.com/2008/04/19/a-note-about-git-commit-messages.html).
- Test your changes with the Spec-Driven Development workflow to ensure compatibility.
- **Agent-agnostic architecture**: Stock prompts live in `.devspark/defaults/commands/`, while repo-owned overrides live in `.devspark.work/commands/`. Platform directories (`.claude/`, `.github/`, `.cursor/`, etc.) should only contain thin shims. If you add or modify a command template, ensure it works for all agents.
- **Multi-user safe**: Changes should respect the per-user override pattern (`.devspark.work/{git-user}/commands/`). Shared prompts must not break when personalized overrides exist.

## Development workflow

When working on devspark:

1. Test changes by running the affected `/devspark-*` skills in your coding agent of choice:
   - Core: `/devspark-specify`, `/devspark-plan`, `/devspark-tasks`, `/devspark-implement`
   - Quality: `/devspark-pr-review`, `/devspark-site-audit`, `/devspark-critic`
2. Verify templates are working correctly in `templates/` directory
3. Test script functionality in the `scripts/` directory
4. Update `.knowledge/governance/constitution.md` when major process changes affect project governance
5. **Lint all markdown before pushing** (Constitution §VIII): run `npx markdownlint-cli2 "**/*.md"`
   and resolve all errors. CI will block the PR if any errors remain.

### Git test fixtures

Pytest disables automatic Git maintenance and garbage collection for its subprocesses
using session-scoped environment configuration. This prevents background Git housekeeping
from changing cached fixture repositories while tests copy them, including disappearing
`maintenance.lock` files. Existing environment configuration is preserved and restored
after the session; no user or repository Git configuration is changed.

Run standalone contract scripts through pytest's `test_contract_scripts.py` wrapper to
inherit the same isolation.

### Testing template and command changes locally

Installing via the quickstart guides pulls released packages, which won’t include your local changes.  
To test your templates, commands, and other changes locally, follow these steps:

1. **Create release packages**

   Run the following command to generate the local packages:

   ```bash
   ./eng/release/create-release-packages.sh v1.5.0
   ```

2. **Copy the relevant package to your test project**

   ```bash
   cp -r .genreleases/sdd-copilot-package-sh/. <path-to-test-project>/
   ```

3. **Open and test the agent**

   Navigate to your test project folder and open the agent to verify your implementation.

## About DevSpark

DevSpark is an independent, community-maintained project. It provides a structured, spec-driven development process for AI coding assistants through 30 prompt templates and helper scripts.

## AI contributions in DevSpark

> [!IMPORTANT]
>
> If you are using **any kind of AI assistance** to contribute to DevSpark,
> it must be disclosed in the pull request or issue.

We welcome and encourage the use of AI tools to help improve DevSpark! Many valuable contributions have been enhanced with AI assistance for code generation, issue detection, and feature definition.

That being said, if you are using any kind of AI assistance (e.g., agents, ChatGPT) while contributing to DevSpark,
**this must be disclosed in the pull request or issue**, along with the extent to which AI assistance was used (e.g., documentation comments vs. code generation).

If your PR responses or comments are being generated by an AI, disclose that as well.

As an exception, trivial spacing or typo fixes don't need to be disclosed, so long as the changes are limited to small parts of the code or short phrases.

An example disclosure:

> This PR was written primarily by GitHub Copilot.

Or a more detailed disclosure:

> I consulted ChatGPT to understand the codebase but the solution
> was fully authored manually by myself.

Failure to disclose this is first and foremost rude to the human operators on the other end of the pull request, but it also makes it difficult to
determine how much scrutiny to apply to the contribution.

In a perfect world, AI assistance would produce equal or higher quality work than any human. That isn't the world we live in today, and in most cases
where human supervision or expertise is not in the loop, it's generating code that cannot be reasonably maintained or evolved.

### What we're looking for

When submitting AI-assisted contributions, please ensure they include:

- **Clear disclosure of AI use** - You are transparent about AI use and degree to which you're using it for the contribution
- **Human understanding and testing** - You've personally tested the changes and understand what they do
- **Clear rationale** - You can explain why the change is needed and how it fits within DevSpark's goals
- **Concrete evidence** - Include test cases, scenarios, or examples that demonstrate the improvement
- **Your own analysis** - Share your thoughts on the end-to-end developer experience

### What we'll close

We reserve the right to close contributions that appear to be:

- Untested changes submitted without verification
- Generic suggestions that don't address specific DevSpark needs
- Bulk submissions that show no human review or understanding

### Guidelines for success

The key is demonstrating that you understand and have validated your proposed changes. If a maintainer can easily tell that a contribution was generated entirely by AI without human input or testing, it likely needs more work before submission.

Contributors who consistently submit low-effort AI-generated changes may be restricted from further contributions at the maintainers' discretion.

Please be respectful to maintainers and disclose AI assistance.

## Resources

- [How to Contribute to Open Source](https://opensource.guide/how-to-contribute/)
- [Using Pull Requests](https://help.github.com/articles/about-pull-requests/)
- [GitHub Help](https://help.github.com)
