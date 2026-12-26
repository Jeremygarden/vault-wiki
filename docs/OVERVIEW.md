# vault-wiki: introduction and technical overview

## What it is

A skill that lets an AI agent keep a wiki inside your Obsidian vault. You give it sources. It
saves the original text, writes a card for it, and folds the ideas into topic pages. You read,
disagree, and decide what counts as yours.

Three rules shape it:

1. **AI writing is a draft** until you set `status: verified`.
2. **Your work is not overwritten.** Changes to a note you verified or edited arrive as a diff
   for you to accept or reject.
3. **Facts are traceable.** Numbers, dates and quotes are looked up in the saved original.

## Using it

| You say | You get |
|---|---|
| "set up my vault for the wiki" | questions about your folders, then settings, rules, templates |
| "add this to my wiki: <link>" | snapshot, source card, updated pages, all drafts |
| "what do I know about X?" | an answer with links, verified notes first |
| "review" | your correction requests, proposals, drafts waiting |
| "health check" | broken links, duplicates, orphans, unsupported values |
| "quiz me on X" | questions from verified pages only |

To correct something, write `> [!fix] what is wrong` in the note and say "review".

Before first use, list your topics in `vocabulary.md`. Install steps are in the
[README](../README.md#install).

It fits an existing vault: `vault-wiki.md` at the root names your folders, where the AI may write
and the headings that are yours. Defaults are used for anything you leave out.

## Technical overview

### Two halves

The agent does what needs judgement. A script does what must not depend on the agent's care.

| Part | Role |
|---|---|
| `SKILL.md`, `references/` | instructions the agent reads: workflows, formats, rules |
| `scripts/vaultwiki.py` | the command line tool: capture, write, propose, status, search, review, lint |
| `scripts/vault.py` | settings, frontmatter, links, file paths, record of what the agent wrote |
| `scripts/evidence.py` | the claim check |
| `templates/` | starting rule files and note layouts |

Python standard library only. No server, database or embeddings. State is plain files in the
vault.

Scripts and scheduled jobs call the same tool as the agent, so both are held to the same rules. See
[automation](../skills/vault-wiki/references/automation.md).

### Path of one source

```mermaid
flowchart LR
    S[source text] -->|capture| A[99_Archive/clippings<br/>snapshot]
    A --> C[10_Sources<br/>card, draft]
    C -->|put| K[03_Knowledge<br/>page, draft]
    K -->|you| V[verified]
    V -->|propose| P[90_System/proposals<br/>diff]
    P -->|apply, with your yes| V
```

- `capture` drops tracking parameters from the URL, refuses a source already captured, and
  defuses queries, templates and links inside web text.
- `put` validates frontmatter, topics and source links, writes the note, then checks its claims.
- `propose` writes a diff and leaves the note alone. `apply` refuses if the note has changed
  since the diff was made.

### How your notes are protected

The tool stores a SHA-256 hash of each note it writes, in `90_System/state/wiki-ledger.json`.
`put` refuses when:

- the note is outside the `ai_writes` folders (by default sources and knowledge)
- it is verified
- its hash differs, meaning you edited it
- the agent wrote it before and it is now gone, meaning you removed or moved it
- the draft adds text under **My thinking** (empty prompts from your own template are fine)

### Claim check

`check` compares values, not strings, so a Chinese summary of an English source can be checked:
`300万` matches `3 million`, `2026年3月5日` matches `March 5, 2026`. A card saying 40% where the
source says 30% is reported as:

```text
## Not found in the linked sources: re-read and fix, or drop the precise value (1)
- number: 40%
```

It **flags, it does not block**: the draft is still written and the command exits with code 1.
It also cannot tell whether a real value is attached to the right claim.

### Search

Word matching over titles, aliases, topics, entities and text. Chinese is matched by pairs of
characters. Verified and human notes are listed before drafts. There are no synonyms, so search
in both languages.

## Limits

- The protections apply to writes made through the tool. An agent with file access can still
  edit files directly, and it sets the `--user-approved` flag itself. Keep the vault in git and
  read the diffs.
- Tests run on Linux, macOS and Windows in CI.
- One writer at a time.
- It does not fetch pages or transcripts, or run on a schedule. Your agent does that.
