"""Core data model: loading, saving, slugs, sorting and validation of terms.

Each dictionary entry lives in its own YAML file ``terms/<id>.yaml``.
The file name (without extension) is the entry's stable identifier.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
TERMS_DIR = REPO_ROOT / "terms"

# Field order in files and their types.  "list" fields hold lists of strings.
FIELDS: dict[str, str] = {
    "english": "list",
    "finnish": "list",
    "abbrev": "list",
    "definition": "str",
    "definition_en": "str",
    "note": "str",
    "see_also": "list",
    "sources": "list",
    "contributors": "contributors",
    "added": "str",
}
LIST_FIELDS = [k for k, t in FIELDS.items() if t == "list"]
TEXT_FIELDS = [k for k, t in FIELDS.items() if t == "str" and k != "added"]
EDITABLE_FIELDS = ["english", "finnish", "abbrev", "definition", "definition_en", "note", "see_also", "sources"]

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
GITHUB_LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_TERM_LEN = 200
MAX_SOURCE_LEN = 1000
MAX_REF_LEN = 200
MAX_TEXT_LEN = 5000
MAX_NOTE_LEN = 1500


# --------------------------------------------------------------------------- text helpers

GREEK = {"α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon", "ζ": "zeta", "η": "eta",
         "θ": "theta", "ι": "iota", "κ": "kappa", "λ": "lambda", "μ": "mu", "ν": "nu", "ξ": "xi", "ο": "o",
         "π": "pi", "ρ": "rho", "σ": "sigma", "ς": "sigma", "τ": "tau", "υ": "upsilon", "φ": "phi",
         "χ": "chi", "ψ": "psi", "ω": "omega", "µ": "mu"}
_DASHES = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2212": "-"})
_QUOTES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u2032": "'", "\u02bc": "'", "\u201c": '"', "\u201d": '"'})


CYR_TO_LATIN = {"а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "к": "k", "м": "m", "н": "h", "т": "t",
                "в": "b", "і": "i", "ј": "j", "ѕ": "s", "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O",
                "Р": "P", "С": "C", "Т": "T", "Х": "X", "І": "I", "Ј": "J", "Ѕ": "S", "У": "Y"}
_CYR_RE = re.compile("[\u0400-\u04ff]")


def repair_homoglyphs(text: str) -> tuple[str, list[str]]:
    """In a word that mixes Latin and Cyrillic letters, replace the Cyrillic look-alikes by Latin letters.
    Returns the repaired text and a list of 'а→a (U+0430)' style descriptions."""
    fixed: list[str] = []

    def word(m: re.Match) -> str:
        w = m.group(0)
        if not (_CYR_RE.search(w) and re.search("[A-Za-z]", w)):
            return w
        out = []
        for ch in w:
            if ch in CYR_TO_LATIN:
                fixed.append(f"kyrillinen ”{ch}” (U+{ord(ch):04X}) → latinalainen ”{CYR_TO_LATIN[ch]}”")
                out.append(CYR_TO_LATIN[ch])
            else:
                out.append(ch)
        return "".join(out)

    return re.sub(r"\w+", word, text), list(dict.fromkeys(fixed))


@lru_cache(maxsize=500_000)
def fold(text: str) -> str:
    """Lower-case and strip diacritics, Greek letters become their names, dashes and quotes are
    unified (used for matching, not display)."""
    if _CYR_RE.search(text) and re.search("[A-Za-z]", text):
        text = repair_homoglyphs(text)[0]          # "аllele" with a Cyrillic а is the same term as "allele"
    text = unicodedata.normalize("NFKD", text.casefold()).translate(_DASHES).translate(_QUOTES)
    text = "".join(GREEK.get(c, c) for c in text)
    return "".join(c for c in text if not unicodedata.combining(c))


_RESERVED = {"con", "prn", "aux", "nul", "com1", "com2", "com3", "lpt1", "lpt2", "lpt3"}


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")[:80].strip("-")
    if not slug:
        return "term"
    return slug + "-term" if slug in _RESERVED else slug


_FI_ORDER = str.maketrans({"å": "{", "ä": "|", "æ": "|", "ö": "}", "ø": "}"})


def sort_key(text: str) -> str:
    """Finnish alphabetical order: a..z, å, ä, ö; other accents folded."""
    out = []
    for ch in text.casefold():
        if ch in "åäöæø":
            out.append(ch.translate(_FI_ORDER))
        else:
            out.extend(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
    s = "".join(out)
    # ignore leading punctuation like "(-)-strand"
    return re.sub(r"^[^0-9a-z{|}]+", "", s) or s


_EXTRA_INVISIBLE = {"\u3164", "\u115f", "\u1160", "\uffa0", "\u034f", "\u180e"}


def strip_invisible(text: str, keep_newlines: bool = False) -> str:
    """Remove control, format (zero-width, bidi, soft hyphen, tag characters) and blank-filler characters."""
    out = []
    for ch in text:
        if keep_newlines and ch in "\n\t":
            out.append(ch)
        elif unicodedata.category(ch) in ("Cc", "Cf") or ch in _EXTRA_INVISIBLE:
            continue
        else:
            out.append(ch)
    return "".join(out)


_FULLWIDTH = {chr(c): chr(c - 0xFEE0) for c in range(0xFF01, 0xFF5F)}
_FULLWIDTH.update({"\u3000": " ", "\u3001": ",", "\u3002": ".", "\u00a0": " ", "\u202f": " ", "\u2009": " ",
                   "\u00b5": "\u03bc"})
_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}
_TO_ASCII = str.maketrans({**{k: v for k, v in _FULLWIDTH.items()}, "\u2019": "'", "\u2018": "'", "\u2032": "'",
                           "\u2010": "-", "\u2011": "-"})


def to_plain(text: str) -> str:
    """Repair typical copy-paste damage (PDF ligatures, full-width CJK-IME characters, curly
    apostrophes, non-breaking spaces) without touching real notation like m² or H₂O."""
    text = str(text).translate(_TO_ASCII)
    for lig, plain in _LIGATURES.items():
        text = text.replace(lig, plain)
    return text


_QUOTE_PAIRS = {"\u201c": "\u201d", "\u201e": "\u201c", "\u00ab": "\u00bb", '"': '"', "\u201d": "\u201d"}


def strip_wrapping_quotes(text: str) -> str:
    """A cell pasted from Word like “promoter” is the word, not a term with quote marks."""
    while len(text) >= 3 and _QUOTE_PAIRS.get(text[0]) == text[-1] and text[1:-1].count(text[0]) == 0:
        text = text[1:-1].strip()
    return text


def clean(text: str) -> str:
    """Collapse whitespace, normalise to NFC, repair paste damage, drop control / invisible / bidi characters."""
    text = re.sub(r"[\t\n\r\v\f\x85\u2028\u2029]+", " ", str(text))     # tabs and line breaks separate words
    text = unicodedata.normalize("NFC", strip_invisible(to_plain(text)))
    return strip_wrapping_quotes(re.sub(r"\s+", " ", text).strip())


def clean_text(text: str) -> str:
    """Like clean() for free text (definitions): keeps line breaks, removes invisible characters."""
    text = unicodedata.normalize("NFC", strip_invisible(to_plain(text), keep_newlines=True))
    return re.sub(r"[ \t]+", " ", text).strip()


_DOI_RE = re.compile(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/\S+)$", re.I)
_PMID_RE = re.compile(r"^pmid:?\s*(\d{1,9})$", re.I)
_PMC_RE = re.compile(r"^(?:pmcid:?\s*)?(PMC\d{3,9})$", re.I)


_INLINE_DOI_RE = re.compile(
    r"(?<![/\w.])(?:doi:?\s*|(?:https?://)?(?:dx\.)?doi\.org/)(10\.\d{4,9}/[^\s,;)\]>]*[^\s,;)\]>.])", re.I)
_BARE_DOI_IN_TEXT = re.compile(r"(?<![/\w.:])(10\.\d{4,9}/[^\s,;)\]>]*[^\s,;)\]>.])")


def normalize_source(text: str) -> str:
    """Turn bare identifiers (DOI, PMID, PMCID, www.…) into links, also inside citations; leave the rest as written."""
    text = clean(text)
    text = _INLINE_DOI_RE.sub(lambda m: "https://doi.org/" + m.group(1), text)
    if not text.startswith(("http://", "https://")):
        text = _BARE_DOI_IN_TEXT.sub(lambda m: "https://doi.org/" + m.group(1), text)
    if m := _DOI_RE.match(text):
        return "https://doi.org/" + m.group(1).rstrip(".,;)")
    if m := _PMID_RE.match(text):
        return f"https://pubmed.ncbi.nlm.nih.gov/{m.group(1)}/"
    if m := _PMC_RE.match(text):
        return f"https://pmc.ncbi.nlm.nih.gov/articles/{m.group(1).upper()}/"
    if re.match(r"^www\.\S+\.\S+$", text, re.I):
        return "https://" + text
    return text


# --------------------------------------------------------------------------- term

@dataclass
class Term:
    id: str
    data: dict = field(default_factory=dict)

    @property
    def english(self) -> list[str]:
        return self.data.get("english", [])

    @property
    def finnish(self) -> list[str]:
        return self.data.get("finnish", [])

    @property
    def label(self) -> str:
        return self.english[0] if self.english else self.id

    def normalized(self) -> dict:
        """Return data with canonical key order, empty values removed."""
        out = {}
        for key in FIELDS:
            val = self.data.get(key)
            if val in (None, "", [], {}):
                continue
            if FIELDS[key] == "list":
                val = [clean(v) for v in val if clean(v)]
                if not val:
                    continue
            elif FIELDS[key] == "str":
                val = clean_text(val) if key != "added" else str(val).strip()
            out[key] = val
        # keep unknown keys at the end so validation can report them
        for key, val in self.data.items():
            if key not in FIELDS:
                out[key] = val
        return out


class _Dumper(yaml.SafeDumper):
    def increase_indent(self, flow=False, indentless=False):  # indent list items
        return super().increase_indent(flow, False)


def _str_presenter(dumper, value):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _str_presenter)


def dump_term(term: Term) -> str:
    return yaml.dump(term.normalized(), Dumper=_Dumper, allow_unicode=True,
                     sort_keys=False, width=10_000, default_flow_style=False)


def term_path(term_id: str, terms_dir: Path = TERMS_DIR) -> Path:
    return terms_dir / f"{term_id}.yaml"


def save_term(term: Term, terms_dir: Path = TERMS_DIR) -> Path:
    path = term_path(term.id, terms_dir)
    path.write_text(dump_term(term), encoding="utf-8")
    return path


class TermFileError(ValueError):
    """One or more term files cannot be read; the message names every file."""


class _TermLoader(yaml.SafeLoader):
    """Like SafeLoader, but keeps dates as text so that a wrong date is reported by validate instead of crashing."""


_TermLoader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}


def load_term(path: Path) -> Term:
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_TermLoader) or {}
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        first = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
        raise TermFileError(f"{path.name}: cannot read the file ({first})") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: top level must be a mapping")
    for key in LIST_FIELDS:  # be forgiving: a single string becomes a list
        if isinstance(data.get(key), str):
            data[key] = [data[key]]
    if "added" in data and not isinstance(data["added"], str):
        data["added"] = str(data["added"])
    return Term(path.stem, data)


def load_terms(terms_dir: Path = TERMS_DIR) -> dict[str, Term]:
    terms, problems = {}, []
    for path in sorted(terms_dir.glob("*.yaml")):
        try:
            terms[path.stem] = load_term(path)
        except (TermFileError, ValueError) as exc:
            problems.append(str(exc))
    if problems:
        raise TermFileError("\n".join(problems))
    return terms


def sorted_terms(terms: dict[str, Term]) -> list[Term]:
    return sorted(terms.values(), key=lambda t: (sort_key(t.label), t.id))


def unique_id(base: str, existing) -> str:
    slug, n = slugify(base), 2
    candidate = slug
    while candidate in existing:
        candidate = f"{slug}-{n}"
        n += 1
    return candidate


# --------------------------------------------------------------------------- lookup

class Index:
    """Resolve user-supplied references (id, English/Finnish term, abbreviation, URL)."""

    def __init__(self, terms: dict[str, Term]):
        self.terms = terms
        self.by_name: dict[str, set[str]] = {}
        for t in terms.values():
            self._add(t.id, t.id)
            for name in t.english:
                self._add(name, t.id)

    def _add(self, name: str, term_id: str):
        self.by_name.setdefault(fold(clean(name)), set()).add(term_id)

    def candidates(self, ref: str, extra_names: bool = False) -> list[str]:
        """All entries a user-supplied reference could mean (id, URL, English name, and
        optionally Finnish name or abbreviation)."""
        ref = clean(ref)
        m = re.search(r"(?:#/t/|/t/)([a-z0-9-]+)", ref)
        if m and m.group(1) in self.terms:
            return [m.group(1)]
        if ref in self.terms:
            return [ref]
        hits = self.by_name.get(fold(ref), set())
        if hits:
            return sorted(hits)
        if extra_names:
            key = fold(ref)
            return sorted(t.id for t in self.terms.values()
                          if key in {fold(clean(x)) for x in t.finnish + t.data.get("abbrev", [])})
        return []

    def resolve(self, ref: str, extra_names: bool = False) -> str | None:
        hits = self.candidates(ref, extra_names=extra_names)
        return hits[0] if len(hits) == 1 else None

    def suggest(self, ref: str, limit: int = 3, strict: bool = False) -> list[str]:
        """Ids of entries whose names are close to *ref* (typos, plurals, partial names).
        strict=True keeps only convincing matches (a typo of the whole name)."""
        return suggest(self.terms, ref, limit, strict)


def _edit_distance(a: str, b: str, limit: int) -> int:
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]


@lru_cache(maxsize=500_000)
def loose_key(text: str) -> str:
    """Spelling-insensitive key: ignores case, accents, spaces, hyphens and a plural 's'."""
    key = re.sub(r"[^a-z0-9]+", "", fold(text))
    return key[:-1] if len(key) > 4 and key.endswith("s") else key


def suggest(terms: dict[str, Term], ref: str, limit: int = 3, strict: bool = False) -> list[str]:
    q = fold(clean(ref))
    if len(q) < 2 or len(q) > 80:
        return []
    qloose, qtokens = loose_key(ref), set(sorted({w for w in re.split(r"[^a-z0-9]+", q) if len(w) >= 7})[:5])
    scored: dict[str, float] = {}
    for t in terms.values():
        names = [t.id, *t.english, *t.finnish, *t.data.get("abbrev", [])]
        best = None
        for name in names:
            f = fold(clean(name))
            nloose = loose_key(name)
            if nloose == qloose:
                score = 0.0
            else:
                limit_d = 1 if len(f) < 8 else 2
                d = _edit_distance(f, q, limit_d)
                if d <= limit_d and len(q) >= 4:
                    score = float(d)
                elif len(q) >= 4 and (q in f or f in q) and len(f) >= 4:
                    score = 2.5
                else:
                    ntokens = {w for w in re.split(r"[^a-z0-9]+", f) if len(w) >= 7}
                    matched = sum(1 for qt in qtokens
                                  if any(_edit_distance(qt, nt, 1 if len(qt) < 8 else 2) <= (1 if len(qt) < 8 else 2)
                                         for nt in ntokens))
                    if not matched:
                        continue
                    score = 1.5 if matched == len(qtokens) and len(qtokens) > 1 else 3.0
            best = score if best is None else min(best, score)
        if best is not None:
            scored[t.id] = best
    ranked = sorted(scored.items(), key=lambda kv: (kv[1], kv[0]))
    return [i for i, score in ranked[:limit] if not strict or score <= 2.0]


# --------------------------------------------------------------------------- validation

@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _is_date(text: str) -> bool:
    import datetime
    try:
        datetime.date.fromisoformat(text)
        return True
    except ValueError:
        return False


def validate_term(term: Term, report: Report) -> None:
    where = f"{term.id}.yaml"
    d = term.data
    if not SLUG_RE.match(term.id):
        report.errors.append(f"{where}: file name must be lower-case letters, digits and dashes")
    for key in d:
        if key not in FIELDS:
            report.errors.append(f"{where}: unknown field '{key}' (allowed: {', '.join(FIELDS)})")
    for key in LIST_FIELDS:
        if key not in d:
            continue
        val = d[key]
        if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
            report.errors.append(f"{where}: '{key}' must be a list of text values")
            continue
        for v in val:
            if not clean(v):
                report.errors.append(f"{where}: '{key}' contains an empty value")
            elif len(v) > MAX_TERM_LEN and key != "sources":
                report.errors.append(f"{where}: '{key}' value is too long")
            elif key == "sources" and len(v) > MAX_SOURCE_LEN:
                report.errors.append(f"{where}: a source is too long (at most {MAX_SOURCE_LEN} characters)")
            elif ";" in v:
                report.errors.append(
                    f"{where}: '{key}' value contains ';' – put each value on its own line instead")
        lowered = [fold(clean(v)) for v in val]
        if len(set(lowered)) != len(lowered):
            report.errors.append(f"{where}: '{key}' has duplicate values")
    if isinstance(d.get("note"), str) and len(d["note"]) > MAX_NOTE_LEN:
        report.errors.append(f"{where}: 'note' is too long (at most {MAX_NOTE_LEN} characters)")
    for key in TEXT_FIELDS:
        if key in d and not isinstance(d[key], str):
            report.errors.append(f"{where}: '{key}' must be text")
        elif key in d and len(d[key]) > MAX_TEXT_LEN:
            report.errors.append(f"{where}: '{key}' is too long")
    if not d.get("english"):
        report.errors.append(f"{where}: at least one 'english' term is required")
    if not d.get("finnish"):
        report.warnings.append(f"{where}: no Finnish translation yet (needs translation)")
    if "added" in d and not (isinstance(d["added"], str) and DATE_RE.match(d["added"]) and _is_date(d["added"])):
        report.errors.append(f"{where}: 'added' must be a date YYYY-MM-DD")
    contributors = d.get("contributors", [])
    if not isinstance(contributors, list):
        report.errors.append(f"{where}: 'contributors' must be a list")
    else:
        for c in contributors:
            if not isinstance(c, dict) or not (c.get("name") or c.get("github")):
                report.errors.append(f"{where}: each contributor needs 'name' and/or 'github'")
            elif set(c) - {"name", "github"}:
                report.errors.append(f"{where}: contributor may only have 'name' and 'github'")
            elif c.get("github") and not GITHUB_LOGIN_RE.match(str(c["github"])):
                report.errors.append(f"{where}: invalid GitHub username '{c['github']}'")


def validate(terms: dict[str, Term], check_format_dir: Path | None = None) -> Report:
    report = Report()
    for term in terms.values():
        validate_term(term, report)
    # duplicate English terms across entries
    seen: dict[str, str] = {}
    for term in sorted_terms(terms):
        for name in term.english if isinstance(term.english, list) else []:
            if not isinstance(name, str):
                continue
            key = fold(clean(name))
            if key in seen and seen[key] != term.id:
                report.errors.append(
                    f"{term.id}.yaml: English term '{name}' already exists in {seen[key]}.yaml")
            seen.setdefault(key, term.id)
    # see_also references must resolve
    index = Index(terms)
    for term in terms.values():
        for ref in term.data.get("see_also", []) or []:
            if not isinstance(ref, str):
                continue
            target = index.resolve(ref)
            if target is None:
                report.errors.append(f"{term.id}.yaml: see_also '{ref}' does not match any entry")
            elif target == term.id:
                report.errors.append(f"{term.id}.yaml: see_also refers to the entry itself")
    if check_format_dir is not None:
        for term in terms.values():
            path = term_path(term.id, check_format_dir)
            if path.exists() and path.read_text(encoding="utf-8") != dump_term(term):
                report.warnings.append(
                    f"{term.id}.yaml: not in canonical format (run: python scripts/cli.py format)")
    return report


def resolve_see_also(term: Term, index: Index) -> list[dict]:
    out = []
    for ref in term.data.get("see_also", []):
        target = index.resolve(ref)
        if target:
            out.append({"id": target, "label": index.terms[target].label})
    return out


def contributor_key(c: dict) -> str:
    return ("gh:" + c["github"].lower()) if c.get("github") else ("name:" + fold(c.get("name", "")))


def add_contributor(term: Term, contributor: dict | None) -> None:
    if not contributor:
        return
    contributor = {k: v for k, v in contributor.items() if v}
    if not contributor:
        return
    existing = term.data.setdefault("contributors", [])
    for c in existing:
        if contributor_key(c) == contributor_key(contributor) or (
                contributor.get("github") and c.get("github", "").lower() == contributor["github"].lower()):
            if contributor.get("name") and not c.get("name"):
                c["name"] = contributor["name"]
            return
    existing.append(contributor)
