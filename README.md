# vault-wiki

A standard-library Python skill for an Obsidian wiki maintained by an AI agent. Give it sources;
it saves originals, writes source cards, updates durable knowledge pages, links related ideas and
keeps the graph healthy. Human review is useful but optional. AI writing remains a draft until a
human marks it verified.

Inspired by [Andrej Karpathy's LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).
See the [technical overview](docs/OVERVIEW.md).

## How it works

```mermaid
flowchart LR
    A[source] --> B[immutable snapshot]
    B --> C[source card: draft]
    C --> D{New / Update / Disputed / Nothing new}
    D --> E[knowledge page: draft]
    E --> F[health and index]
    E -->|protected target| P[proposal]
    P -->|human sets decision| E
```

The AI does the routine work. A human can optionally do four things in Obsidian:

1. write a thought in the protected My thinking section;
2. set `status: verified`;
3. add a `[!fix]` correction request;
4. set a proposal's `decision` to `accept` or `reject`.

No one must clear an inbox or approve each update for the wiki to continue accumulating useful,
traceable draft knowledge.

## Safety model

- Agents create `status: draft`; `verified` is human-only.
- `put` overwrites only a draft whose hash still matches what the tool wrote.
- Verified or human-edited notes change through proposals, except the narrow source-checked
  `correct` path requested by a human `[!fix]` callout.
- `put` and `propose` cannot inject `[!fix]` requests.
- Human sections survive proposals and cannot be written by `put`.
- Numbers, dates and quotations are compared with saved source text.
- Snapshots are immutable, deleted drafts stay deleted, and paths stay inside the vault.
- Proposal acceptance is refused when the target changed after the diff was created.

Keep the vault in version control: these controls apply when an agent follows the skill and uses
the CLI, while git remains the recovery layer for any process with direct file access.

## Defaults

| Folder | Purpose |
|---|---|
| `00_Inbox` | human notes and links; read only |
| `01_Projects`, `02_Areas` | human work; propose only |
| `03_Knowledge` | maintained topic/entity pages |
| `10_Sources` | one draft card per source |
| `99_Archive/clippings` | immutable source text |
| `90_System` | rules, vocabulary, state, proposals, index and log |

`vault-wiki.md` can rename every folder, define extra AI-write folders and protect custom human
headings. Existing notes are not moved or migrated.

## Install

Python 3.10+; no packages.

**Hermes Agent**

```bash
hermes skills install Jeremygarden/vault-wiki/skills/vault-wiki --category note-taking
hermes config set skills.config.vault_wiki.path /path/to/your/vault
```

**Other skill-compatible agents**

```bash
npx skills add Jeremygarden/vault-wiki
```

Or copy `skills/vault-wiki/` into the agent's skill directory and set `OBSIDIAN_VAULT_PATH`.

## First use

Ask the agent to set up the vault. It inspects the existing layout, confirms ownership, then runs
`init`, which creates only missing settings, folders, rules and templates. Add a small controlled
topic list to `vocabulary.md`, then ingest one source and inspect the git diff.

For custom folders:

```bash
python3 skills/vault-wiki/scripts/vaultwiki.py --vault /vault init \
  --set knowledge=Notes --set my_folders=Projects,Journal
```

## Daily behavior

For each source the agent searches first and chooses New, Update, Disputed or Nothing new. It
prefers updating a page and creates at most one new page per source. Disputes stay visible with
both claims and citations. Pages over about 6000 characters are split into focused linked pages.

A query searches the wiki, answers with `[[links]]`, labels draft support and writes nothing. The
agent may offer to save a durable answer as a cited draft.

`health` reports contested and stale pages, entity/page duplicates, missing pages, orphans,
draft-only pages, correction requests and open proposals. `lint --fix` conservatively repairs a
broken link only in an untouched agent note and only when one normalized target matches. The
index marks contested pages with `⚠`.

## Commands

Run `python3 skills/vault-wiki/scripts/vaultwiki.py --vault VAULT COMMAND` (`py` on Windows).

| Command | Purpose |
|---|---|
| `init [--set K=V]` | create missing safe defaults |
| `capture ...` | save immutable source text and an empty draft card |
| `put NOTE --from DRAFT` | write or update an untouched AI draft |
| `propose NOTE --from DRAFT --reason TEXT` | create a diff with empty `decision` |
| `decide` | apply/reject decisions set in Obsidian; JSON result |
| `apply` / `reject` | compatible explicit-chat proposal path |
| `correct NOTE --line N --edits FILE ...` | apply evidence-checked human-requested edits |
| `resolve-fix ...` | close a rejected correction request |
| `search TERMS` | retrieve notes, trusted material first |
| `check [NOTE...] [--all]` | compare values and quotations with originals |
| `health [--stale-days N]` | read-only JSON maintenance report |
| `review` | human-readable pending work |
| `lint [--fix]` | graph and schema checks; optional conservative repair |
| `index` | regenerate the wiki catalog |
| `settings` / `status` | JSON interfaces for automation |
| `retire NOTE` | archive an untouched uncited draft in place |

Exit codes: `0` success, `1` findings remain, `2` usage/I/O error, `3` safety refusal.

## Claim checking limits

The checker compares values across formats and languages (`3 million` with `300万`, for example)
and catches many invented figures, dates and quotations. It cannot prove that a value supports the
sentence where it appears. Read original sources before acting on medical, legal, financial or
other high-stakes claims.

## Automation

Collectors use the same commands and protections. A typical maintenance tail is `decide`,
`health`, `lint --fix`, `check --all`, `index`. Use one writer, synchronize before writing, and do
not create a commit for a no-op run. See
[automation.md](skills/vault-wiki/references/automation.md).

## Development

```bash
python3 -m unittest discover -s tests -v
```

CI covers Python 3.10 and 3.13 on Linux, macOS and Windows. The project is MIT licensed.
