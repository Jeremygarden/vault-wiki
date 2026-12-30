# vault-wiki MCP (stdio)

Requires Node 18+ and Python 3.10+. Set `OBSIDIAN_VAULT_PATH` to your vault, or pass `--vault PATH`. Until npm publication, use a checkout path as the command below (`node /path/to/checkout/bin/vault-wiki.js mcp --vault /path/to/vault`); after publication, `npx vault-wiki mcp --vault /path/to/vault` works. A git install with npm 12 requires `NPM_CONFIG_ALLOW_GIT=all` (npm 11 allows git by default).

Claude Desktop: add the JSON block below to `claude_desktop_config.json` under `mcpServers`. Claude Code: `claude mcp add vault-wiki -- node /path/to/checkout/bin/vault-wiki.js mcp --vault /path/to/vault`. Cursor: add a local stdio server in Settings → MCP using the same command and args, or add the JSON block to your project's `.cursor/mcp.json`. For other clients:

```json
{
  "mcpServers": {
    "vault-wiki": {
      "command": "node",
      "args": ["/path/to/checkout/bin/vault-wiki.js", "mcp", "--vault", "/path/to/vault"]
    }
  }
}
```

Tools: `guide`, `read_note`, `search`, `capture`, `put`, `propose`, `correct`, `resolve_fix`, `decide`, `check`, `health`, `review`, `lint`, `index`, `status`, `settings`, `retire`. `guide` includes the skill and reference documents; use it first. Responses carry `structuredContent.exitCode`, `stdout`, and `stderr`; exit 1 means findings, not a tool error. Draft and source content is passed as text, not file paths. Temporary input files are removed after each call.

Deliberately not exposed: `init`, `apply`, `reject`, `--again`, `--user-approved`, and `--raw`. Only a human may mark a note verified, write a `[!fix]` request, or decide a proposal. `decide` only processes decisions already entered by a human in Obsidian. The CLI remains available for human-authorized operations outside MCP.
