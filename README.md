# vault-wiki

A standard-library Python skill for an Obsidian wiki maintained by an AI agent. Give it sources;
it saves originals, writes source cards, updates durable knowledge pages, links related ideas and
keeps the graph healthy. Human review is useful but optional. AI writing remains a draft until a
human marks it verified.

Inspired by [Andrej Karpathy's LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).
See the [website](https://jeremygarden.github.io/vault-wiki/),
[repository](https://github.com/Jeremygarden/vault-wiki) and
[technical overview](docs/OVERVIEW.md).

## Quick start

Python 3.10+ (standard library); Node 18+ for the npx CLI and MCP. The npm package is **not yet
published**. Inspect your vault and confirm folder ownership first; then, **once per vault**,
run `init` (creates missing settings, folders and templates without migrating existing notes):

```bash
npx --yes --allow-git=root github:Jeremygarden/vault-wiki --vault /path/to/vault init
npx --yes --allow-git=root github:Jeremygarden/vault-wiki --vault /path/to/vault settings
```

Replace `/path/to/vault` with your Obsidian vault. The `settings` JSON confirms the CLI sees it;
use `--vault /path/to/vault` before any core command, or set `OBSIDIAN_VAULT_PATH` in the
launching environment. The `--allow-git=root` option is needed by npm 12 for GitHub installs and
also works on npm 11. To verify the package itself:

```bash
npx --yes --allow-git=root github:Jeremygarden/vault-wiki --version
```

Expect `2.0.0`.

**MCP (Claude Desktop, Cursor or other stdio client).** Merge `mcpServers.vault-wiki`
from this example into Claude Desktop's `claude_desktop_config.json` or the project's
`.cursor/mcp.json` (or use the whole object if the file is new). Run the one-time `init` above
**before** starting the client:

```json
{
  "mcpServers": {
    "vault-wiki": {
      "command": "npx",
      "args": ["--yes", "--allow-git=root", "github:Jeremygarden/vault-wiki", "mcp", "--vault", "/path/to/vault"]
    }
  }
}
```

Restart the client; check that `vault-wiki` exposes `guide` and `settings`, then call `settings`.
See [MCP setup and safety](mcp/README.md). The server does not expose `init`.

**Claude Code plugin.** In Claude Code, run `/plugin marketplace add Jeremygarden/vault-wiki`,
then `/plugin install vault-wiki@vault-wiki`. Set `OBSIDIAN_VAULT_PATH` in the shell that launches
Claude Code (or give the vault path to the skill); run the one-time `init` above, restart Claude
Code, then check the plugin is enabled and ask the skill to run `settings`. Plugin installation
and Claude Code integration have not been tested here.

**Hermes Agent.** Install to Hermes's skills directory and configure its vault path (see the
[Hermes skill docs](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)):

```bash
hermes skills install Jeremygarden/vault-wiki/skills/vault-wiki --category note-taking
hermes config set skills.config.vault_wiki.path /path/to/vault
hermes skills list
```

Run the one-time `init` above; `skills list` should show `vault-wiki`, then ask Hermes to run
`settings` for that vault. Installation and config readback worked in a throwaway home, but Hermes
warned that the config key is unrecognized; runtime skill loading and config injection have not
been verified. If the skill cannot see the path, set `OBSIDIAN_VAULT_PATH` in Hermes's launching
environment.

**Other skill-compatible agents.** From the intended project directory, for example with Claude
Code, run:

```bash
npx --yes skills add Jeremygarden/vault-wiki --agent claude-code --copy --yes
```

This copies into `.claude/skills/vault-wiki/`. Set `OBSIDIAN_VAULT_PATH` in the agent's launching
environment (or give it the vault path), run the one-time `init` above, and verify
`.claude/skills/vault-wiki/SKILL.md` exists and the agent can run `settings`. Alternatively use
`npx --yes --allow-git=root github:Jeremygarden/vault-wiki install --agent agents --dir .`
for a project-local `.agents/skills/vault-wiki/` copy. The skill needs the same Python version.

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

## First use

After setup, add a small controlled topic list to `vocabulary.md`, then ingest one source and
inspect the git diff. For custom folders, pass `--set` on the **first** `init` (before
`vault-wiki.md` exists):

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

CI covers Python 3.10 and 3.13 on Linux, macOS and Windows. Packaging CI also runs
`npm test` on Node 18 and 22 across those systems and checks `npm pack` contents. The project
is MIT licensed.

## Publishing to npm

Maintainer only: after reviewing the package, run `npm login` and `npm publish` from the repo
root. Do not publish from a test vault. After publication, `npx vault-wiki --version` (and
`npx vault-wiki --vault /path/to/vault init`) works without GitHub or `--allow-git=root` flags.
Publication has not been performed.
