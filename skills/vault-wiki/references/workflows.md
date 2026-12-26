# Workflows

`VW` stands for `python3 <skill>/scripts/vaultwiki.py --vault <vault>`. Write drafts to a
temporary folder outside the vault, then hand them to `VW put` or `VW propose`. Folder names here
are the defaults; `vault-wiki.md` in the vault decides.

## Ingest one source

1. Fetch the full text with the best tool available (web page, PDF, transcript, post). If you
   only get a teaser or abstract, continue only if the user wants it, and set `basis:` on the card.
2. Save the text to a temporary file and run
   `VW capture --url U --title T --text-file F [--author A] [--published YYYY-MM-DD]`.
   For pasted text or a local file, omit `--url`. "already captured" means read that note instead.
3. Read the whole snapshot. For a long one, read it in parts; do not summarize from the start alone.
4. Triage against the vault (`VW search` with the key entities and their synonyms) and state one:
   - New: an idea no page covers.
   - Update: adds to existing pages.
   - Disputed: contradicts a page. Keep both claims, each with its source and date.
   - Nothing new: the card stays, the wiki does not change.
5. Fill a copy of the card: summary of at most 3 plain sentences, key points, one `原文:` or
   `quote:` line with the source's own words under each point, 2-4 topics, entities, related.
   Leave `id`, `snapshot`, `content_sha` and `source_url` as they are.
6. `VW put 10_Sources/<card>.md --from <draft>`. Fix every finding it prints and `put` again.
7. Unless the triage was "nothing new", compile (below), then tell the user what matters here
   for them and what you would read next.

With several sources, capture and fill cards one at a time, then compile once across them.
Parallel workers may fetch, but only one may write.

## Compile into the wiki

A page holds one idea, entity, comparison or question. Create one when at least two sources
support it, or one source is mainly about it. A passing mention stays an entry in `entities`.

1. `VW search` for the subject, its aliases and the other language. Open the hits.
2. Decide per page: add to it, create a new one, or leave it alone. Search the whole wiki for
   claims the new source changes, not only the obvious page.
3. Start a new page from `90_System/templates/knowledge-page.md`. Name the file after the idea.
4. Write:
   - `sources:` links to every card or note used. No sources, no page.
   - After each claim, the card it came from: `([[card]])`.
   - Your own inference, marked `（推断）` or `(inference)`.
   - Superseded or disputed claims under 分歧与过时, never silently deleted.
   - What you could not settle under 待验证问题; these drive the next reading.
   - `[[links]]` to related pages, and link back from them where you may.
5. Over about 6000 characters, split into focused pages and leave a short overview linking them.
6. Save with `VW put`. If refused (verified or human-edited), write the full new version and run
   `VW propose <page> --from <draft> --reason "what changed and which source"`.

## Proposals

Show the user the diff in the proposal note. Only after a clear yes:
`VW apply <proposal> --user-approved`. On no: `VW reject <proposal> --reason "..."`.
`apply` keeps the page's status and the human section.

## Correction requests

`VW review` lists `> [!fix]` callouts with their line. For each, check the sources, then:

- Right: change the text with `put`, or for a verified or edited page `propose` then `apply`
  (the callout is the approval for that correction only).
- Partly right or wrong: explain with the source.

Close it with `VW resolve-fix <note> --line N --outcome accepted|partial|rejected --reason "..."`.
Do content changes first: they move line numbers, so run `review` again before closing.

## Query

1. `VW search` with several terms, synonyms and both languages. Add `--topic` to narrow.
2. Read the notes, follow one level of links, and open snapshots when a number or wording matters.
3. Answer with `[[links]]`. Lead with verified and human notes; label what rests on drafts.
4. Name the gaps. Anything from your own knowledge is labelled as not from the vault.

Write nothing unless asked. To keep an answer, compile it as a draft page whose `sources:` are
the notes used.

## Review with the user

Run `VW review`. Walk through fix requests, proposals, then drafts, flagged ones first. For each
draft give one line on what it claims and what to double-check. The user sets `verified` in
Obsidian. Drafts they delete stay deleted: do not capture or recreate them.

## Health check

1. `VW lint` for structure, `VW check --all` for claims.
2. Judge what code cannot: pages that contradict each other, claims a newer source replaced,
   verified pages that newer cards affect (propose), ideas many notes mention without a page,
   topics with no verified page, questions worth searching for.
3. Report findings and suggested next sources. Fix only what you may write.

## Quiz and draft

`VW search --topic T --status verified`. To quiz (Feynman test), ask one question at a time and
compare the answer with the pages. To draft, use only those notes, cite them, and mark every gap.
Save the draft with `put` only if `ai_writes` includes the folder (frontmatter: `type: project`,
`status: draft`, `sources:`); otherwise give it in the chat.
