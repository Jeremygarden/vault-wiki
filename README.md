# vault-wiki

An agent skill that turns an Obsidian vault into a knowledge base your AI maintains and you
judge. The AI fetches, summarizes, links and keeps pages current. You set the standards, review
drafts and ask questions. Nothing the AI writes counts as yours until you mark it verified.

Inspired by [Andrej Karpathy's LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

New here? Read the [introduction and technical overview](docs/OVERVIEW.md).

## The idea

Asking an AI questions over a pile of documents makes it rediscover the same things every time.
Here it reads each source once and *compiles* it: a card for the source, then updates to the
pages about the ideas in it, with links, disagreements and open questions. The knowledge
accumulates in plain Markdown that you can read without any AI.

The risk is that, months later, you cannot tell your own thinking from a model's guess or a web
page's claim. So the vault keeps them apart:

```mermaid
flowchart LR
    A[link, file, transcript] -->|capture| B[snapshot<br/>never changes]
    B --> C[source card<br/>draft]
    C -->|compile| D[knowledge page<br/>draft]
    D -->|you read it| E[verified]
    E -->|new evidence| F[proposal with diff]
    F -->|you approve| E
```

## Vault layout

Folders say who owns a note; frontmatter and links say what it is about. These are the defaults:

| Folder | Holds | AI may |
|---|---|---|
| `00_Inbox` | quick notes, voice drafts, links to read | read |
| `01_Projects` | current work with a deadline | read, propose |
| `02_Areas` | long-term responsibilities | read, propose |
| `03_Knowledge` | one idea per page, compiled from sources | write drafts, propose |
| `10_Sources` | one card per source, with quotes | write drafts |
| `99_Archive/clippings` | original text of each source | add |
| `90_System` | your rules, topic list, index, log, proposals | index, log, proposals |

Your vault can look different. `vault-wiki.md` at its root names each folder, lists where the AI
may write, and the headings only you write under. You edit it; the AI cannot through the tool.

Rule files you edit:

- `90_System/agent-rules.md`: how *your* vault works. It overrides the skill.
- `90_System/vocabulary.md`: the only topic words allowed. Keeps `sleep`, `Sleep` and
  `sleeping` from becoming three topics.

## Install

Needs Python 3.10 or newer. No packages.

**Hermes Agent**

```bash
hermes skills install Jeremygarden/vault-wiki/skills/vault-wiki --category note-taking
hermes config set skills.config.vault_wiki.path /path/to/your/vault
```

Hermes may warn that this key is not recognized. It is a skill setting and is saved anyway.

**Claude Code, Codex and other agents**

```bash
npx skills add Jeremygarden/vault-wiki
```

Or copy `skills/vault-wiki/` into the agent's skills folder. Open the agent inside your vault, or
set `OBSIDIAN_VAULT_PATH`.

## First use

1. Put the vault under git if it is not already. It is your undo button.
2. Tell the agent: *"set up my vault for the wiki"*. It looks at your folders, asks how to use
   them, and runs `init`, which creates only what is missing and never overwrites a file.
3. Fill in `vocabulary.md` (15 to 20 topics) and the scope in `agent-rules.md`.
4. Give it one source: *"add this to my wiki: https://..."*. Read the result and correct the
   rules until you like it.

An existing vault with its own names:

```bash
vaultwiki.py init --set knowledge=Notes --set my_folders=Projects,Journal
```

Your notes stay where they are. `lint` treats problems in them as warnings, not errors.

## Everyday use

| You say | What happens |
|---|---|
| "Add this link / PDF / video to my wiki" | full text saved, card written, related pages updated |
| "What do I know about creatine?" | answer with links, verified notes first, gaps named; nothing written |
| "Save that answer" | a new draft page citing the notes used |
| "Review" | your correction requests, open proposals, drafts to read, flagged claims |
| "Health check" | broken links, duplicates, orphans, contradictions, stale claims, what to read next |
| "Quiz me on sleep" | questions built from verified pages only (the Feynman test) |

### Reviewing

Read a draft. Write your own view under **My thinking / 我的思考与反驳**. Change
`status: draft` to `status: verified`. Delete what you do not want: it stays deleted.

### Correcting

Write this anywhere in a note and say "review":

```markdown
> [!fix] The dose is per day, not per week.
```

The agent checks the source, fixes it (or explains why not) and leaves
`[!done]` with the outcome.

## Scripts and scheduled jobs

A collector or cron job uses the same commands as the agent (`capture`, `put`, `retire`,
`status`), so it gets the same protections. See
[automation](skills/vault-wiki/references/automation.md). The skill ships no collector or
scheduler of its own.

## What protects your notes

The agent writes notes through one tool, `vaultwiki.py`, which refuses rather than trusts.

| Rule | Enforced by the tool |
|---|---|
| Never overwrite a verified note | `put` refuses; only a proposal is possible |
| Never overwrite a note you wrote or edited | `put` compares a hash of what the agent last wrote |
| Never write in your "My thinking" section | refused on `put` and `propose`; kept on `apply` |
| Write only where you allow | `put` accepts only the `ai_writes` folders; settings cannot be proposed |
| Never set `verified` | `put` accepts only `draft`; `propose` ignores status |
| Deleted drafts stay deleted | `capture` and `put` refuse to recreate them |
| Change a protected note only with your yes | `apply` needs `--user-approved` and an unchanged target |
| Web text is data | snapshots have queries, templates and links disarmed |
| Topics come from your list | unknown topics are refused |

These hold when the agent uses the tool, as the skill instructs. An agent with file access can
still edit files directly, and `--user-approved` is a flag the agent sets. Git history is the
backstop: read the diffs.

## Claim checking

`check` looks for every number, date and quotation of an AI note in the linked original text.
It works across languages: `300万` matches `3 million`, `百分之三十` matches `30%`,
`2026年3月5日` matches `March 5, 2026`.

It catches invented figures, rounded or altered numbers, wrong dates and misquotations. It
**cannot** tell whether a value is attached to the right claim. In a test run, a planted
"under 7 hours" (the study said 8) passed, because the source also mentioned "grades 7 to 12".
Bare single digits without a unit are not checked. Treat a clean result as "nothing obviously
invented", not as "true", and read the source before acting on health, money or legal claims.

A flagged item is a suspect, not a verdict: values the AI calculated will show up.

## Commands

Run as `python3 skills/vault-wiki/scripts/vaultwiki.py --vault <vault> <command>`
(`py` on Windows). The agent does this for you.

| Command | Does |
|---|---|
| `init [--set K=V]` | create missing folders, settings and rule files |
| `capture --title T --text-file F [--url U]` | save a snapshot and an empty draft card; refuses duplicates |
| `put NOTE --from DRAFT` | write a draft note, then check its claims |
| `propose NOTE --from DRAFT --reason R` | diff for a note that may not be overwritten |
| `apply PROPOSAL --user-approved` / `reject PROPOSAL --reason R` | your decision |
| `resolve-fix NOTE --line N --outcome O --reason R` | close a `[!fix]` request |
| `settings` | JSON: the folder names this vault uses |
| `status NOTE ...` | JSON: may the AI overwrite it, and what cites it |
| `retire NOTE` | archive an unread, uncited draft in place |
| `search TERMS [--topic T] [--status S]` | verified and human notes first |
| `check [NOTE ...] [--all]` | claims against sources |
| `review` | everything waiting for a decision |
| `lint` | links, frontmatter, topics, duplicates, spellings, orphans, long pages |
| `index` | regenerate `90_System/wiki-index.md` |

Exit codes: `0` fine, `1` findings, `2` usage or file error, `3` refused.

## In Obsidian

With the Dataview plugin, this lists what is waiting for you:

````markdown
```dataview
TABLE WITHOUT ID file.link AS Note, type, captured_at
FROM "10_Sources" OR "03_Knowledge"
WHERE status = "draft"
SORT captured_at DESC
```
````

To sync a vault between your computer and a server where the agent runs, a private git
repository with the Obsidian Git plugin works well. Add `* text=auto eol=lf` to
`.gitattributes` if one side is Windows.

## Not included, on purpose

No database, embeddings, web app, collector or scheduler. Markdown, links and a generated index are enough
for hundreds of pages, and scheduling belongs to your agent. Fetching pages, PDFs and video
transcripts is left to the agent's own tools.

## Limits

- Tests run on Linux, macOS and Windows in CI. It has had little use with Obsidian on Windows.
- One writer at a time. Parallel agents may fetch, not write.
- A source over 900 KB must be split into parts before capture.
- The frontmatter reader handles scalars and lists. Nested keys are preserved by proposals but
  not read.
- Search matches words, and pairs of characters for Chinese. There are no synonyms or
  embeddings: give both languages.

## Development

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
