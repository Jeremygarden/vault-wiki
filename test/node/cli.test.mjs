import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, mkdirSync, readFileSync, symlinkSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const bin = join(root, 'bin/vault-wiki.js');
const scratch = process.env.VW_TEST_TMP || resolve(root, '../tmp');
function fixture() {
  mkdirSync(scratch, { recursive: true });
  const base = mkdtempSync(join(scratch, 'vw-node-'));
  const home = join(base, 'home');
  const vault = join(base, 'demo');
  mkdirSync(home);
  mkdirSync(vault);
  return { base, home, vault };
}
function cli(args, home, env = {}) {
  return spawnSync(process.execPath, [bin, ...args], {
    encoding: 'utf8', env: { ...process.env, HOME: home, USERPROFILE: home, HERMES_HOME: join(home, '.hermes'), ...env }, cwd: home,
  });
}

test('help, version, interpreter fallback, passthrough and exact core exit codes', () => {
  const { home, vault } = fixture();
  assert.match(cli(['--help'], home).stdout, /install/);
  assert.equal(cli(['--version'], home).stdout.trim(), '2.0.0');
  assert.equal(cli(['--vault', vault, 'search'], home, { VAULT_WIKI_PYTHON: '/missing/python' }).status, 0);
  const note = join(vault, 'note.md');
  writeFileSync(note, '---\nid: example\ntitle: example\ntype: source\nstatus: draft\n---\n\nThe year 2049 is unverified.\n');
  const findings = cli(['--vault', vault, 'check', 'note.md'], home);
  assert.equal(findings.status, 1, findings.stderr + findings.stdout);
  assert.match(findings.stdout, /findings/);
  assert.equal(cli(['--vault', vault, 'not-a-command'], home).status, 2);
  const refusal = cli(['--vault', vault, 'retire', 'note.md'], home);
  assert.equal(refusal.status, 3, refusal.stderr);
  assert.match(refusal.stderr, /REFUSED/);
});

test('force refuses a lookalike skill with unrelated files', () => {
  const { base, home } = fixture();
  const target = join(base, '.agents', 'skills', 'vault-wiki');
  mkdirSync(target, { recursive: true });
  writeFileSync(join(target, 'SKILL.md'), '---\nname: vault-wiki\n---\n');
  writeFileSync(join(target, 'personal.md'), 'keep this');
  const result = cli(['install', '--dir', base, '--force'], home);
  assert.equal(result.status, 2, result.stdout + result.stderr);
  assert.equal(readFileSync(join(target, 'personal.md'), 'utf8'), 'keep this');
});

test('force upgrades a skill that has been used (Python caches, .DS_Store)', () => {
  const { base, home } = fixture();
  const target = join(base, '.agents', 'skills', 'vault-wiki');
  assert.equal(cli(['install', '--dir', base], home).status, 0);
  mkdirSync(join(target, 'scripts', '__pycache__'));
  writeFileSync(join(target, 'scripts', '__pycache__', 'vault.cpython-312.pyc'), 'cache');
  writeFileSync(join(target, '.DS_Store'), '');
  const result = cli(['install', '--dir', base, '--force'], home);
  assert.equal(result.status, 0, result.stderr);
});

test('install locations, no overwrite without force, identity check, symlink refusal', (t) => {
  const { base, home } = fixture();
  for (const [agent, folder] of Object.entries({ claude: '.claude', codex: '.agents', cursor: '.cursor', agents: '.agents' })) {
    const project = join(base, `project-${agent}`);
    const target = join(project, folder, 'skills', 'vault-wiki');
    assert.equal(cli(['install', '--agent', agent, '--dir', project], home).status, 0);
    assert.match(readFileSync(join(target, 'SKILL.md'), 'utf8'), /^---\r?\nname: vault-wiki/m);
    assert.ok(existsSync(join(target, 'scripts/vaultwiki.py')));
    assert.equal(cli(['install', '--agent', agent, '--dir', project], home).status, 2);
    writeFileSync(join(target, 'SKILL.md'), '---\nname: something-else\n---\n');
    assert.equal(cli(['install', '--agent', agent, '--dir', project, '--force'], home).status, 2);
    assert.equal(readFileSync(join(target, 'SKILL.md'), 'utf8'), '---\nname: something-else\n---\n');
    writeFileSync(join(target, 'SKILL.md'), '---\nname: vault-wiki\n---\n');
    assert.equal(cli(['install', '--agent', agent, '--dir', project, '--force'], home).status, 0);
  }
  const real = join(base, 'untouched');
  mkdirSync(real);
  const link = join(base, 'link');
  try { symlinkSync(real, link, 'dir'); }
  catch (error) {
    if (['EPERM', 'EACCES', 'ENOTSUP'].includes(error.code)) {
      t.diagnostic('Symlink assertion unavailable on this host');
      return;
    }
    throw error;
  }
  const result = cli(['install', '--dir', link, '--force'], home);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /symlink/);
  assert.ok(!existsSync(join(real, '.agents')));
});
