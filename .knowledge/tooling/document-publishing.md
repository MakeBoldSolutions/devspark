---
id: document-publishing
type: authoritative-reference
title: "Document publishing through the release skill"
appliesTo:
  - templates/commands/specify.md
  - templates/commands/implement.md
  - templates/commands/release.md
  - templates/documentation/
---

<!-- markdownlint-disable MD025 -->

# Document publishing

Document initiatives use the existing specify, implement, review, and release skills. Specify
captures audience, sources, owner, review path, and target when those facts matter. Implement edits
the approved corpus and prepares its publication configuration. Release accepts `--publish-docs`
and includes the document build, artifact, target, and live publication evidence in its normal
release workflow. Its context helper remains a read-only Git delta provider; the agent interprets
the publication request from user input.

Existing site generators and deployment workflows take precedence. A repository without them can
adapt the landing-page, MkDocs configuration, and GitHub Pages workflow starters under
`templates/documentation/`. Release packages and the site distribution include them through the
existing recursive template packaging. The starters are copied into consumer-owned paths only
when the user requests publication setup; install and upgrade still manage `.devspark/` only.

Publication input is an explicitly selected, approved document corpus. Repository-owned knowledge
and work products are not automatically public content. The landing page and navigation account
for every publishable document, and excluded drafts/internal files stay out of the artifact.
The fallback config treats omitted navigation files, missing linked documents, and missing anchors
as strict build failures. It uses a dedicated `.site/documentation` output directory.

Existing release and authorization rules apply. `--dry-run` is read-only, including when combined
with `--publish-docs`. Consumer document versions never replace the installed `.devspark/VERSION`.
The Pages starter validates pull requests and deploys only from `main`; production publication is
reported from the configured host and live URL checks, rather than inferred from a local build.
