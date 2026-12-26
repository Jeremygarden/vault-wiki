"""Check that the numbers, dates and quotations in an AI-written note exist in its sources.

Summaries are often written in Chinese from English sources, so values are compared, not
strings: "300万" matches "3 million", "百分之三十" matches "30%", "2026年3月5日" matches
"March 5, 2026". A hit proves the value occurs in a source, not that it is attached to the
right claim. A miss is a suspect to re-read, not a proven error.
"""
import re
import unicodedata

from vault import DEFAULTS, HEADING, WIKILINK, as_list, parse_note, section_spans, strip_fences

MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
MONTH_NAME = (r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
              r"|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)\b\.?")
# A single digit is only worth checking when it measures something.
UNIT_AFTER = re.compile(
    r"[ \t]?(?:小时|分钟|秒|天|周|个月|年|岁|次|组|克|毫克|微克|公斤|千克|美元|加元|元"
    r"|(?i:mg|mcg|kg|g|hours?|hrs?|minutes?|days?|weeks?|months?|years?)(?![A-Za-z]))")
WORD_NUMBERS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
WORD_NUMBERS.update(twice=2, double=2, doubled=2, triple=3, tripled=3, half=0.5,
                    twenty=20, thirty=30, forty=40, fifty=50, hundred=100)
CJK_DIGITS = {c: i for i, c in enumerate("零一二三四五六七八九")}
CJK_DIGITS["两"] = 2
CJK_NUMERAL = "零一二两三四五六七八九十百千"
SCALES = {"万亿": 1e12, "亿": 1e8, "千万": 1e7, "百万": 1e6, "万": 1e4, "千": 1e3,
          "trillion": 1e12, "billion": 1e9, "million": 1e6, "thousand": 1e3,
          "bn": 1e9, "k": 1e3, "m": 1e6, "b": 1e9}

NUMBER = re.compile(
    r"(?P<pct_before>百分之)?"
    r"(?<![A-Za-z_\d.])(?P<number>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:[ \t]?(?P<scale>万亿|亿|千万|百万|万|千(?!克|米|瓦)|(?i:trillion|billion|million|thousand|bn)\b|[KkMB](?![A-Za-z])))?"
    r"(?P<unit>[ \t]?(?:%|(?i:percentage[ -]points?|percent|pct)\b|个百分点|倍|(?i:-?fold)\b|[x×](?![A-Za-z\d])|(?i:times)\b))?")
CJK_CLAIM = re.compile(
    rf"(?P<pct_before>百分之)(?P<a>[{CJK_NUMERAL}]+)|(?P<b>[{CJK_NUMERAL}]+)(?=(?P<tail>倍|万亿|亿|万|个百分点|成))")
QUOTE_SPANS = [re.compile(p) for p in (r'"([^"\n]+)"', r"“([^”\n]+)”", r"「([^」\n]+)」", r"『([^』\n]+)』")]
LABELLED_QUOTE = re.compile(r"^\s*(?:[-*]\s*)?(?:原文|quote)\s*[:：]\s*(.+)$", re.I)
CJK_CHAR = re.compile("[㐀-鿿]")  # CJK ideographs


def flatten(text):
    """Same normalisation for notes and sources, so formatting never decides a match."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"!?\[([^\[\]]*)\]\((?:[^()]|\([^()]*\))*\)", r"\1", text)
    text = WIKILINK.sub(lambda m: m.group(1).split("|")[-1], text.replace("\\[\\[", "[["))
    text = re.sub(r"(?m)^[ \t]*(?:>[ \t]*)+", "", text)
    text = re.sub(r"\*+|`+|~~|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9])", "", text)  # a lone ~ marks a range
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-"}))
    text = re.sub(r"\s+", " ", text)
    return re.sub(f"(?<={CJK_CHAR.pattern}) (?={CJK_CHAR.pattern})", "", text).strip().lower()


def cjk_number(text):
    total = current = 0
    for char in text:
        if char in CJK_DIGITS:
            current = current * 10 + CJK_DIGITS[char]
        else:
            total += (current or 1) * {"十": 10, "百": 100, "千": 1000}[char]
            current = 0
    return total + current


# ---------------------------------------------------------------- extraction

def _dates(text):
    """Find dates; return ([(year, month, day, literal)], text with them removed)."""
    found = []

    def take(year, month, day, literal):
        if (month is None or 1 <= month <= 12) and (day is None or 1 <= day <= 31):
            found.append((year, month, day, literal.strip()))
            return " "
        return literal

    month_name = MONTH_NAME
    patterns = [
        (r"(?<!\d)((?:19|20)\d\d)[-/](\d{1,2})[-/](\d{1,2})(?!\d)", lambda g: (int(g[1]), int(g[2]), int(g[3]))),
        (r"(?<!\d)((?:19|20)\d\d)\s?年\s?(\d{1,2})\s?月(?:\s?(\d{1,2})\s?[日号])?",
         lambda g: (int(g[1]), int(g[2]), int(g[3]) if g[3] else None)),
        (rf"\b({month_name})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+((?:19|20)\d\d)\b",
         lambda g: (int(g[3]), MONTHS.get(g[1][:3].lower()), int(g[2]))),
        (rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({month_name}),?\s+((?:19|20)\d\d)\b",
         lambda g: (int(g[3]), MONTHS.get(g[2][:3].lower()), int(g[1]))),
        (rf"\b((?:19|20)\d\d)\s+({month_name})(?:\s+(\d{{1,2}})\b)?",  # citation style: 2016 Aug 19
         lambda g: (int(g[1]), MONTHS.get(g[2][:3].lower()), int(g[3]) if g[3] else None)),
        (rf"\b({month_name}),?\s+((?:19|20)\d\d)\b", lambda g: (int(g[2]), MONTHS.get(g[1][:3].lower()), None)),
        (r"(?<!\d)((?:19|20)\d\d)-(0[1-9]|1[0-2])(?![-\d])", lambda g: (int(g[1]), int(g[2]), None)),
        (r"(?<!\d)(\d{1,2})\s?月\s?(\d{1,2})\s?[日号]", lambda g: (None, int(g[1]), int(g[2]))),
        (rf"\b({month_name})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", lambda g: (None, MONTHS.get(g[1][:3].lower()), int(g[2]))),
    ]
    for pattern, parts in patterns:
        text = re.sub(pattern, lambda m: take(*parts(m), m.group(0)), text, flags=re.I)
    return found, text


def _numbers(text, claims_only):
    """[(value, is_percent, literal)]. For claims, bare single digits are too noisy to check."""
    found = []
    for match in NUMBER.finditer(text):
        raw, scale, unit = match["number"], match["scale"] or "", (match["unit"] or "").strip().lower()
        value = float(raw.replace(",", "")) * SCALES.get(scale.lower(), 1)
        percent = bool(match["pct_before"]) or unit.startswith(("%", "percent", "pct", "个百分点"))
        digits = sum(c.isdigit() for c in raw)
        if claims_only and not (digits >= 2 or "." in raw or scale or unit or percent):
            measured = UNIT_AFTER.match(text, match.end()) and text[:match.start()][-1:] != "第"
            if not measured or value == 1:
                continue
        found.append((value, percent, match.group(0).strip()))
    for match in CJK_CLAIM.finditer(text):
        value = float(cjk_number(match["a"] or match["b"]))
        tail = match["tail"] or ""
        if tail == "成":
            if claims_only:
                continue
            found.append((value * 10, True, match.group(0)))
            continue
        found.append((value * SCALES.get(tail, 1), bool(match["pct_before"]) or tail == "个百分点", match.group(0) + tail))
    return found


def _long_enough(quote):
    cjk = len(CJK_CHAR.findall(quote))
    return cjk >= 8 if cjk else len(quote.split()) >= 4 and len(quote) >= 20


def claim_text(body, mine=None, references=None):
    """The part of a note the AI is answerable for: no human section, references or code."""
    lines = strip_fences(body).split("\n")
    for needles, prefix in ((mine or DEFAULTS["my_headings"], False),
                            (references or DEFAULTS["reference_headings"], True)):
        for start, end in section_spans("\n".join(lines), needles, prefix):
            lines[start:end] = [""] * (end - start)
    text = "\n".join(lines)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    return re.sub(r"(?m)^\s*>?\s*\[!(?:fix|done)\].*(?:\n\s*>.*)*", " ", text)


def quotes_of(claims):
    """Text the note presents as verbatim: 原文/quote lines, [!quote] callouts, quoted spans."""
    quotes, rest, callout = [], [], None
    for line in claims.split("\n"):
        stripped = line.strip()
        if callout is not None:
            if stripped.startswith(">"):
                callout.append(stripped.lstrip("> "))
                continue
            quotes.append(" ".join(callout))
            callout = None
        if re.match(r">\s*\[!quote\]", stripped, re.I):
            callout = []
            continue
        labelled = LABELLED_QUOTE.match(line)
        if labelled:
            text = labelled.group(1).strip()
            quotes.append(text[1:-1] if len(text) > 1 and text[0] in "\"“「『" and text[-1] in "\"”」』" else text)
        else:
            rest.append(line)
    if callout:
        quotes.append(" ".join(callout))
    rest = WIKILINK.sub(" ", "\n".join(rest))
    for pattern in QUOTE_SPANS:
        quotes += [q for q in pattern.findall(rest) if _long_enough(q)]
    return [q for q in quotes if q.strip()]


def quote_found(quote, source):
    """Ellipses may skip text; the remaining pieces must appear in order."""
    position = 0
    for piece in re.split(r"\.{3,}|…+|\[\.\.\.\]", flatten(quote)):
        piece = piece.strip(" .,;:!?\"'。，；：！？、")
        if not piece:
            continue
        position = source.find(piece, position)
        if position < 0:
            return False
        position += len(piece)
    return True


def suspects(body, sources, mine=None, references=None):
    """Claims in `body` with no counterpart in any of the source texts."""
    source = flatten("\n".join(sources))
    source_dates, remainder = _dates(source)
    source_values = _numbers(remainder, claims_only=False)
    plain = {v for v, _, _ in source_values}
    plain.update(float(n) for date in source_dates for n in date[:3] if n is not None)
    plain.update(float(WORD_NUMBERS[w]) for w in re.findall(r"[a-z]+", source) if w in WORD_NUMBERS)
    percents = {v for v, is_percent, _ in source_values if is_percent}

    text = claim_text(body, mine, references)
    missing = [f'quote: "{q.strip()[:90]}"' for q in quotes_of(text) if not quote_found(q, source)]

    text = re.sub(r"(?m)^\s*(?:[-*]\s*)?(?:原文|quote)\s*[:：].*$", " ", text)
    text = WIKILINK.sub(" ", text)
    text = re.sub(r"\]\([^)\n]*\)|https?://\S+|\b\d{14}\b", " ", text)
    text = "\n".join(HEADING.sub(r"\2", line) for line in text.split("\n"))
    text = re.sub(r"(?m)^\s*(?:>\s*)*\d{1,2}[.)、]\s", " ", text)
    dates, text = _dates(flatten_lines(text))
    for year, month, day, literal in dates:
        if not any((year is None or year == y) and month == m and (day is None or day == d)
                   for y, m, d, _ in source_dates):
            missing.append(f"date: {literal}")
    for value, is_percent, literal in _numbers(text, claims_only=True):
        pool = percents if is_percent else plain
        if not any(abs(value - other) <= max(abs(value), 1) * 1e-9 for other in pool):
            missing.append(f"number: {literal}")
    return list(dict.fromkeys(missing))


def flatten_lines(text):
    return "\n".join(flatten(line) for line in text.split("\n"))


# ---------------------------------------------------------------- note level

def evidence_for(vault, rel, meta, seen=None):
    """(source texts, problems). Follows `snapshot` and `sources` links down to the originals."""
    seen = set() if seen is None else seen
    seen.add(rel)
    texts, problems = [], []
    links = as_list(meta.get("snapshot")) + as_list(meta.get("sources"))
    for link in links:
        target = vault.resolve(link)
        if not target:
            problems.append(f"source link does not resolve: {link}")
            continue
        if target in seen:
            continue
        seen.add(target)
        if not target.endswith((".md", ".txt")):
            problems.append(f"source is not readable text: {link}")
            continue
        other_meta, other_body = parse_note(vault.read_text(target))
        if other_meta.get("snapshot") or other_meta.get("sources"):
            more, issues = evidence_for(vault, target, other_meta, seen)
            texts += more
            problems += issues
        elif other_meta.get("ai_processed") is True and vault.writable(target):
            problems.append(f"source is an AI note with no original behind it: {link}")
        else:
            texts.append(other_body)
    return texts, problems


def check_text(vault, rel, meta, body):
    """(suspects, problems) for one note, including one that is not saved yet."""
    texts, problems = evidence_for(vault, rel, meta)
    missing = suspects(body, texts, vault.my_headings, vault.reference_headings)
    if not texts:
        # cards and wiki pages must rest on an original; a writing draft only if it states values
        if rel.startswith((vault.sources + "/", vault.knowledge + "/")) or missing:
            problems = problems + ["no original text linked, so nothing can be verified"]
        if rel.startswith((vault.sources + "/", vault.knowledge + "/")):
            missing = []
    return missing, problems
