# Formats

## Notes

Common frontmatter fields are:

```yaml
---
id: "20261225153000"
title: One clear statement
type: permanent              # source | permanent | project
status: draft                # verified is human-only; archived is retained
para_scope: resource
topics: []                   # 1-4 values from vocabulary.md
entities: []                 # names or quoted "[[links]]"
related: []
sources: []                  # cards or notes supporting a knowledge page
aliases: []                  # other names or everyday questions this page answers
tags: []                     # search keywords, Chinese and English, no spaces
ai_processed: true
---
```

Source cards also use `snapshot`, `source_url`, `source_author`, `published_at`, `captured_at`,
`content_sha` and optional `basis` (`full-text`, `transcript`, `excerpt`, `abstract`, `post`).
Capture owns those values. An entity may name a page that does not exist; `health` suggests one
after at least three notes name it. Generated entity hubs use `type: entity`; maintenance commands
ignore these draft Dataview navigation pages rather than treating them as knowledge pages.

## Evidence

`check` verifies dates, numbers and sufficiently long quotations against linked originals. Use
`原文:` / `quote:`, a `[!quote]` callout, or quotation marks for verbatim text. Ellipses may skip
source words. Converted units may match, but rounded or calculated values remain findings. A clean
check means the value occurs somewhere in a source, not that the sentence is true.

## Disagreements

Knowledge pages use `## 分歧与过时 / Disagreements and superseded claims`. Put each material
conflict there with source links and dates. Empty sections contain `- 无` or `-`; `health` omits
them. `index` appends `⚠` to a page with a non-empty section.

## Human correction requests

```markdown
> [!fix] The dose is per day, not per week.
```

`health` returns the body `line`, text and `human_edited`. Accepted/partial edits use a file:

```json
[{"old":"per week","new":"per day"}]
```

Pass it to `correct`; rejection uses `resolve-fix`. A completed callout becomes `[!done]` and gains
a dated outcome line. `put` and `propose` cannot introduce a `[!fix]` callout.

## Proposals

A proposal has:

```yaml
---
type: proposal
status: open
decision: ""                # the human may set accept or reject
target: "[[03_Knowledge/page]]"
base_sha: "..."
---
```

The `.md` holds the reason, evidence warnings and diff; the adjacent `.new.txt` holds the candidate.
`decide` recognizes `accept|通过|yes` and `reject|拒绝|no`. Accepted and rejected proposals close;
a changed target stays open and appears in `failed`.

## Settings

`vault-wiki.md` at the vault root is written by `init` and changed only by the human. It may set
`inbox`, `sources`, `knowledge`, `system`, `snapshots`, `my_folders`, `ai_writes`, `my_headings`,
`reference_headings` and `timestamp_names`. `timestamp_names` is a boolean and defaults to `true`,
which prefixes captured card and snapshot names with their ID. When `false`, capture uses a
Windows-safe title (`-snapshot` remains on snapshots) and appends ` 2`, ` 3`, and so on when that
case-insensitive Markdown file name exists anywhere in the vault. IDs remain in frontmatter and
remain unique. Missing values use safe defaults. Unknown, malformed, absolute or overlapping paths
are refused rather than guessed.
