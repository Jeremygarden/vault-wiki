import { spawnSync } from 'node:child_process';

export function findPython() {
  const candidates = [
    ...(process.env.VAULT_WIKI_PYTHON ? [[process.env.VAULT_WIKI_PYTHON]] : []),
    ['python3'], ['python'],
    ...(process.platform === 'win32' ? [['py', '-3']] : []),
  ];
  for (const [program, ...prefix] of candidates) {
    const probe = spawnSync(program, [...prefix, '-c',
      'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'],
    { stdio: 'ignore', timeout: 5000, windowsHide: true });
    if (probe.status === 0) return { program, prefix };
  }
  throw new Error('Python 3.10+ is required. Install it or set VAULT_WIKI_PYTHON to its executable.');
}
