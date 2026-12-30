import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

test('npm pack contains the executable, MCP server and complete skill, but no scratch files', () => {
  assert.ok(process.env.npm_execpath, 'run this check via npm test');
  const result = spawnSync(process.execPath, [process.env.npm_execpath, 'pack', '--dry-run', '--json', '--ignore-scripts'], {
    encoding: 'utf8', maxBuffer: 10 * 1024 * 1024,
  });
  assert.equal(result.status, 0, result.stderr);
  const [pack] = JSON.parse(result.stdout);
  const paths = pack.files.map((file) => file.path);
  for (const path of ['package.json', 'README.md', 'LICENSE', 'bin/vault-wiki.js', 'bin/python.mjs',
    'mcp/server.mjs', 'mcp/read_note.py', 'mcp/README.md', 'skills/vault-wiki/SKILL.md',
    'skills/vault-wiki/scripts/vaultwiki.py', 'skills/vault-wiki/scripts/vault.py',
    'skills/vault-wiki/scripts/evidence.py', 'skills/vault-wiki/references/workflows.md',
    'skills/vault-wiki/templates/source-card.md']) {
    assert.ok(paths.includes(path), `missing from pack: ${path}`);
  }
  assert.ok(paths.every((path) => /^(?:package\.json|README\.md|LICENSE|bin\/(?:vault-wiki\.js|python\.mjs)|mcp\/(?:server\.mjs|read_note\.py|README\.md)|skills\/vault-wiki\/(?:SKILL\.md|scripts\/[^/]+\.py|references\/[^/]+\.md|templates\/[^/]+\.md))$/.test(path)),
    `unexpected packaged files: ${paths.join(', ')}`);
});
