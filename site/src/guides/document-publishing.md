# Publish documents with DevSpark

Use DevSpark's existing skills to create, review, and publish a document set. The document workflow
previously maintained in DocSpecSpark now lives here.

## Write and review the documents

Start with the outcome you need:

```text
/devspark-specify Prepare our approved operations handbook for publication
```

The skill establishes the audience, sources, document owner, review path, and destination from
your request and repository. It reuses facts you already supplied. Continue with
`/devspark-implement` to write or update the approved documents, citations, landing page, navigation,
and publishing configuration. Use the existing PR and review skills when your repository requires
them. This also works in a document-only repository.

## Publish through the release skill

From `main`, request document publication as part of the standard release:

```text
/devspark-release --publish-docs
```

The skill follows your existing site generator and deployment workflow. It checks the approved
content, builds the artifact, verifies links and the public base path, and includes the source
commit, document version, artifact, and target in the release plan. Existing authorization is
reused; missing authority or host access is reported with the ready artifact and remaining action.
Publication is complete when the host reports success and the live document pages work.

To inspect the proposed release without writing files, installing tools, building, or publishing:

```text
/devspark-release --publish-docs --dry-run
```

Standard release cleanup and archival still apply. The installed `.devspark/VERSION` describes
the toolkit; a consumer document release uses the repository's document version or tag convention.
See [Releases and Hotfixes](release-management.md) for the normal release rules.

## A repository without a publishing setup

DevSpark includes three starters:

| Installed starter | Consumer-owned destination |
|---|---|
| `.devspark/templates/documentation/index-template.md` | `docs/index.md` |
| `.devspark/templates/documentation/mkdocs-template.yml` | `mkdocs.yml` |
| `.devspark/templates/documentation/github-pages-workflow-template.yml` | `.github/workflows/documentation.yml` |

Ask `/devspark-implement` to adapt them to your selected corpus and target. Existing sites keep
their own generator and workflows. These files are publication starters, not an additional install
or a separate command set; the standard quickstart installs them with the other templates.

The MkDocs starter uses the built-in theme and search, an explicit navigation tree, and a dedicated
`.site/documentation` output folder. Its workflow pins MkDocs to `1.6.1`. It validates pull requests
and publishes `main` through the `github-pages` environment. Enable workflow-based GitHub Pages
for the chosen repository before deploying. Keep the generated output ignored.

Replace `{{SITE_NAME}}`, `{{SITE_URL}}`, and `{{REPOSITORY_URL}}` with the real title, configured
public URL, and source repository. Match `docs_dir`, `edit_uri`, navigation, workflow path filters,
and artifact path to your chosen layout. A project site includes its repository prefix in
`site_url`; a configured custom domain may use the domain root.

For the fallback setup, verify the site before publication:

```bash
python -m pip install mkdocs==1.6.1
python -m mkdocs build --strict
```

Every approved document belongs in the navigation or a linked section catalog. The fallback's
strict settings report omitted navigation files, missing document links, and missing anchors.
Inspect the generated landing page, section pages, search, assets, and canonical URLs as well.

## Keep the publishing boundary explicit

Publish only the selected, approved corpus. DevSpark does not copy the whole repository or expose
`.knowledge/`, `.documentation/`, `.devspark.work/`, `.devspark/`, or `.archive/` as website input.
Drafts and internal files remain excluded unless their owner explicitly includes them. Preserve
source attribution and review status, and keep unapproved material outside the generated artifact.
