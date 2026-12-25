"""Vault access: frontmatter, sections, Obsidian links and the write ledger.

Standard library only, so the same files run on Linux, macOS and Windows.
"""
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

INBOX = "00_Inbox"
KNOWLEDGE = "03_Knowledge"
SOURCES = "10_Sources"
SYSTEM = "90_System"
CLIPPINGS = "99_Archive/clippings"
PROPOSALS = "90_System/proposals"
INDEX = "90_System/wiki-index.md"
LEDGER = "90_System/state/wiki-ledger.json"
OTHER_LEDGER = "90_System/state/ledger.json"  # a feed collector may keep its own hashes here
SKIP_DIRS = {".git", ".obsidian", ".trash", "node_modules", "__pycache__"}
AGENT_DIRS = (SOURCES, KNOWLEDGE)
HUMAN_HEADINGS = ("我的思考", "my thinking", "my notes")

FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)\n(?:---|\.\.\.)[ \t]*(?:\n|\Z)", re.S)
FENCE = re.compile(r"^[ \t]{0,3}(?:>[ \t]?)*[ \t]{0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+\1")
WIKILINK = re.compile(r"(?<!\\)\[\[([^\[\]\n]+?)\]\]")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


class VaultError(Exception):
    """A request that must not be carried out; the message tells the caller what to do instead."""


# ---------------------------------------------------------------- frontmatter

def clean_newlines(text):
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def _split_flow(inner):
    parts, current, quote, depth = [], "", None, 0
    for char in inner:
        if quote:
            quote = None if char == quote else quote
        elif char in "\"'" and not current.strip():
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(current)
            current = ""
            continue
        current += char
    parts.append(current)
    return parts


def _scalar(raw):
    raw = raw.strip()
    quoted = re.match(r'"((?:[^"\\]|\\.)*)"', raw)
    if quoted:
        try:
            return json.loads(quoted.group(0))
        except ValueError:
            return quoted.group(1)
    quoted = re.match(r"'((?:[^']|'')*)'", raw)
    if quoted:
        return quoted.group(1).replace("''", "'")
    link = re.match(r"\[\[[^\[\]]*\]\]", raw)
    if link:
        return link.group(0)
    if raw.startswith("["):
        end = raw.rfind("]")
        if end > 0:
            return [_scalar(p) for p in _split_flow(raw[1:end]) if p.strip()]
    raw = re.sub(r"(^|\s)#.*$", "", raw).strip()
    if raw in ("", "null", "~"):
        return None
    if raw.lower() in ("true", "false"):
        return raw.lower() == "true"
    return raw


def parse_note(text):
    """Return (metadata, body). Reads the flat YAML that notes use: scalars and lists."""
    text = clean_newlines(text)
    match = FRONTMATTER.match(text)
    if not match:
        return {}, text
    meta, key, block = {}, None, None
    for line in match.group(1).split("\n"):
        if block is not None:
            if line.startswith((" ", "\t")) or not line.strip():
                block.append(line.strip())
                continue
            meta[key], block = "\n".join(block).strip(), None
        item = re.match(r"^\s*-(?:\s+(.*))?$", line)
        if item and key:
            if not isinstance(meta.get(key), list):
                meta[key] = []
            value = _scalar(item.group(1) or "")
            if value is not None:
                meta[key].append(value)
            continue
        pair = re.match(r"^([^\s#:][^:]*):(?:\s+(.*))?$", line)
        if pair:
            key, raw = pair.group(1).strip(), (pair.group(2) or "").strip()
            if re.fullmatch(r"[|>][+-]?", raw):
                block = []
            else:
                meta[key] = _scalar(raw)
    if block is not None:
        meta[key] = "\n".join(block).strip()
    return meta, text[match.end():]


def _emit(value):
    if value is None:
        return '""'
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    reserved = {"true", "false", "null", "yes", "no", "on", "off"}
    if re.fullmatch(r"[^\W\d][\w\-./]*", text) and text.lower() not in reserved:
        return text
    return json.dumps(text, ensure_ascii=False)


def _emit_field(key, value):
    if isinstance(value, list):
        return [f"{key}:" if value else f"{key}: []"] + [f"  - {_emit(item)}" for item in value]
    return [f"{key}: {_emit(value)}"]


def dump_note(meta, body):
    lines = ["---"]
    for key, value in meta.items():
        lines += _emit_field(key, value)
    return "\n".join(lines) + "\n---\n\n" + body.strip("\n") + "\n"


def as_list(value):
    if value is None or value == "":
        return []
    return value if isinstance(value, list) else [value]


# ---------------------------------------------------------------- markdown

def strip_fences(text):
    """Blank out fenced code blocks, keeping the line count."""
    out, fence = [], None
    for line in text.split("\n"):
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) and not match.group(2).strip():
                fence = None
            out.append("")
        elif match:
            fence = match.group(1)
            out.append("")
        else:
            out.append(line)
    return "\n".join(out)


def prose(text):
    """Text without code and comments: what Obsidian would actually treat as links."""
    return re.sub(r"<!--.*?-->|%%.*?%%", " ", INLINE_CODE.sub(" ", strip_fences(text)), flags=re.S)


def link_name(value):
    """'[[path/Page#Heading|Alias]]' -> 'path/Page'."""
    value = str(value).strip()
    if value.startswith("[[") and value.endswith("]]"):
        value = value[2:-2]
    return re.split(r"\\?\||#|\^", value)[0].strip()


def body_links(body):
    return [name for name in (link_name(m) for m in WIKILINK.findall(prose(body))) if name]


def section_spans(body, needles, prefix=False):
    """[(first line, end line)] of sections whose heading contains (or starts with) a needle."""
    lines = strip_fences(body).split("\n")
    spans, start = [], 0
    while start < len(lines):
        heading = HEADING.match(lines[start])
        title = heading.group(2).strip().lower() if heading else ""
        if not (heading and any(title.startswith(n) if prefix else n in title for n in needles)):
            start += 1
            continue
        end = start + 1
        while end < len(lines):
            other = HEADING.match(lines[end])
            if other and len(other.group(1)) <= len(heading.group(1)):
                break
            end += 1
        spans.append((start, end))
        start = end
    return spans


def human_text(body):
    """What sits under the human-only headings, ignoring blank lines and empty checkboxes."""
    lines = body.split("\n")
    return "\n".join(line.rstrip() for start, end in section_spans(body, HUMAN_HEADINGS)
                     for line in lines[start + 1:end] if line.strip() not in ("", "-", "- [ ]"))


def keep_human(old_body, new_body):
    """`new_body` with its human-only sections replaced by those of `old_body`."""
    old_lines = old_body.split("\n")
    kept = [line for start, end in section_spans(old_body, HUMAN_HEADINGS) for line in old_lines[start:end]]
    if not kept:
        return new_body
    lines = new_body.split("\n")
    spans = section_spans(new_body, HUMAN_HEADINGS)
    at = spans[0][0] if spans else len(lines)
    for start, end in reversed(spans):
        del lines[start:end]
    if at and lines[at - 1].strip():
        kept = [""] + kept
    lines[at:at] = kept
    return "\n".join(lines)


def merge_note(old_text, updates, body):
    """Keep the old frontmatter verbatim, rewriting only the keys whose value changes."""
    old_text = clean_newlines(old_text)
    old_meta = parse_note(old_text)[0]
    changed = {key: value for key, value in updates.items() if old_meta.get(key) != value}
    match = FRONTMATTER.match(old_text)
    blocks = []
    for line in match.group(1).split("\n") if match else []:
        key = re.match(r"^([^\s#:\-][^:]*):(?:\s|$)", line)
        if key or not blocks:
            blocks.append((key.group(1).strip() if key else None, [line]))
        else:
            blocks[-1][1].append(line)
    lines = []
    for key, block in blocks:
        lines += _emit_field(key, changed.pop(key)) if key in changed else block
    for key, value in changed.items():
        lines += _emit_field(key, value)
    head = "---\n" + "\n".join(lines) + "\n---\n\n" if lines else ""
    return head + body.strip("\n") + "\n"


def first_line(body):
    """One-line summary: first real sentence of the note."""
    for line in strip_fences(body).split("\n"):
        line = line.strip().lstrip("> ").strip()
        if line and not line.startswith(("#", "[!", "<!--", "![[", "|", "---")):
            line = WIKILINK.sub(lambda m: m.group(1).split("|")[-1], line)
            return line.lstrip("-* ").strip()[:120]
    return ""


def fold(name):
    """Spelling-insensitive key, to spot 'GL.iNet Flint 2' vs 'gl-inet flint2'."""
    return re.sub(r"[\s\-_.·]+", "", unicodedata.normalize("NFKC", name).casefold())


def link_key(name):
    name = unicodedata.normalize("NFC", name.replace("\\", "/").strip().lstrip("/")).casefold()
    return name[:-3] if name.endswith(".md") else name


def safe_name(text, limit=60):
    """A file name that is valid on Windows and harmless inside a wikilink."""
    text = re.sub(r'[<>:"/\\|?*#^\[\]`\x00-\x1f]+', " ", unicodedata.normalize("NFC", str(text)))
    text = re.sub(r"\s+", " ", text).strip(" .")
    if len(text) > limit:  # cut between words where there are any
        cut = text[:limit + 1].rsplit(" ", 1)[0]
        text = cut if len(cut) > limit // 2 else text[:limit]
    return text.strip(" .") or "untitled"


# ---------------------------------------------------------------- vault

@dataclass
class Note:
    rel: str
    meta: dict
    body: str

    @property
    def status(self):
        return str(self.meta.get("status") or "").lower()

    @property
    def kind(self):
        return str(self.meta.get("type") or "").lower()

    @property
    def title(self):
        return str(self.meta.get("title") or Path(self.rel).stem)

    def under(self, folder):
        return self.rel.startswith(folder + "/")


class Vault:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        if not self.root.is_dir():
            raise VaultError(f"vault folder not found: {self.root}")
        self._notes = None
        self._links = None

    def path(self, rel):
        target = (self.root / rel).resolve()
        if target != self.root and self.root not in target.parents:
            raise VaultError(f"path leaves the vault: {rel}")
        return target

    def rel(self, path):
        """Accept an absolute path or a vault-relative one; return the vault-relative form."""
        given = Path(path).expanduser()
        full = given.resolve() if given.is_absolute() else self.path(str(path))
        if self.root not in full.parents:
            raise VaultError(f"path is outside the vault: {path}")
        return full.relative_to(self.root).as_posix()

    def files(self):
        for path in sorted(self.root.rglob("*")):
            parts = path.relative_to(self.root).parts
            if path.is_file() and not path.is_symlink() and not SKIP_DIRS.intersection(parts):
                yield path.relative_to(self.root).as_posix()

    def read_text(self, rel):
        return clean_newlines(self.path(rel).read_text("utf-8", errors="replace"))

    def note(self, rel):
        return Note(rel, *parse_note(self.read_text(rel)))

    @property
    def notes(self):
        if self._notes is None:
            self._notes = {r: self.note(r) for r in self.files() if r.endswith(".md")}
        return self._notes

    def write(self, rel, text):
        path = self.path(rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + ".tmp")
        temp.write_bytes(text.encode("utf-8"))
        temp.replace(path)
        self._notes = self._links = None

    def topics(self):
        """The controlled vocabulary, or an empty list when the vault has none."""
        rel = f"{SYSTEM}/vocabulary.md"
        if not self.path(rel).exists():
            return []
        return [str(t) for t in as_list(self.note(rel).meta.get("allowed_topics"))]

    # -- links ------------------------------------------------------------
    def link_index(self):
        """Every name Obsidian would accept for a file: path, path suffix, basename, alias."""
        if self._links is None:
            index = {}
            for rel in self.files():
                parts = rel.split("/")
                for start in range(len(parts)):
                    index.setdefault(link_key("/".join(parts[start:])), rel)
            for rel, note in self.notes.items():
                for alias in as_list(note.meta.get("aliases")):
                    index.setdefault(link_key(str(alias)), rel)
            self._links = index
        return self._links

    def resolve(self, value):
        name = link_name(value)
        return self.link_index().get(link_key(name)) if name else None

    # -- ledger -----------------------------------------------------------
    def digest(self, rel):
        return hashlib.sha256(self.path(rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    def _json(self, rel):
        path = self.path(rel)
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text("utf-8"))
        except ValueError as error:
            raise VaultError(f"{rel} is not valid JSON ({error}); fix it before writing") from error
        return data if isinstance(data, dict) else {}

    def record(self, rel):
        ledger = self._json(LEDGER)
        ledger[rel] = self.digest(rel)
        self.write(LEDGER, json.dumps(ledger, ensure_ascii=False, indent=1, sort_keys=True) + "\n")

    def feed_items(self):
        """Entries of a feed collector's ledger, keyed by source URL."""
        items = self._json(OTHER_LEDGER).get("items", {})
        return items if isinstance(items, dict) else {}

    def wrote_before(self, rel):
        return rel in self._json(LEDGER)

    def untouched(self, rel):
        """True only if an agent wrote this file and nobody has changed it since."""
        current = self.digest(rel)
        if self._json(LEDGER).get(rel) == current:
            return True
        return any(isinstance(e, dict) and e.get("note") == rel and e.get("sha") == current
                   for e in self.feed_items().values())

    def log(self, operation, detail):
        now = datetime.now()
        rel = f"{SYSTEM}/log/{now:%Y-%m}.md"
        old = self.read_text(rel) if self.path(rel).exists() else f"---\ntype: system\n---\n# Log {now:%Y-%m}\n"
        detail = re.sub(r"\s+", " ", detail).strip()
        self.write(rel, old.rstrip("\n") + f"\n\n## [{now:%Y-%m-%d %H:%M}] {operation} | {detail}\n")
