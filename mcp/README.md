# vault-wiki MCP (stdio)

Requires Node 18+ and Python 3.10+. Initialize once with
`npx --yes --allow-git=root github:Jeremygarden/vault-wiki --vault /path/to/vault init`;
confirm with the same command ending in `settings`. Until npm publication, run the server with
`npx --yes --allow-git=root github:Jeremygarden/vault-wiki mcp --vault /path/to/vault`.
`--allow-git=root` works on npm 11 and is required on npm 12. Alternatively set
`OBSIDIAN_VAULT_PATH` in the client's environment instead of passing `--vault`.

Claude Desktop: merge `mcpServers.vault-wiki` from the JSON below into
`claude_desktop_config.json`. Cursor: do the same in the project's `.cursor/mcp.json` (or use
this entire JSON object if creating the file). Restart the client and call `guide` and `settings`
to check the connection. For Claude Code MCP registration, use
`claude mcp add vault-wiki -- npx --yes --allow-git=root github:Jeremygarden/vault-wiki mcp --vault /path/to/vault`.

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

The stdio server was smoke-tested; client-specific configuration and Claude Code registration
were not tested here.

Tools: `guide`, `read_note`, `search`, `capture`, `put`, `propose`, `correct`, `resolve_fix`, `decide`, `check`, `health`, `review`, `lint`, `index`, `status`, `settings`, `retire`. `guide` includes the skill and reference documents; use it first. Responses carry `structuredContent.exitCode`, `stdout`, and `stderr`; exit 1 means findings, not a tool error. Draft and source content is passed as text, not file paths. Temporary input files are removed after each call.

Deliberately not exposed: `init`, `apply`, `reject`, `--again`, `--user-approved`, and `--raw`. Only a human may mark a note verified, write a `[!fix]` request, or decide a proposal. `decide` only processes decisions already entered by a human in Obsidian. The CLI remains available for human-authorized operations outside MCP.
