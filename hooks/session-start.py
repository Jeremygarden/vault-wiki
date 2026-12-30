"""Make the unchanged Hermes skill's CLI path available to Claude Code shells."""

import os
from pathlib import Path
import shlex


root = os.environ.get("CLAUDE_PLUGIN_ROOT")
env_file = os.environ.get("CLAUDE_ENV_FILE")
if root and env_file:
    skill_dir = Path(root) / "skills" / "vault-wiki"
    if not (skill_dir / "scripts" / "vaultwiki.py").is_file():
        raise SystemExit("vault-wiki: skill CLI not found in plugin")
    export = f"export HERMES_SKILL_DIR={shlex.quote(str(skill_dir))}\n"
    # SessionStart also fires on resume/compaction; avoid growing the shell preamble.
    path = Path(env_file)
    if not path.exists() or export not in path.read_text():
        with path.open("a") as output:
            output.write(export)
