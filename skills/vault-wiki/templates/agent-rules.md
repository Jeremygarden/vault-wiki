---
type: system
---
# Agent rules

The schema of this vault: what any AI working in it must follow. Edit it as you learn what works.
These rules override the skill.

## Language
- Write notes in: the language the human writes in.
- Keep quotations in the source's original language.

## Who writes where
| Folder | Owner | AI may |
|---|---|---|
| `00_Inbox` | human | read |
| `01_Projects`, `02_Areas` | human | read; propose changes |
| `03_Knowledge` | shared | write drafts; propose changes to verified or edited pages |
| `10_Sources` | AI | write drafts |
| `99_Archive/clippings` | AI | add snapshots, never change them |
| `90_System` | human sets rules | index, log, proposals, state |

What the tool enforces (folders the AI may write to, your own headings) is set in `vault-wiki.md`.

## Review
- AI notes are `status: draft`. Only the human sets `verified`.
- To ask for a correction, write `> [!fix] what is wrong` anywhere in a note.

## Git
- Pull with rebase before working. Commit only what you wrote, as vault-agent.
- Push: ask the human.

## Scope
- Interested in:
- Not interested in:
