#!/usr/bin/env node
import { spawn } from 'node:child_process';
import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, parse, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { findPython } from './python.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
const skill = join(root, 'skills', 'vault-wiki');

function usage() {
  console.log(`vault-wiki ${pkg.version}
Usage: vault-wiki install [--agent claude|codex|cursor|agents] [--dir PATH] [--force]
       vault-wiki mcp [--vault PATH]
       vault-wiki --vault PATH <core command> [args]
       vault-wiki --help | --version

Set OBSIDIAN_VAULT_PATH to the Obsidian vault folder (or pass --vault).`);
}

function assertNoSymlink(path) {
  const full = resolve(path);
  let part = parse(full).root;
  for (const component of full.slice(part.length).split(/[\\/]/).filter(Boolean)) {
    part = join(part, component);
    if (existsSync(part) || isLink(part)) {
      if (lstatSync(part).isSymbolicLink()) throw new Error(`Refusing symlink target: ${part}`);
    }
  }
}

function isLink(path) {
  try { return lstatSync(path).isSymbolicLink(); } catch (error) {
    if (error.code === 'ENOENT') return false;
    throw error;
  }
}

function copySkill(from, to) {
  for (const entry of readdirSync(from, { withFileTypes: true })) {
    if (entry.name === '__pycache__' || entry.name.endsWith('.pyc')) continue;
    if (entry.isSymbolicLink()) throw new Error(`Refusing source symlink: ${entry.name}`);
    const src = join(from, entry.name);
    const dest = join(to, entry.name);
    if (entry.isDirectory()) {
      mkdirSync(dest);
      copySkill(src, dest);
    } else if (entry.isFile()) {
      cpSync(src, dest);
    }
  }
}

function isOurSkill(folder) {
  const marker = join(folder, 'SKILL.md');
  if (isLink(marker) || !existsSync(marker) || !lstatSync(marker).isFile()) return false;
  const text = readFileSync(marker, 'utf8');
  if (/^---\s*\r?\n([\s\S]*?)\r?\n---/.exec(text)?.[1]
    .split(/\r?\n/).some((line) => /^name:\s*vault-wiki\s*$/.test(line)) !== true) return false;
  // --force replaces only a recognisable skill, never user files tucked inside it.
  if (!existsSync(join(folder, 'scripts', 'vaultwiki.py'))) return false;
  function knownEntries(installed, bundled) {
    const allowed = new Map(readdirSync(bundled, { withFileTypes: true })
      .filter((entry) => entry.name !== '__pycache__' && !entry.name.endsWith('.pyc'))
      .map((entry) => [entry.name, entry]));
    return readdirSync(installed, { withFileTypes: true }).every((entry) => {
      // Running the skill leaves Python caches behind, and Finder adds .DS_Store; neither is user work.
      if (entry.isFile() && entry.name === '.DS_Store') return true;
      if (entry.isDirectory() && entry.name === '__pycache__') {
        return readdirSync(join(installed, entry.name)).every((name) => name.endsWith('.pyc'));
      }
      const original = allowed.get(entry.name);
      if (!original || entry.isSymbolicLink()) return false;
      if (entry.isDirectory()) return original.isDirectory() && knownEntries(join(installed, entry.name), join(bundled, entry.name));
      return entry.isFile() && original.isFile();
    });
  }
  return knownEntries(folder, skill);
}

function install(args) {
  let agent = 'agents';
  let base;
  let force = false;
  for (let i = 0; i < args.length; i++) {
    const item = args[i];
    if (item === '--agent' || item === '--dir') {
      if (!args[i + 1] || args[i + 1].startsWith('--')) throw new Error(`${item} requires a value`);
      if (item === '--agent') agent = args[++i];
      else base = resolve(args[++i]);
    } else if (item === '--force') force = true;
    else throw new Error(`Unknown install option: ${item}`);
  }
  const folders = { claude: '.claude', codex: '.agents', cursor: '.cursor', agents: '.agents' };
  if (!(agent in folders)) throw new Error(`Unknown agent: ${agent}. Choose claude, codex, cursor or agents.`);
  const target = base
    ? join(base, folders[agent], 'skills', 'vault-wiki')
    : join(homedir(), folders[agent], 'skills', 'vault-wiki');
  assertNoSymlink(target);
  if (existsSync(target)) {
    if (!force) throw new Error(`${target} exists; use --force only to replace a vault-wiki skill`);
    if (!lstatSync(target).isDirectory() || !isOurSkill(target)) {
      throw new Error(`Refusing to replace ${target}: it is not a vault-wiki skill, or it holds files this package did not install. Move them or remove the folder yourself.`);
    }
  }
  const parent = dirname(target);
  // Create only after all safety checks; staging on the same filesystem allows an atomic rename.
  mkdirSync(parent, { recursive: true });
  assertNoSymlink(target);
  const staged = mkdtempSync(join(parent, '.vault-wiki-stage-'));
  let backup;
  try {
    copySkill(skill, staged);
    if (existsSync(target)) {
      backup = mkdtempSync(join(parent, '.vault-wiki-old-'));
      rmSync(backup, { recursive: true });
      renameSync(target, backup);
    }
    try { renameSync(staged, target); }
    catch (error) {
      if (backup) renameSync(backup, target);
      backup = undefined;
      throw error;
    }
    if (backup) rmSync(backup, { recursive: true });
  } finally {
    if (existsSync(staged)) rmSync(staged, { recursive: true });
  }
  console.log(`Installed ${target} (SKILL.md, scripts, references, templates).`);
  console.log('Next: set OBSIDIAN_VAULT_PATH to your Obsidian vault folder.');
}

function run(program, args, env = process.env) {
  const child = spawn(program, args, { stdio: 'inherit', env: { ...env, PYTHONDONTWRITEBYTECODE: '1', PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' }, windowsHide: true });
  const forward = (signal) => { if (child.pid) child.kill(signal); };
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, forward);
  child.on('error', (error) => { console.error(`vault-wiki: ${error.message}`); process.exitCode = 2; });
  child.on('exit', (code, signal) => {
    for (const name of ['SIGINT', 'SIGTERM']) process.off(name, forward);
    process.exitCode = signal ? (signal === 'SIGINT' ? 130 : 143) : (code ?? 2);
  });
}

try {
  const args = process.argv.slice(2);
  if (args.length === 1 && args[0] === '--version') console.log(pkg.version);
  else if (args.length === 0 || (args.length === 1 && args[0] === '--help')) usage();
  else if (args[0] === 'install') install(args.slice(1));
  else {
    const python = findPython();
    if (args[0] === 'mcp') {
      const options = args.slice(1);
      if (options.length > 2 || (options.length && (options[0] !== '--vault' || !options[1]))) {
        throw new Error('Usage: vault-wiki mcp [--vault PATH]');
      }
      run(process.execPath, [join(root, 'mcp', 'server.mjs'), ...options],
        { ...process.env, VAULT_WIKI_PYTHON: python.program,
          VAULT_WIKI_PYTHON_PREFIX: JSON.stringify(python.prefix) });
    } else {
      run(python.program, [...python.prefix, join(skill, 'scripts', 'vaultwiki.py'), ...args]);
    }
  }
} catch (error) {
  console.error(`vault-wiki: ${error.message}`);
  process.exitCode = 2;
}
