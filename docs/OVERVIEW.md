# vault-wiki 2.0 overview

## Purpose

vault-wiki lets an AI maintain a cumulative knowledge base in an existing Obsidian vault. Each
source is saved once, summarized into a card and folded into durable pages. The AI also finds
stale pages, disputes, duplicates, missing pages and broken links. Humans may review, but routine
maintenance does not wait for them.

The design follows three boundaries:

1. AI writing is always `status: draft`; only a human establishes `verified`.
2. Human or verified text is not overwritten. Broad changes become proposals.
3. Dates, numbers and quotations must occur in saved source material.

The project is inspired by Andrej Karpathy's LLM Wiki.

## Source flow

A source becomes an immutable snapshot and one source card. The agent searches before compiling
and triages it as New, Update, Disputed or Nothing new. It prefers an existing page and creates at
most one new page for a source. Disputed evidence is added to a visible disagreements section with
citations instead of replacing the earlier record.

Knowledge pages cite their cards, identify inferences and split when they grow beyond roughly
6000 characters. A generated index gives the vault a compact catalog and adds `⚠` to contested
pages.

## Optional human input

The wiki works as a draft knowledge system without manual queues. Four optional actions give a
human precise control:

- write under the protected My thinking heading;
- set a page to `verified`;
- add `[!fix]` to request a narrow correction;
- set a proposal's `decision` to accept or reject.

The CLI refuses agents that try to perform those actions. A source-checked `correct` command can
change only unprotected text in response to a human callout. `decide` acts only on proposal
properties already set in Obsidian and leaves stale proposals open.

## Components

| Component | Responsibility |
|---|---|
| `SKILL.md` and `references/` | agent policy and workflows |
| `vaultwiki.py` | capture, write, propose, correct, decide, search, health, lint, index |
| `vault.py` | paths, settings, Markdown/frontmatter, links, ownership ledger |
| `evidence.py` | source traversal and value/quotation checks |
| `templates/` | safe starting rules, cards and pages |

Everything is plain files and Python's standard library. There is no server, vector database or
required Obsidian plugin.

## Ownership ledger

The tool stores the normalized hash of each file it writes. `put` is allowed only when the target
is in an approved folder, is still a draft, and has the recorded hash. A mismatch means a human or
another process touched it, so the change must become a proposal. Line-ending changes alone do
not transfer ownership.

A proposal stores the candidate separately and the target's base hash. Its `decision` starts empty.
`decide` accepts English or Chinese yes/no values, but applies an acceptance only while the base
hash still matches. Proposal application preserves the target's status, human section and line
ending style.

## Corrections

`health` reports every open `[!fix]` with the same body line used by `review`, plus whether the file
has human edits. `correct` requires that callout, a human-owned file and exact old/new replacements.
It blocks frontmatter, protected headings and callouts, rejects repeated or overlapping targets,
and checks newly introduced values and quotations against the source chain before writing. The
write and `[!done]` outcome happen together; CRLF is preserved.

## Health and repair

`health` is read-only and always emits one JSON object. It reports:

- non-empty disagreement sections;
- pages with newer uncited cards sharing an entity, or old newest sources;
- duplicate entity spellings and near-same page titles (including CJK);
- entities named by at least three notes without a page;
- orphan and draft-source-only pages;
- correction requests and open proposal decisions.

`lint --fix` is intentionally narrow. It repairs a broken wikilink only inside an untouched agent
file, only if normalization (case, `.md`, timestamp prefix and separators) finds exactly one note.
Anything ambiguous or human-touched remains an error for inspection.

## Queries and automation

Queries retrieve notes and answer with wiki links; they do not write. The agent can offer to save
a durable answer as a cited draft. Scheduled collectors use the same CLI and safety checks. A
maintenance run normally calls `decide`, `health`, `lint --fix`, `check --all` and `index`, with one
writer at a time and no commit when nothing changed.
