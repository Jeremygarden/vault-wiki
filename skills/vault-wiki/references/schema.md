# Formats

## Frontmatter

```yaml
---
id: "20261225153000"        # timestamp, unique
title: One sentence stating the point
type: source                # source | permanent | project
status: draft               # draft | verified (human only) | archived
para_scope: resource        # project | area | resource
topics:                     # 1-4, only from 90_System/vocabulary.md
  - sleep
entities:                   # people, products, organisations, methods
  - "[[Matthew Walker]]"
related:                    # at most 3 closely related notes
  - "[[20261220101010-caffeine]]"
sources:                    # permanent pages: the cards or notes used
  - "[[10_Sources/20261224090000-study]]"
snapshot: "[[99_Archive/clippings/...-snapshot]]"   # cards only, set by capture
source_url: https://example.com
source_author: Name or site
published_at: 2026-12-01
captured_at: 2026-12-25
basis: full-text            # full-text | transcript | excerpt | abstract | post
aliases: []                 # other names this page answers to
ai_processed: true
---
```

Quote `"[[links]]"` in YAML. An entity link may point to a page that does not exist yet; it
still joins notes in the graph, and `review` suggests creating the page once three notes name it.

## Quotations the checker verifies

- A line `- 原文: "..."` or `- quote: "..."`
- A `> [!quote]` callout
- Text in quotation marks or 「」 that is long enough to be a quotation (8+ Chinese characters,
  or 4+ words)

A plain `>` block is treated as your summary, not a quotation. `...` inside a quotation may skip
text; the pieces must appear in order. Numbers in a summary may be converted between languages
(`3 million` and `300万`), not rounded or recalculated. Show a derived value with its inputs and
mark it `(inference)`; the checker will still list it, which is intended.

## Human correction requests

```markdown
> [!fix] The dose here is wrong, the paper says per day, not per week.
```

After `resolve-fix` the callout reads `[!done]` with the outcome under it.

## Proposals

`90_System/proposals/<id>-<page>.md` holds the reason, evidence warnings and a diff;
`.new.txt` beside it holds the full proposed text. Status: open, accepted or rejected.

## Settings: `vault-wiki.md`

At the vault root, written by `init`, changed only by the human. Missing keys take the default.
Misspelled keys and unsafe folders are refused.

```yaml
---
type: vaultwiki-settings
inbox: 00_Inbox
sources: 10_Sources
knowledge: 03_Knowledge
system: 90_System
snapshots: 99_Archive/clippings
my_folders: [01_Projects, 02_Areas]
ai_writes: [sources, knowledge]         # setting names or folders; sources is always included
my_headings: ["我的思考与反驳（人类专属区） / My thinking", 我的思考, My thinking, My notes]
reference_headings: [外部参考, References, See also, Sources]   # not fact-checked
---
```

`ai_writes` may not overlap the system or snapshot folders. A settings file that cannot be read
in full (a missing `---`, an indented or misspelled key, a list broken across lines) stops every
command, so that a typo never grants more than you meant. The first of `my_headings` is added to
new notes; underlined headings count too. Empty prompts that a vault template places under that
heading do not count as the human's words.
