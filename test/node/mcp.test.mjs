import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, symlinkSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import readline from 'node:readline';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const bin = join(root, 'bin/vault-wiki.js');
function fixture() {
  mkdirSync(join(root, '../tmp'), { recursive: true });
  const base = mkdtempSync(join(root, '../tmp/vw-mcp-'));
  const vault = join(base, 'demo');
  const home = join(base, 'home');
  const outside = join(base, 'outside');
  for (const dir of [vault, home, outside]) mkdirSync(dir);
  return { base, vault, home, outside };
}
function symlinkIfAllowed(source, target, type, t) {
  try { symlinkSync(source, target, type); return true; }
  catch (error) {
    if (!['EPERM', 'EACCES', 'ENOTSUP'].includes(error.code)) throw error;
    t.diagnostic('Symlink assertion unavailable on this host');
    return false;
  }
}
function session(vault, home, env = {}) {
  const child = spawn(process.execPath, [bin, 'mcp', '--vault', vault], {
    env: { ...process.env, HOME: home, USERPROFILE: home, HERMES_HOME: join(home, '.hermes'),
      TMPDIR: resolve(root, '../tmp'), TMP: resolve(root, '../tmp'), TEMP: resolve(root, '../tmp'), ...env }, stdio: 'pipe',
  });
  const pending = new Map();
  let id = 0;
  let stderr = '';
  child.stderr.on('data', (s) => { stderr += s; });
  readline.createInterface({ input: child.stdout }).on('line', (s) => {
    const row = JSON.parse(s);
    if (pending.has(row.id)) {
      pending.get(row.id)(row);
      pending.delete(row.id);
    }
  });
  function request(method, params = {}) {
    const next = ++id;
    return new Promise((done) => {
      pending.set(next, done);
      child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id: next, method, params }) + '\n');
    });
  }
  const notify = (method) => child.stdin.write(JSON.stringify({ jsonrpc: '2.0', method }) + '\n');
  const call = async (name, args = {}) => (await request('tools/call', { name, arguments: args }));
  return { child, request, notify, call, get stderr() { return stderr; } };
}
async function ready(s) {
  const init = await s.request('initialize', { protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: 'test', version: '1' } });
  assert.equal(init.result.protocolVersion, '2025-03-26');
  assert.match(init.result.instructions, /human-only/);
  s.notify('notifications/initialized');
  return (await s.request('tools/list')).result.tools;
}
const draft = '---\nid: example\ntitle: Example\ntype: source\nstatus: draft\n---\n\nSome text here.\n';

test('MCP lifecycle, protocol errors, schemas, results, temp cleanup and confinement', async (t) => {
  const { vault, home, outside } = fixture();
  const s = session(vault, home);
  t.after(() => s.child.kill());
  const tools = await ready(s);
  assert.deepEqual(tools.map((tool) => tool.name).sort(), ['guide', 'read_note', 'search', 'capture', 'put', 'propose', 'correct', 'resolve_fix', 'decide', 'check', 'health', 'review', 'lint', 'index', 'status', 'settings', 'retire'].sort());
  assert.ok(tools.every((tool) => tool.inputSchema.additionalProperties === false));
  assert.equal((await s.request('ping')).result.constructor, Object);
  assert.equal((await s.request('not/a/method')).error.code, -32601);
  assert.equal((await s.call('apply')).error.code, -32602);
  assert.equal((await s.call('search', { raw: true })).error.code, -32602);
  assert.match((await s.call('guide')).result.content[0].text, /# references\/workflows.md/);
  assert.equal((await s.call('settings')).result.structuredContent.exitCode, 0);
  assert.equal((await s.call('search', { terms: ['missing'] })).result.isError, false);
  const tempBefore = new Set(readdirSync(resolve(root, '../tmp')).filter((name) => name.startsWith('vault-wiki-mcp-')));
  const capture = (await s.call('capture', { title: 'Demo', text: 'A full demonstration source with original text. '.repeat(4) })).result;
  assert.deepEqual(readdirSync(resolve(root, '../tmp')).filter((name) => name.startsWith('vault-wiki-mcp-') && !tempBefore.has(name)), []);
  assert.equal(capture.structuredContent.exitCode, 0, JSON.stringify(capture));
  const card = JSON.parse(capture.structuredContent.stdout).card;
  const read = (await s.call('read_note', { path: card })).result;
  assert.match(read.content[0].text, /status: draft/);
  assert.equal((await s.call('put', { target: '../outside/exfil.md', content: draft })).result.structuredContent.exitCode, 3);
  assert.equal((await s.call('read_note', { path: '../outside/secret.md' })).result.structuredContent.exitCode, 3);
  writeFileSync(join(outside, 'secret.md'), 'secret');
  if (symlinkIfAllowed(join(outside, 'secret.md'), join(vault, 'alias.md'), 'file', t))
    assert.equal((await s.call('read_note', { path: 'alias.md' })).result.structuredContent.exitCode, 3);
  if (symlinkIfAllowed(outside, join(vault, '10_Sources/link'), 'dir', t))
    assert.equal((await s.call('put', { target: '10_Sources/link/escape.md', content: draft })).result.structuredContent.exitCode, 3);
  const isolated = fixture();
  const escaped = session(isolated.vault, isolated.home);
  t.after(() => escaped.child.kill());
  await ready(escaped);
  mkdirSync(join(isolated.vault, '99_Archive'));
  if (symlinkIfAllowed(outside, join(isolated.vault, '99_Archive/clippings'), 'dir', t)) {
    assert.equal((await escaped.call('capture', { title: 'Escape', text: 'Another full demonstration source with original text. '.repeat(4) })).result.structuredContent.exitCode, 3);
    assert.deepEqual(readdirSync(outside), ['secret.md']);
  }
  const note = join(vault, 'human.md');
  writeFileSync(note, '---\nid: x\ntitle: x\ntype: source\nstatus: draft\n---\n\nThe year 2049 is unverified.\n');
  const findings = (await s.call('check', { paths: ['human.md'] })).result;
  assert.equal(findings.structuredContent.exitCode, 1);
  assert.equal(findings.isError, false);
  assert.equal((await s.call('retire', { note: 'human.md' })).result.structuredContent.exitCode, 3);
  assert.equal((await s.call('put', { target: card, content: 'invalid' })).result.structuredContent.exitCode, 3);
  assert.match(readFileSync(join(vault, card), 'utf8'), /status: draft/);
});

test('MCP Python helpers preserve Unicode even under a non-UTF-8 code page', async (t) => {
  const { vault, home } = fixture();
  writeFileSync(join(vault, '汉字.md'), '你好，世界 🌍\n');
  const s = session(vault, home, { PYTHONIOENCODING: 'cp1252' });
  t.after(() => s.child.kill());
  await ready(s);
  const result = (await s.call('read_note', { path: '汉字.md' })).result;
  assert.equal(result.structuredContent.exitCode, 0, JSON.stringify(result));
  assert.equal(result.structuredContent.stdout, '你好，世界 🌍\n');
});

test('every string field treats reserved options as data, never CLI options', async (t) => {
  const { vault, home } = fixture();
  const s = session(vault, home);
  t.after(() => s.child.kill());
  const tools = await ready(s);
  const baseline = {
    search: { terms: [] }, capture: { title: 'Demo', text: 'Full fetched source text for testing. '.repeat(4) },
    put: { target: '10_Sources/draft.md', content: draft },
    propose: { target: 'missing.md', content: draft, reason: 'a reason' },
    correct: { note: 'missing.md', line: 1, edits: [{ old: 'old', new: 'new' }], outcome: 'accepted', reason: 'a reason' },
    resolve_fix: { note: 'missing.md', line: 1, outcome: 'accepted', reason: 'a reason' },
    check: { paths: [] }, status: { paths: ['missing.md'] }, retire: { note: 'missing.md' },
    read_note: { path: 'missing.md' },
  };
  for (const tool of tools) {
    const args = baseline[tool.name];
    if (!args) continue;
    for (const [key, prop] of Object.entries(tool.inputSchema.properties)) {
      const locations = prop.type === 'string' && !prop.enum ? [key] :
        prop.type === 'array' && prop.items.type === 'string' ? [key] :
          key === 'edits' ? ['edits.old', 'edits.new'] : [];
      for (const location of locations) for (const payload of ['--again', '--user-approved', '--raw', '--vault']) {
        const values = structuredClone(args);
        if (location.startsWith('edits.')) values.edits[0][location.slice(6)] = payload;
        else if (prop.type === 'array') values[key] = [payload];
        else values[key] = payload;
        const response = await s.call(tool.name, values);
        assert.ok(response.result, `${tool.name}.${location}: ${JSON.stringify(response)}`);
        assert.ok(!/unrecognized arguments|argument --.*expected one argument|usage: vaultwiki/i.test(response.result.structuredContent?.stderr || ''),
          `${tool.name}.${location}=${payload}: ${JSON.stringify(response.result)}`);
      }
    }
  }
});

test('JSON-RPC errors, version negotiation and notifications on raw stdio', () => {
  const { home, vault } = fixture();
  const requests = ['{bad json',
    JSON.stringify({ jsonrpc: '2.0', id: null, method: 'ping' }),
    JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: 'future', capabilities: {}, clientInfo: { name: 'test', version: '1' } } }),
    JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }),
    JSON.stringify({ jsonrpc: '2.0', id: 0, method: 'ping' }),
    JSON.stringify({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'status', arguments: { paths: [] } } })];
  const output = spawnSync(process.execPath, [bin, 'mcp', '--vault', vault], {
    input: requests.join('\n') + '\n', encoding: 'utf8',
    env: { ...process.env, HOME: home, TMPDIR: resolve(root, '../tmp') },
  });
  assert.equal(output.status, 0, output.stderr);
  const responses = output.stdout.trim().split('\n').map(JSON.parse);
  assert.equal(responses.length, 5); // the notification has no response
  assert.deepEqual(responses.map((row) => row.error?.code), [-32700, -32600, undefined, undefined, -32602]);
  assert.equal(responses[2].result.protocolVersion, '2025-11-25');
  assert.equal(responses[3].id, 0);
});

test('missing vault fails clearly without protocol noise', () => {
  const { home } = fixture();
  const result = spawnSync(process.execPath, [bin, 'mcp'], { encoding: 'utf8', env: { ...process.env, HOME: home, OBSIDIAN_VAULT_PATH: '' } });
  assert.equal(result.status, 2);
  assert.equal(result.stdout, '');
  assert.match(result.stderr, /No vault/);
});
