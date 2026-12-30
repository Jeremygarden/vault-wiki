"""Read a note using the core vault's own confinement checks; never write to the vault."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "vault-wiki" / "scripts"))
from vault import Vault, VaultError  # noqa: E402


def main():
    try:
        vault = Vault(sys.argv[1])
        rel = vault.rel(sys.argv[2])
        if not rel.endswith(".md") or not vault.path(rel).is_file():
            raise VaultError(f"no such note: {rel}")
        sys.stdout.buffer.write(vault.read_text(rel).encode("utf-8"))  # no CRLF translation on Windows
        return 0
    except VaultError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 3
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
