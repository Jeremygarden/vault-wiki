---
type: system
---
# Agent rules

The AI maintains this wiki: it captures sources, triages them, updates pages, preserves disputes
and runs health checks. Human review is optional. Edit this file to override the skill for this
vault.

## Language
- Write in the language the human uses.
- Keep quotations in the source language.

## Ownership
| Folder | Owner | AI may |
|---|---|---|
| `00_Inbox` | human | read |
| `01_Projects`, `02_Areas` | human | read; propose |
| `03_Knowledge` | shared | write drafts; propose protected changes |
| `10_Sources` | AI | write draft cards |
| `99_Archive/clippings` | source record | add; never change |
| `90_System` | system/human rules | index, log, state, proposals |

`vault-wiki.md` sets the actual folder names, write folders and human-only headings.

## Non-negotiable rules
- AI output remains `status: draft`; only the human sets `verified`.
- Numbers, dates and quotations must occur in linked sources.
- Prefer updating a page; create at most one new page per source.
- Keep disputed or superseded claims with citations. Never erase history silently.
- Split pages over about 6000 characters.
- Never add a `[!fix]` callout or set a proposal's `decision`.

## Optional human touches
The human may write a thought, set `verified`, add `[!fix]`, or set `decision` to accept/reject.
None is required for routine maintenance.

## Scope
- Interested in:
- Not interested in:

## Git
- Pull before writing. Commit only this run's files.
- Push policy:
