"""Turn GitHub issue-form submissions and CSV tables into changes in terms/.

Everything here treats issue content as untrusted data: values are only ever
written into YAML through the safe dumper, and file names are generated slugs.
"""
from __future__ import annotations

import copy
import csv
import datetime as _dt
import io
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import screening
from .screening import FIELD_NAMES
from .model import (EDITABLE_FIELDS, LIST_FIELDS, REPO_ROOT, TERMS_DIR, Index, Report, Term,
                    MAX_REF_LEN, add_contributor, clean, fold, load_terms, loose_key, normalize_source, repair_homoglyphs, to_plain,
                    save_term, term_path, unique_id, validate)

FORMS_DIR = REPO_ROOT / ".github" / "ISSUE_TEMPLATE"
NO_RESPONSE = {"_no response_", "_ei vastausta_", "none", "", "null", "n/a", "na"}
CLEAR = {"-", "–", "—"}
KIND_BY_LABEL = {"new-term": "new", "add-info": "extend", "edit-term": "edit",
                 "remove-term": "remove", "bulk": "bulk"}
KIND_BY_FORM = {"0-quick-add.yml": "new", "1-new-term.yml": "new", "2-add-to-term.yml": "extend", "3-edit-term.yml": "edit",
                "4-remove-term.yml": "remove", "5-bulk.yml": "bulk"}
MAX_BULK_ROWS = 2000
MAX_LIST_ITEMS = 30
MAX_DEFINITION = 3000
MAX_FLAGS = 200
MAX_DOWNLOAD = 2 * 1024 * 1024
ATTACHMENT_RE = re.compile(
    r"https://(?:github\.com/(?:user-attachments/files|[\w.-]+/[\w.-]+/files)/[\w./%-]+"
    r"|private-user-images\.githubusercontent\.com/[\w./%?=&-]+)")


class SubmissionError(Exception):
    """A problem the submitter can fix by editing the issue."""


# --------------------------------------------------------------------------- issue body parsing

def load_forms(forms_dir: Path = FORMS_DIR) -> dict[str, dict]:
    """Return {kind: {"labels": {label_text: field_id}, "required": {field ids}}} from the form YAMLs.
    Several forms may share a kind (quick add and full "new term"): their labels are merged."""
    forms: dict[str, dict] = {}
    for name, kind in KIND_BY_FORM.items():
        spec = yaml.safe_load((forms_dir / name).read_text(encoding="utf-8"))
        labels, required = {}, set()
        for item in spec["body"]:
            if item.get("type") == "markdown":
                continue
            labels[item["attributes"]["label"].strip()] = item["id"]
            if (item.get("validations") or {}).get("required"):
                required.add(item["id"])
        if kind in forms:
            forms[kind]["labels"].update(labels)
            forms[kind]["required"] &= required
        else:
            forms[kind] = {"labels": labels, "required": required, "title": spec.get("title", "")}
    return forms


def split_sections(body: str, duplicates: list | None = None) -> dict[str, str]:
    sections, current, lines = {}, None, []
    text = (body or "").lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    for line in text.split("\n"):
        if line.startswith("###") and line[3:4].isspace() and len(line) < 2000:
            if current is not None:
                sections[current] = "\n".join(lines).strip()
            current, lines = clean(line[3:]), []
            if duplicates is not None and current in sections:
                duplicates.append(current)
        elif current is not None:
            lines.append(line)
    if current is not None:
        sections[current] = "\n".join(lines).strip()
    return sections


def detect_kind(issue: dict, forms: dict) -> str | None:
    """Issue forms stamp their labels onto the issue. An issue without any submission label (for example one
    made directly through the API) is ignored; if only the generic 'submission' label is present the kind is
    recognised from the form's headings."""
    names = [label.get("name") if isinstance(label, dict) else label for label in issue.get("labels") or []]
    for name in names:
        if name in KIND_BY_LABEL:
            return KIND_BY_LABEL[name]
    if "submission" not in names:
        return None
    headings = set(split_sections(issue.get("body") or ""))
    best, best_key = None, (-1, -1)
    for kind, form in forms.items():
        ids = {form["labels"][h] for h in headings if h in form["labels"]}
        if headings <= set(form["labels"]) and form["required"] <= ids:
            key = (len(form["required"]), len(headings))
            if key > best_key:
                best, best_key = kind, key
    return best


def parse_fields(body: str, form: dict) -> dict[str, str]:
    values, duplicates = {}, []
    for heading, text in split_sections(body, duplicates).items():
        field_id = form["labels"].get(heading)
        if field_id is None:
            continue
        if clean(text).casefold() in NO_RESPONSE:
            text = ""
        values[field_id] = text
    if any(d in form["labels"] for d in duplicates):
        raise SubmissionError("Lomakkeen otsikko esiintyy kahdesti (esim. rivi ”### …” kentän sisällä). Poista ylimääräinen "
                              "otsikko. / A form heading appears twice (for example a line starting with “###” inside "
                              "a field). Remove the extra heading.")
    return values


class Append(list):
    """Values to add to the existing list (the submitter wrote every line starting with '+')."""


BIBTEX_START_RE = re.compile(r"@(\w+)\s*[{(]")


def _bib_fields(body: str) -> dict[str, str]:
    """Top-level `name = {value}` / `name = "value"` / `name = 1990` pairs of one BibTeX entry body."""
    fields, i, n = {}, 0, len(body)
    while i < n:
        m = re.compile(r"\s*,?\s*([A-Za-z][\w-]*)\s*=\s*").match(body, i)
        if not m:
            i += 1
            continue
        name, i = m.group(1).lower(), m.end()
        if i < n and body[i] == "{":
            depth, j = 0, i
            while j < n:
                depth += (body[j] == "{") - (body[j] == "}")
                j += 1
                if depth == 0:
                    break
            value, i = body[i + 1:j - 1], j
        elif i < n and body[i] == '"':
            j = body.find('"', i + 1)
            j = n if j < 0 else j
            value, i = body[i + 1:j], j + 1
        else:
            m2 = re.compile(r"[^,}]*").match(body, i)
            value, i = m2.group(0), m2.end()
        fields[name] = re.sub(r"\s+", " ", re.sub(r"[{}]", "", value).replace("\\&", "&").replace("~", " ")).strip()
    return fields


def bibtex_to_reference(text: str) -> tuple[str, list[str]]:
    """Replace every BibTeX entry in `text` by a one-line reference; returns (rest of the text, references)."""
    refs, rest, pos = [], [], 0
    for m in BIBTEX_START_RE.finditer(text):
        if m.start() < pos:
            continue
        depth, j, opener = 0, m.end() - 1, text[m.end() - 1]
        closer = "}" if opener == "{" else ")"
        while j < len(text):
            depth += (text[j] == opener) - (text[j] == closer)
            j += 1
            if depth == 0:
                break
        else:
            continue                                         # unbalanced: leave the text alone
        body = text[m.end():j - 1]
        f = _bib_fields(body.split(",", 1)[1] if "," in body else "")
        if not f.get("title"):
            continue
        authors = []
        for a in re.split(r"\s+and\s+", f.get("author", "")):
            if "," in a:
                last, first = (x.strip() for x in a.split(",", 1))
            else:
                bits = a.split()
                last, first = (bits[-1], " ".join(bits[:-1])) if bits else ("", "")
            initials = "".join(w[0] for w in re.split(r"[\s.-]+", first) if w)
            authors.append(f"{last} {initials}".strip())
        who = ", ".join(authors[:6]) + (" et al." if len(authors) > 6 else "")
        venue = f.get("journal") or f.get("booktitle") or f.get("publisher") or ""
        vol = f.get("volume", "") + (f"({f['number']})" if f.get("number") else "")
        loc = (vol + (":" if vol and f.get("pages") else "") + f.get("pages", "").replace("--", "–")) if (vol or f.get("pages")) else ""
        ref = f"{who} ({f['year']}). " if who and f.get("year") else (f"{who}. " if who else (f"({f['year']}). " if f.get("year") else ""))
        ref += f["title"].rstrip(".") + "."
        if venue:
            ref += f" {venue}" + (f" {loc}" if loc else "") + "."
        if f.get("doi"):
            ref += " doi:" + re.sub(r"^https?://(?:dx\.)?doi\.org/", "", f["doi"])
        elif f.get("url"):
            ref += " " + f["url"]
        refs.append(ref)
        rest.append(text[pos:m.start()])
        pos = j
    rest.append(text[pos:])
    return "".join(rest), refs


def split_values(text: str, field_name: str) -> list[str]:
    """Several values: one per line (and ';' separates too, except in sources)."""
    bib_refs: list[str] = []
    if field_name == "sources" and "@" in text:             # BibTeX entries pasted as they are
        text, bib_refs = bibtex_to_reference(text)
    text = to_plain(text)                                    # full-width ； ， from CJK input methods, PDF ligatures …
    text = re.sub(r"(?<=\w)-[ \t]*\n[ \t]*(?=[a-zäöå])", "", text)   # words hyphenated at a line break in a PDF
    out = list(bib_refs)
    for line in text.split("\n"):
        line = re.sub(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)", "", line)  # strip list bullets
        parts = line.split(";")
        out += [clean(p) for p in parts if clean(p)]
    if field_name == "sources":
        out = [normalize_source(v) for v in out]
    seen, unique = set(), []
    for v in out:
        if fold(v) not in seen and clean(v).casefold() not in NO_RESPONSE:
            seen.add(fold(v))
            unique.append(v)
    if len(unique) > MAX_LIST_ITEMS:
        raise SubmissionError(f"Kentässä on liian monta arvoa (enintään {MAX_LIST_ITEMS}) / Too many values in one "
                              f"field (at most {MAX_LIST_ITEMS})")
    return unique


def field_value(name: str, raw: str, allow_plus: bool = True):
    raw = raw.strip()
    if raw in CLEAR:
        return None  # explicit clear
    if name in LIST_FIELDS:
        lines = [l for l in raw.split("\n") if l.strip()]
        plus = [l for l in lines if l.lstrip().startswith("+")] if allow_plus else []
        if plus and len(plus) != len(lines):
            raise SubmissionError(
                f"Kentässä ({name}) osa riveistä alkaa +-merkillä ja osa ei. Käytä + joka rivillä "
                f"(lisää nykyisten perään) tai ei yhdelläkään (korvaa koko lista). / In the {name} "
                f"field some lines start with '+' and some do not. Start every line with '+' "
                f"(add to the existing values) or none (replace the whole list).")
        if plus:
            return Append(split_values("\n".join(l.lstrip()[1:] for l in lines), name))
        return split_values(raw, name)
    if name == "note" and raw.startswith("+"):
        raw = raw[1:].strip()
    if len(raw) > MAX_DEFINITION:
        raise SubmissionError(f"Teksti on liian pitkä (enintään {MAX_DEFINITION} merkkiä) / The text is too long "
                              f"(at most {MAX_DEFINITION} characters)")
    return raw


def form_url(template: str, **params: str) -> str:
    """Link to a prefilled issue form, if the repository is known (GitHub Actions sets it)."""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not repo:
        return ""
    query = urllib.parse.urlencode({"template": template, **params})
    return f"https://github.com/{repo}/issues/new?{query}"


def suggestion_text(ws: "Workspace", ref: str, strict: bool = False) -> str:
    ids = ws.index.suggest(ref, strict=strict)
    if not ids:
        return ""
    labels = [ws.terms[i].label for i in ids]
    names = ", ".join(f"“{l}”" + (f" ({i})" if labels.count(l) > 1 else "") for l, i in zip(labels, ids))
    return f" Tarkoititko / Did you mean: {names}?"


# --------------------------------------------------------------------------- change set

@dataclass
class Change:
    action: str          # add | update | delete
    term_id: str
    label: str
    before: dict | None = None
    after: dict | None = None


@dataclass
class Result:
    kind: str
    changes: list[Change] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    report: Report = field(default_factory=Report)
    reason: str = ""                                   # free-text reason / description from the form
    flags: list[str] = field(default_factory=list)     # screening findings for reviewers
    hints: list[str] = field(default_factory=list)     # friendly improvement hints for the submitter (style, copying, sources)
    skipped: list[str] = field(default_factory=list)   # bulk rows that changed nothing or were skipped
    credit: str = ""                                   # how the submitter will be credited (shown to the reviewer)
    queued: bool = False                               # refused only because the board has too many open submissions


def beginner_notes(change: Change) -> list[str]:
    """Quiet hints for typical beginner mistakes; the board sees them in the PR, the submitter in the comment."""
    after, before = change.after or {}, change.before or {}
    out, label = [], change.label
    for f in after.get("finnish", []):
        if f in before.get("finnish", []):
            continue
        if fold(f) in {fold(e) for e in after.get("english", [])}:
            out.append(f"Suomennos ”{f}” on sama kuin englanninkielinen nimi (termi ”{label}”). Käytetäänkö sitä "
                       f"oikeasti suomessa? / The Finnish “{f}” equals the English name of “{label}”. Is it really used in Finnish?")
        if "," in f and len(f) < 80:
            out.append(f"Suomennos ”{f}” sisältää pilkun. Jos kyseessä on kaksi vastinetta, kirjoita ne eri riveille. / "
                       f"The Finnish “{f}” contains a comma; if these are two translations, put them on separate lines.")
        if re.search(r"(?i)google|translate|deepl|chatgpt", f):
            out.append(f"Suomennos ”{f}” näyttää konekäännökseltä. Lähde? / The Finnish “{f}” looks machine-translated. Source?")
    for src in after.get("sources", []):
        if src in before.get("sources", []):
            continue
        if not re.search(r"https?://|10\.\d{4,9}/|PMID|ISBN|\d{4}|\b(?:s|p|pp|sivu|sivut|page)\.?\s*\d+", src, re.I):
            out.append(f"Lähteestä ”{src[:60]}” ei löytynyt linkkiä, DOI:ta, PMID:tä eikä vuosilukua, joten sen tarkistaminen on vaikeaa "
                       f"(termi ”{label}”). Lisää tarkempi lähde (esim. painos ja vuosi), jos voit. / The reference “{src[:60]}” has no link, DOI, "
                       f"PMID or year, so it is hard to check (“{label}”). Please add a more specific reference (e.g. edition and year).")
    bf, af = before.get("finnish") or [], after.get("finnish") or []
    if change.action == "update" and bf != af and {fold(x) for x in bf} == {fold(x) for x in af}:
        out.append(f"Termin ”{label}” suomennokset pysyvät samoina, vain järjestys muuttuu: ensimmäiseksi tulee ”{af[0]}”. / "
                   f"The Finnish translations of “{label}” stay the same; only the order changes: “{af[0]}” comes first.")
    if change.action == "update" and before.get("finnish") and not after.get("finnish"):
        out.append(f"Termille ”{label}” ei jää yhtään suomennosta; se siirtyy odottamaan suomennosta. / “{label}” will have no Finnish "
                   f"translation left and moves to the list of terms waiting for one.")
    old_first = (before.get("finnish") or [None])[0]
    new_first = (after.get("finnish") or [None])[0]
    if change.action == "update" and old_first and new_first and fold(old_first) != fold(new_first):
        out.append(f"Termin ”{label}” ensisijainen suomennos vaihtuu: ”{old_first}” → ”{new_first}”. Tarkista perustelu ja lähde. / "
                   f"The preferred Finnish translation of “{label}” changes: “{old_first}” → “{new_first}”. Check the reason and source.")
    return out


class Workspace:
    """In-memory copy of the dictionary that collects changes before writing them."""

    def __init__(self, terms_dir: Path = TERMS_DIR):
        self.terms_dir = terms_dir
        self.terms = load_terms(terms_dir)
        self.original = {k: Term(k, copy.deepcopy(v.data)).normalized() for k, v in self.terms.items()}
        self.deleted: set[str] = set()
        self.changes: dict[str, Change] = {}
        self.notes: list[str] = []
        self.warnings: list[str] = []
        self.baseline_errors = set(validate(self.terms).errors)
        self.orig_index = Index({k: Term(k, copy.deepcopy(v)) for k, v in self.original.items()})
        self._index = None
        self.touched: dict[str, int] = {}
        self.skipped: list[str] = []      # term id -> description of the row that first changed it

    @property
    def index(self) -> Index:
        if self._index is None:
            self._index = Index(self.terms)
        return self._index

    def _dirty(self) -> None:
        self._index = None

    def candidates(self, ref: str) -> list[str]:
        """Entries a reference could mean. Falls back to the dictionary as it was before this
        submission, so that a later row can still find a term an earlier row renamed."""
        hits = self.index.candidates(ref, extra_names=True)
        if not hits:
            hits = [i for i in self.orig_index.candidates(ref, extra_names=True) if i in self.terms]
        return hits

    def resolve(self, ref: str) -> str:
        if len(clean(ref)) > MAX_REF_LEN:
            raise SubmissionError(f"Viite on liian pitkä (enintään {MAX_REF_LEN} merkkiä) / The reference is too long")
        hits = self.candidates(ref)
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            names = ", ".join(f"“{self.terms[i].label}” ({i})" for i in hits)
            raise SubmissionError(f"“{clean(ref)}” sopii useaan termiin, anna tunniste (id) / matches "
                                  f"several entries, please give the identifier: {names}")
        raise SubmissionError(f"Termiä ei löytynyt / Term not found: “{clean(ref)}”."
                              + suggestion_text(self, ref))

    def canonical_refs(self, refs: list[str], self_id: str | None = None) -> list[str]:
        """Rewrite references that match exactly one entry (by English or Finnish name,
        abbreviation or id) to that entry's main English term. Others are kept as written
        until finalize(), because a bulk table may add the target in a later row."""
        idx, out = self.index, []
        for ref in refs:
            if len(ref) > MAX_REF_LEN:
                continue
            hits = idx.candidates(ref, extra_names=True)
            if len(hits) == 1:
                if hits[0] != self_id:
                    out.append(self.terms[hits[0]].label)
            else:
                out.append(ref)
        seen, unique = set(), []
        for r in out:
            if fold(r) not in seen:
                seen.add(fold(r))
                unique.append(r)
        return unique

    def finalize(self) -> None:
        """Links to terms that do not exist are left out (with a note), never block a submission."""
        self._dirty()
        idx = self.index
        for term_id in list(self.changes):
            term = self.terms.get(term_id)
            if term is None or not term.data.get("see_also"):
                continue
            kept = []
            for ref in term.data["see_also"]:
                hits = idx.candidates(ref, extra_names=True)
                if len(hits) == 1 and hits[0] != term_id:
                    kept.append(self.terms[hits[0]].label)
                elif len(hits) > 1:
                    names = ", ".join(self.terms[i].label for i in hits)
                    self.warnings.append(f"Linkki ”{ref}” termille ”{term.label}” on monitulkintainen ({names}), joten se "
                                         f"jätettiin pois. / The link “{ref}” on “{term.label}” is ambiguous ({names}) "
                                         f"and was left out.")
                elif not hits:
                    new_url = form_url("1-new-term.yml", english=ref)
                    self.warnings.append(
                        f"Linkki ”{ref}” termille ”{term.label}” jätettiin pois, koska sanakirjassa ei ole vielä "
                        f"sellaista termiä.{suggestion_text(self, ref, strict=True)} Ehdota termi ensin uutena"
                        f"{f' ({new_url})' if new_url else ''} ja lisää linkki sen jälkeen. / The link “{ref}” on "
                        f"“{term.label}” was left out because that term is not in the dictionary yet. Suggest it as a "
                        f"new term first and add the link afterwards.")
            if kept != term.data["see_also"]:
                if kept:
                    term.data["see_also"] = kept
                else:
                    term.data.pop("see_also", None)
                self._record("update" if term_id in self.original else "add", term_id, term.label)
        # an edit whose only effect was a dropped link changes nothing: forget it
        for term_id, change in list(self.changes.items()):
            if change.action != "update" or term_id not in self.terms:
                continue
            before = {k: v for k, v in self.original[term_id].items() if k != "contributors"}
            after = {k: v for k, v in self.terms[term_id].normalized().items() if k != "contributors"}
            if before == after:
                self.terms[term_id] = Term(term_id, copy.deepcopy(self.original[term_id]))
                del self.changes[term_id]

    def duplicate_warnings(self, term_id: str) -> list[str]:
        """Hints for reviewers: spelling variants of existing terms and shared Finnish names."""
        term, out = self.terms[term_id], []
        for other in self.terms.values():
            if other.id == term_id:
                continue
            same_en = {loose_key(n) for n in term.english} & {loose_key(n) for n in other.english}
            if same_en:
                out.append(f"Termi ”{term.label}” näyttää kirjoitusasun vaihtoehdolta termille ”{other.label}”. Onko "
                           f"kyseessä kaksoiskappale? / “{term.label}” looks like a spelling variant of “{other.label}”. "
                           f"Is it a duplicate?")
            shared = {fold(f) for f in term.finnish} & {fold(f) for f in other.finnish}
            if shared:
                name = next(f for f in term.finnish if fold(f) in shared)
                out.append(f"Suomennos ”{name}” on jo termillä ”{other.label}”. Tarkista, ettei kyseessä ole "
                           f"kaksoiskappale. / The Finnish “{name}” is already used by “{other.label}”. Check that they "
                           f"are not duplicates.")
        return out

    def find_by_english(self, names: list[str]) -> str | None:
        idx = self.index
        for name in names:
            hits = idx.by_name.get(fold(clean(name)), set()) or {
                i for i in self.orig_index.by_name.get(fold(clean(name)), set()) if i in self.terms}
            if hits:
                return sorted(hits)[0]
        return None

    def _record(self, action: str, term_id: str, label: str):
        prev = self.changes.get(term_id)
        before = self.original.get(term_id)
        after = None if action == "delete" else self.terms[term_id].normalized()
        if prev and prev.action == "add":
            action = "add" if action != "delete" else None
        if action is None:
            self.changes.pop(term_id, None)
            return
        self.changes[term_id] = Change(action, term_id, label, before, after)

    def add(self, values: dict, contributor: dict | None, today: str) -> str:
        english = values.get("english") or []
        if not english:
            raise SubmissionError("Englanninkielinen termi puuttuu / English term is missing")
        existing = self.find_by_english(english)
        if existing:
            add_link = form_url("2-add-to-term.yml", term=existing)
            edit_link = form_url("3-edit-term.yml", term=existing)
            raise SubmissionError(
                f"Termi “{english[0]}” on jo sanakirjassa ({existing}). Lisää siihen vastine, lähde tai linkki "
                f"lomakkeella ”Lisää termiin tietoa”{f' ({add_link})' if add_link else ''} (mitään ei korvata), "
                f"tai korjaa sitä muokkauslomakkeella{f' ({edit_link})' if edit_link else ''}. / "
                f"The term already exists ({existing}). To add a translation, reference or link use “Add to a "
                f"term” (nothing is replaced){f' ({add_link})' if add_link else ''}; to correct it use the edit "
                f"form{f' ({edit_link})' if edit_link else ''}.")
        term_id = unique_id(english[0], set(self.terms) | self.deleted)
        data = {k: list(v) if isinstance(v, list) else v
                for k, v in values.items() if k in EDITABLE_FIELDS and v}
        if data.get("see_also"):
            data["see_also"] = self.canonical_refs(data["see_also"])
        data["added"] = today
        term = Term(term_id, data)
        add_contributor(term, contributor)
        self.terms[term_id] = term
        if self._index is not None:        # keep the lookup index current without rebuilding it
            self._index._add(term_id, term_id)
            for name in term.english:
                self._index._add(name, term_id)
        self._record("add", term_id, term.label)
        self.warnings += self.duplicate_warnings(term_id)
        return term_id

    def update(self, term_id: str, values: dict, contributor: dict | None) -> bool:
        self._dirty()
        term = self.terms[term_id]
        before = term.normalized()
        replaced: set[str] = set()
        for key, val in values.items():
            if key not in EDITABLE_FIELDS:
                continue
            if val is None:
                term.data.pop(key, None)
            elif val not in ("", []):
                if isinstance(val, Append):
                    have = list(term.data.get(key, []))
                    val = have + [v for v in val if fold(v) not in {fold(h) for h in have}]
                else:
                    replaced.add(key)
                if key == "see_also":
                    val = self.canonical_refs(list(val), term_id)
                    if [fold(v) for v in val] == [fold(v) for v in term.data.get(key, [])]:
                        continue  # same references, only capitalisation differs
                term.data[key] = list(val) if isinstance(val, list) else val
        self._dirty()
        if term.normalized() == before:
            return False
        add_contributor(term, contributor)
        self._record("update", term_id, term.label)
        self._note_losses(term_id, before, term.normalized(), replaced)
        if term.label != (before.get("english") or [term_id])[0]:
            self._rename_refs(term_id, before.get("english", []), term.label)
        if set(term.finnish) - set(before.get("finnish", [])):
            self.warnings += [w for w in self.duplicate_warnings(term_id) if "Suomennos" in w]
        return True

    def _note_losses(self, term_id: str, before: dict, after: dict, replaced: set[str]) -> None:
        """Tell reviewers (and the submitter) what a replacement removed, so nothing vanishes silently."""
        label = (before.get("english") or [term_id])[0]
        for key in replaced:
            old, new = before.get(key), after.get(key)
            fi_name, en_name = FIELD_NAMES.get(key, (key, key))
            if isinstance(old, list):
                lost = [v for v in old if fold(v) not in {fold(x) for x in (new or [])}]
                if lost and key != "english":
                    items = "; ".join(f"”{v}”" for v in lost)
                    self.notes.append(f"Termiltä ”{label}” poistuu {fi_name} {items}. / Removed from “{label}” "
                                      f"({en_name}): {items}.")
            elif old and new != old:
                self.notes.append(f"Termin ”{label}” {fi_name} korvataan uudella tekstillä. / The {en_name} of "
                                  f"“{label}” is replaced by new text.")
        gone = [n for n in before.get("english", []) if fold(n) not in {fold(x) for x in after.get("english", [])}]
        if gone:
            items = "; ".join(f"”{v}”" for v in gone)
            self.notes.append(f"Termin ”{label}” englanninkielinen nimi {items} poistuu eikä löydy enää haulla. Lisää se "
                              f"synonyymiksi, jos haluat säilyttää sen. / The English name {items} of “{label}” is removed "
                              f"and will no longer be searchable. Keep it as a synonym line if you want to.")

    def _rename_refs(self, term_id: str, old_names: list[str], new_label: str) -> None:
        """The main English name changed: keep other entries' 'see also' links pointing here."""
        old = {fold(clean(n)) for n in old_names} | {term_id}
        for other in self.terms.values():
            refs = other.data.get("see_also") or []
            if other.id == term_id or not any(fold(clean(r)) in old for r in refs):
                continue
            new, seen = [], set()
            for r in refs:
                r = new_label if fold(clean(r)) in old else r
                if fold(r) not in seen:
                    seen.add(fold(r))
                    new.append(r)
            other.data["see_also"] = new
            self.notes.append(f"Termin ”{other.label}” linkki päivitettiin uuteen nimeen ”{new_label}”. / The link in "
                              f"“{other.label}” now points to the new name “{new_label}”.")
            self._record("update", other.id, other.label)

    def delete(self, term_id: str) -> None:
        self._dirty()
        label = self.terms[term_id].label
        names = {fold(n) for n in self.terms[term_id].english} | {term_id}
        del self.terms[term_id]
        self.deleted.add(term_id)
        # drop references to the removed term from other entries
        for other in self.terms.values():
            refs = other.data.get("see_also", [])
            kept = [r for r in refs if fold(clean(r)) not in names]
            if len(kept) != len(refs):
                other.data["see_also"] = kept
                self.notes.append(f"Termistä ”{other.label}” poistettiin viittaus termiin ”{label}”, koska se poistuu. / "
                                  f"The link from “{other.label}” to “{label}” was removed because that term is deleted.")
                self._record("update", other.id, other.label)
        self._record("delete", term_id, label)

    def drop(self, term_id: str) -> None:
        """Forget this submission's changes to one term (used to skip rows that fail validation in partial mode)."""
        change = self.changes.pop(term_id, None)
        if change is None:
            return
        old_label = (self.original.get(term_id, {}).get("english") or [term_id])[0]
        new_label = self.terms[term_id].label if term_id in self.terms else old_label
        if change.action == "add":
            self.terms.pop(term_id, None)
        else:
            self.terms[term_id] = Term(term_id, copy.deepcopy(self.original[term_id]))
            self.deleted.discard(term_id)
        if new_label != old_label:                       # a rename was undone: point the other terms' links back
            for other in list(self.terms.values()):
                refs = other.data.get("see_also") or []
                if other.id == term_id or new_label not in refs:
                    continue
                other.data["see_also"] = [old_label if r == new_label else r for r in refs]
                if other.id in self.original and other.normalized() == self.original[other.id]:
                    self.changes.pop(other.id, None)
                    self.terms[other.id] = Term(other.id, copy.deepcopy(self.original[other.id]))
        labels = {old_label, new_label, term_id}
        self.notes = [n for n in self.notes if not any(f"”{l}”" in n or f"“{l}”" in n for l in labels)]
        self.warnings = [w for w in self.warnings if not any(f"”{l}”" in w or f"“{l}”" in w for l in labels)]
        self._dirty()

    def write(self) -> None:
        for term_id in self.deleted:
            path = term_path(term_id, self.terms_dir)
            if path.exists():
                path.unlink()
        for change in self.changes.values():
            if change.action != "delete":
                save_term(self.terms[change.term_id], self.terms_dir)

    def result(self, kind: str) -> Result:
        self.finalize()
        report = validate(self.terms)
        changed = set(self.changes)
        # Only block on errors that concern the submitted entries; pre-existing
        # problems elsewhere are the maintainers' job.
        relevant = [e for e in report.errors if e not in self.baseline_errors
                    or e.split(".yaml", 1)[0] in changed]
        model_warnings = []
        for w in report.warnings:
            tid = w.split(".yaml", 1)[0]
            if tid not in changed or tid not in self.terms:
                continue
            if "needs translation" in w and kind == "bulk":
                continue                      # bulk rows get their own, row-numbered warning
            if "needs translation" in w:
                lab = self.terms[tid].label
                w = (f"Termillä ”{lab}” ei ole vielä suomennosta; se jää odottamaan suomennosta. / “{lab}” has no "
                     f"Finnish translation yet; it will wait for one.")
            model_warnings.append(w)
        rep = Report(relevant, model_warnings + list(dict.fromkeys(self.warnings)))
        order = {"add": 0, "update": 1, "delete": 2}
        changes = sorted(self.changes.values(), key=lambda c: (order[c.action], c.label.casefold()))
        findings: list[tuple] = []
        for c in changes:
            findings += screening.screen_findings(c.before, c.after, c.label)
        flags = screening.aggregate(findings, MAX_FLAGS)
        for c in changes:
            self.notes += beginner_notes(c)
        deletions = sum(1 for c in changes if c.action == "delete")
        if deletions > 5 or deletions > 0.02 * max(len(self.original), 1):
            flags.insert(0, f"Massapoisto: {deletions} termiä poistuu / Mass deletion: {deletions} terms are removed")
        hint_words = ("viestittelyltä", "Wikipedia-viittaus", "hyvin pitkä", "sosiaalisen median", "pilkku", "isoin kirjaimin", "näyttää suomelta")
        hints = [f.split(" / ")[0] for f in flags if any(w in f for w in hint_words)]
        return Result(kind, changes, list(dict.fromkeys(self.notes)), rep, flags=flags[:MAX_FLAGS], hints=hints[:5],
                      skipped=self.skipped[:200])


# --------------------------------------------------------------------------- tables (CSV / TSV)

HEADER_ALIASES = {
    "action": "action", "toiminto": "action", "op": "action",
    "id": "id", "tunniste": "id",
    "english": "english", "englanti": "english", "en": "english",
    "finnish": "finnish", "suomi": "finnish", "fi": "finnish",
    "abbrev": "abbrev", "abbreviation": "abbrev", "lyhenne": "abbrev",
    "definition": "definition", "määritelmä": "definition", "definition_fi": "definition",
    "definition_en": "definition_en", "määritelmä_en": "definition_en",
    "note": "note", "käyttöhuomautus": "note", "huomautus": "note", "usage note": "note",
    "see_also": "see_also", "see-also": "see_also", "katso myös": "see_also", "katso_myös": "see_also",
    "sources": "sources", "lähteet": "sources", "source": "sources",
    # other languages: kept as a usage note ("SV: …", "Lat.: …") because the dictionary has no field for them
    "ruotsi": "_sv", "svenska": "_sv", "swedish": "_sv", "sv": "_sv",
    "latina": "_la", "latin": "_la", "lat": "_la", "la": "_la",
    # columns present in the full CSV export; ignored on import
    "contributors": "_ignore", "tekijät": "_ignore", "added": "_ignore", "lisätty": "_ignore",
}
ACTION_ALIASES = {"": "", "add": "add", "new": "add", "lisää": "add", "update": "update",
                  "edit": "update", "muokkaa": "update", "päivitä": "update",
                  "delete": "delete", "remove": "delete", "poista": "delete"}


def decode_bytes(raw: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise SubmissionError("Tiedoston merkistöä ei tunnistettu (käytä UTF-8) / Unknown file encoding (use UTF-8)")


def _accepted_headers() -> str:
    names: dict[str, list[str]] = {}
    for alias, field_id in HEADER_ALIASES.items():
        if field_id != "_ignore":
            names.setdefault(field_id, []).append(alias)
    names.pop("_sv", None); names.pop("_la", None)
    return "; ".join(f"{k}: {', '.join(v)}" for k, v in names.items()) + \
        "; ruotsi/swedish/sv and latina/latin/lat (kirjataan käyttöhuomautukseen / stored in the usage note)"


IGNORED_HEADERS = {"comment", "comments", "kommentti", "kommentit", "notes", "huomio", "huomiot",
                   "muistiinpano", "muistiinpanot", "#", "no", "nro"}


def read_table(text: str) -> list[dict[str, str]]:
    text = to_plain(text).lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip("\n ")
    # Strip a markdown code fence if the user wrapped the table in one.
    text = re.sub(r"^```[\w-]*\n|\n```$", "", text).strip()
    if not text:
        raise SubmissionError("Taulukko on tyhjä / The table is empty")
    lines = text.split("\n")
    if any(len(l) > 20000 for l in lines):
        raise SubmissionError("Taulukon rivi on liian pitkä / A table row is too long")
    try:
        if lines[0].lstrip().startswith("|"):          # markdown pipe table: | a | b |
            rows_raw, numbers = [], []
            for n_line, line in enumerate(lines, 1):
                if len(line) < 500 and set(line) <= set(" \t|:-") and "-" in line:
                    continue                             # |---|---| separator
                rows_raw.append([c.strip() for c in line.strip().strip("|").split("|")])
                numbers.append(n_line)
            keep = [i for i, r in enumerate(rows_raw) if any(c for c in r)]
            rows, numbers = [rows_raw[i] for i in keep], [numbers[i] for i in keep]
        else:
            first = lines[0]
            delimiter = max(["\t", ";", ","], key=first.count)
            reader = csv.reader(io.StringIO(text), delimiter=delimiter)
            rows, numbers, prev = [], [], 0
            for r in reader:                             # remember the line each record starts on, blank lines included
                start, prev = prev + 1, reader.line_num
                if any(c.strip() for c in r):
                    rows.append(r)
                    numbers.append(start)
    except csv.Error as exc:
        raise SubmissionError(f"Taulukkoa ei voitu lukea ({exc}). Tarkista lainausmerkit. / The table could not be "
                              f"read ({exc}). Check the quotation marks.")
    if not rows:
        raise SubmissionError("Taulukko on tyhjä / The table is empty")
    header = []
    for h in rows[0]:
        key = h.strip().casefold()
        header.append("_ignore" if key in IGNORED_HEADERS else HEADER_ALIASES.get(key))
    unknown = [h for h, n in zip(rows[0], header) if n is None and h.strip()]
    if unknown:
        raise SubmissionError("Tuntemattomat sarakkeet / Unknown columns: " + ", ".join(f"“{u}”" for u in unknown)
                              + ".\nSallitut otsikot / Accepted headers:\n" + _accepted_headers())
    if "english" not in header and "id" not in header:
        raise SubmissionError("Taulukosta puuttuu 'english'-sarake / The table needs an 'english' column. "
                              "Accepted headers:\n" + _accepted_headers())
    if len(rows) - 1 > MAX_BULK_ROWS:
        raise SubmissionError(f"Liikaa rivejä (max {MAX_BULK_ROWS}) / Too many rows")
    out = []
    for r in rows[1:]:
        # undo the apostrophe our CSV export adds in front of cells that start with = + - @
        r = [re.sub(r"^'(?=[=+\-@])", "", c) for c in r]
        row = {h: (r[i] if i < len(r) else "") for i, h in enumerate(header) if h and h != "_ignore"}
        row["_row"] = str(numbers[len(out) + 1])
        extra = [c for c in r[len(header):] if c.strip()]
        if extra:
            row["_ragged"] = str(len(extra))
        out.append(row)
    return out


def apply_table(ws: Workspace, rows: list[dict[str, str]], contributor: dict | None,
                today: str, partial: bool = False) -> list[str]:
    """Apply table rows to the workspace. With partial=True a failing row is skipped (and reported
    as a warning) instead of blocking the whole table."""
    errors = []
    seen_new: dict[str, int] = {}
    for n, row in enumerate(rows, start=2):  # row 1 is the header
        n = int(row.get("_row") or n)               # the line of the pasted table, blank lines counted
        try:
            if row.get("_ragged"):
                ws.warnings.append(f"Rivillä {n} on {row['_ragged']} ylimääräistä solua, jotka ohitettiin. Onko arvossa "
                                   f"puolipiste ilman lainausmerkkejä? / Row {n} has {row['_ragged']} extra cell(s) that "
                                   f"were ignored. Is there an unquoted semicolon inside a value?")
            action = ACTION_ALIASES.get(row.get("action", "").strip().casefold())
            if action is None:
                raise SubmissionError(f"tuntematon action “{row.get('action')}”")
            values = {}
            extra_names = [f"{tag}: {clean(row.get(col, ''))}" for col, tag in (("_sv", "SV"), ("_la", "Lat."))
                           if clean(row.get(col, ""))]
            if extra_names:
                base_note = (row.get("note") or "").strip()
                row = {**row, "note": (base_note + " " if base_note and base_note not in CLEAR else "") + "; ".join(extra_names)}
            for key in EDITABLE_FIELDS:
                raw = (row.get(key) or "").strip()
                if not raw:
                    continue
                if raw in CLEAR:
                    values[key] = None
                elif key in LIST_FIELDS:
                    adding = raw.startswith("+")          # "+ a; b" adds to the existing values
                    items = [normalize_source(v) if key == "sources" else clean(v)
                             for v in (raw[1:] if adding else raw).split(";") if clean(v)]
                    if len(items) > MAX_LIST_ITEMS:
                        raise SubmissionError(f"liian monta arvoa solussa / too many values in a cell ({key})")
                    limit = 1000 if key == "sources" else 200
                    longest = max((len(v) for v in items), default=0)
                    if longest > limit:
                        raise SubmissionError(f"sarake ”{key}”: arvo on liian pitkä (enintään {limit} merkkiä, nyt {longest}) / "
                                              f"column “{key}”: a value is too long (at most {limit} characters, now {longest})")
                    values[key] = Append(items) if adding else items
                else:
                    if len(raw) > MAX_DEFINITION:
                        raise SubmissionError(f"teksti on liian pitkä / the text is too long ({key})")
                    values[key] = raw
            ref = (row.get("id") or "").strip()
            target = None
            if ref:
                target = ws.resolve(ref)
            elif values.get("english"):
                name = values["english"][0]
                target = ws.find_by_english(values["english"][:1])
                if not target and action in ("update", "delete"):
                    hits = ws.candidates(name)         # abbreviations and Finnish names, also of rows added earlier
                    target = hits[0] if len(hits) == 1 else None
                if target and fold(clean(name)) != fold(ws.terms[target].label):
                    ws.warnings.append(
                        f"Rivi {n}: ”{name}” on termin ”{ws.terms[target].label}” synonyymi tai lyhenne, joten rivi "
                        f"päivittää sitä termiä. / Row {n}: “{name}” is a synonym or abbreviation of "
                        f"“{ws.terms[target].label}”, so this row updates that entry.")
            if not action:
                action = "update" if target else "add"
            if target and target in ws.touched and ws.touched[target] != n:
                earlier = ws.touched[target]
                if action == "add":
                    raise SubmissionError(f"”{values.get('english', ['?'])[0]}” on jo määritelty rivillä {earlier} / "
                                          f"is already defined on row {earlier} of your table")
                ws.warnings.append(f"Rivi {n} muuttaa samaa termiä (”{ws.terms[target].label}”) kuin rivi {earlier}. "
                                   f"Myöhempi rivi voi ylikirjoittaa aiemman. / Row {n} changes the same entry "
                                   f"(“{ws.terms[target].label}”) as row {earlier}; the later row may overwrite the earlier one.")
            if action == "add":
                if target:
                    raise SubmissionError(f"”{values['english'][0]}” on jo sanakirjassa / already exists in the dictionary")
                if not values.get("english"):
                    raise SubmissionError("englanninkielinen termi puuttuu / the English term is missing")
                new_id = ws.add(values, contributor, today)
                ws.touched[new_id] = n
                if not values.get("finnish"):
                    ws.warnings.append(f"Rivillä {n} (”{values['english'][0]}”) ei ole suomennosta; termi jää odottamaan "
                                       f"käännöstä. / Row {n} (“{values['english'][0]}”) has no Finnish translation; it "
                                       f"will wait for one.")
            elif action == "update":
                if not target:
                    raise SubmissionError("päivitettävää termiä ei löytynyt / term to update not found")
                ws.touched.setdefault(target, n)
                if not ws.update(target, values, contributor):
                    ws.skipped.append(f"Rivi {n}: ”{ws.terms[target].label}” on jo sellainen kuin ehdotat, ei muutosta. / "
                                      f"Row {n}: “{ws.terms[target].label}” is already as proposed; no change.")
            else:
                if not target:
                    raise SubmissionError("poistettavaa termiä ei löytynyt / term to delete not found")
                ws.touched.setdefault(target, n)
                ws.delete(target)
        except SubmissionError as exc:
            if partial:
                ws.skipped.append(f"Rivi {n} ohitettiin / Row {n} skipped: {exc}")
            else:
                errors.append(f"Rivi / row {n}: {exc}")
    return errors


class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward the bot's token to another host when a download is redirected."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlparse(newurl).hostname != urllib.parse.urlparse(req.full_url).hostname:
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


def _opener():
    return urllib.request.build_opener(_SameHostRedirect)


def fetch_attachment(url: str, token: str | None = None) -> str:
    if not ATTACHMENT_RE.fullmatch(url) or ".." in url or re.search(r"%2e|%2f|%5c", url, re.I):
        raise SubmissionError("Liitteen osoite ei ole GitHubin liite / Not a GitHub attachment URL")
    req = urllib.request.Request(url, headers={"User-Agent": "dictionary-bot"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with _opener().open(req, timeout=30) as resp:
            raw = resp.read(MAX_DOWNLOAD + 1)
    except Exception as exc:  # noqa: BLE001 - report any download failure to the user
        raise SubmissionError(f"Liitteen lataus epäonnistui / Could not download attachment ({exc})")
    if len(raw) > MAX_DOWNLOAD:
        raise SubmissionError("Liite on liian suuri (max 2 MB) / Attachment too large")
    return decode_bytes(raw)


def table_text_from_field(text: str, token: str | None = None) -> str:
    """The bulk field may contain pasted cells or a link to an attached file."""
    links = re.findall(r"\((https://[^)\s]+)\)", text) or re.findall(r"https://\S+", text)
    attachments = [u for u in links if ATTACHMENT_RE.fullmatch(u)]
    if attachments:
        if not re.search(r"\.(csv|tsv|txt)(?:$|\?)", attachments[0], re.I) and "/files/" in attachments[0]:
            raise SubmissionError("Liitä CSV-tiedosto (.csv). Excel-tiedostot: tallenna CSV:nä tai "
                                  "kopioi solut suoraan. / Attach a .csv file, or copy-paste the cells.")
        return fetch_attachment(attachments[0], token)
    return text


# --------------------------------------------------------------------------- issue processing

def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name, "").strip()
    return min(int(value), 10_000) if value.isascii() and value.isdigit() and int(value) > 0 else default
SUSPECT_NAME_RE = re.compile(r"https?://|www\.|\b(?:hallitus|board|official|virallinen|admin|administrator|moderator|society|yhdistys)\b", re.I)


def submitter_flags(issue: dict, credit_name: str) -> list[str]:
    """Reviewer hints about the person: new account, first contribution, impersonating credit name."""
    flags = []
    if issue.get("author_association") in ("NONE", "FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR"):
        flags.append("Ensikertalainen ehdottaja / First-time submitter: tarkista sisältö huolella / review carefully")
    created = os.environ.get("AUTHOR_CREATED", "")
    if created:
        try:
            age = (_dt.datetime.now(_dt.timezone.utc) - _dt.datetime.fromisoformat(created.replace("Z", "+00:00"))).days
            if age < 30:
                flags.append(f"GitHub-tili on vain {age} päivää vanha / The GitHub account is only {age} days old")
        except ValueError:
            pass
    if credit_name and SUSPECT_NAME_RE.search(credit_name):
        flags.append(f"Kiitoksissa annettu nimi näyttää viralliselta tai sisältää linkin / The credit name looks official "
                     f"or contains a link: “{clean(credit_name)[:60]}”. Ehdottaja on / The submitter is "
                     f"@{(issue.get('user') or {}).get('login', '?')}")
    return flags


_N = r"[A-ZÅÄÖ][a-zåäö]+"
HETU_RE = re.compile(r"(?<!\d)\d{6}[-+A-FU-Yabcdefu-y]\s?\d{3}\s?[0-9A-FHJ-NPR-Yhj-npr-y](?![0-9A-Za-z])"
                    r"|(?<!\d)\d{6}\s\d{3}[A-FHJ-NPR-Yhj-npr-y](?![0-9A-Za-z])")
BIRTH_RE = re.compile(r"(?i)(?<![A-Za-z])(?:synt\.?|syntynyt|syntymäaika|syntymäpäivä|born|b\.|dob|date of birth)\s*:?\s*"
                      r"(?:\d{1,2}[./]\d{1,2}[./]\d{2,4}|(?:19|20)\d\d-\d{2}-\d{2}|(?:19|20)\d\d(?!\d))")
# A lower-case keyword followed by a capitalised name pair is a sentence about a person ("potilas Matti Meikäläinen");
# a capitalised keyword ("Patient Similarity Networks") is usually a title, so it only counts together with initials.
PATIENT_RE = re.compile(rf"\b(?:potilas|patient|asiakas|lapsi|Potilas|Asiakas|Lapsi)\W{{0,3}}(?:{_N}(?:-{_N})?\s+{_N}|{_N}\s+[A-ZÅÄÖ]\.|(?:[A-ZÅÄÖ]\.\s*){{1,2}}{_N}|(?:[A-ZÅÄÖ]\.\s?){{2,3}})"
                        rf"|\b(?:[Pp]otilas|[Pp]atient|[Aa]siakas|[Ll]apsi)\W{{0,3}}(?:{_N}\s+[A-ZÅÄÖ]\.|(?:[A-ZÅÄÖ]\.\s*){{1,2}}{_N}|(?:[A-ZÅÄÖ]\.\s?){{2,3}})")
INITIALS_RE = re.compile(r"\b(?:potilaa\w*|patient\w*|asiakka\w*|lapse\w*|probandi\w*|henkilö\w*)\s+(?:[A-ZÅÄÖ]\.\s*){1,3}(?![a-zåäö])"
                         r"|\b(?:[A-ZÅÄÖ]\.\s?){2,3}\s*(?:s\.|synt\.|b\.)")
EMAIL_RE = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,5}")
PHONE_RE = re.compile(r"(?<![\w.-])\+358[\s-]?\d{1,3}[\s-]?\d{3}[\s-]?\d{2,4}(?!\d)"
                      r"|(?<![\w.-])0(?:4\d|50)[\s-]?\d{3}[\s-]?\d{2,4}(?!\d)"
                      r"|(?i:puh\w{0,12}|tel\w{0,12}|gsm|phone|mobile)\.?[\s:]{0,5}\(?0\d{1,3}\)?[\s-]?\d{3}[\s-]?\d{2,4}(?!\d)")
HETU_WORD_RE = re.compile(r"(?i)(?:hetu|henkilötunnus|personbeteckning)\W{0,20}\d{6,}")


def personal_data_problem(values: dict) -> str | None:
    """The forms are public: refuse anything that looks like a personal identity number, a birth date, a named patient,
    an e-mail address or a phone number. The refusal quotes the suspicious text so that a false alarm can be fixed."""
    for text in values.values():
        if not isinstance(text, str):
            continue
        plain = unicodedata.normalize("NFKC", repair_homoglyphs(re.sub("[\u200b-\u200f\u2060\ufeff\u00ad]", "", text))[0])
        if len(plain) > 120_000:                       # bound the work: scan the beginning and the end
            plain = plain[:100_000] + " " + plain[-20_000:]
        for rx in (HETU_RE, HETU_WORD_RE, BIRTH_RE, PATIENT_RE, INITIALS_RE, EMAIL_RE, PHONE_RE):
            m = rx.search(plain)
            if m:
                frag = re.sub(r"\d", "•", m.group(0).strip()[:40])        # do not repeat a possible identity number
                return (f"Ehdotus näyttää sisältävän henkilötietoja (epäilyttävä kohta: ”{frag}”): henkilötunnus, syntymäaika, "
                        f"potilaan nimi tai nimikirjaimet, sähköpostiosoite tai puhelinnumero. Tämä sivu on julkinen, ja "
                        f"kirjoittamasi teksti on jo nähtävissä. Pelkkä muokkaus ei riitä, koska vanha teksti jää "
                        f"muutoshistoriaan: kirjoita tähän keskusteluun kommentti ja pyydä hallitusta poistamaan tämä ehdotus kokonaan; tee sen jälkeen uusi ehdotus, jossa on "
                        f"vain yleisiä termejä ja lähteitä. Jos kyseessä on virhehälytys (esim. lähdeviite), muokkaa tekstiä "
                        f"niin, ettei se muistuta henkilötietoa. / The submission seems to contain personal data (suspicious "
                        f"text: “{frag}”): an identity number, a birth date, a patient name or initials, an e-mail address or a "
                        f"phone number. This page is public and your text is already visible. Editing is not enough, because the "
                        f"old text stays in the history: write a comment here asking the board to delete this submission completely, then make a new one "
                        f"with only general terms and references. If this is a false alarm (e.g. a citation), reword the text.")
    return None


def _checked(issue: dict, needle: str) -> bool:
    """Is the checkbox whose label contains *needle* ticked in the issue body?"""
    for line in (issue.get("body") or "").splitlines():
        m = re.match(r"^\s*-\s*\[([ xX])\]\s*(.*)$", line)
        if m and needle in m.group(2).casefold():
            return m.group(1) in "xX"
    return False


def partial_requested(issue: dict) -> bool:
    return _checked(issue, "virheettömät rivit") or _checked(issue, "only the valid rows")


def no_credit_requested(issue: dict) -> bool:
    return _checked(issue, "älä lisää nimeäni") or _checked(issue, "do not credit me")


def _ascii_int(value: str) -> int | None:
    value = (value or "").strip()
    return int(value) if value.isascii() and value.isdigit() else None


def drop_invalid_entries(ws: "Workspace", result: "Result", kind: str) -> "Result":
    """Partial mode: skip the entries that fail validation and keep the rest."""
    for _ in range(5):
        if result.report.ok:
            break
        bad = {e.split(".yaml", 1)[0] for e in result.report.errors if ".yaml" in e}
        bad = {b for b in bad if b in ws.changes}
        if not bad:
            break
        for b in bad:
            label = ws.terms[b].label if b in ws.terms else b
            why = "; ".join(e.split(": ", 1)[-1] for e in result.report.errors if e.startswith(b + ".yaml"))[:120]
            ws.skipped.append(f"Termi ”{label[:40]}” ohitettiin, koska se ei läpäissyt tarkistusta ({why}) / “{label[:40]}” was skipped because it "
                              f"failed validation ({why})")
            ws.drop(b)
        result = ws.result(kind)
    return result


def extend_term(ws: "Workspace", target: str, values: dict, contributor: dict | None) -> None:
    """Add information to an existing term without replacing anything (list values are appended, text only if missing)."""
    parsed = {}
    for key in EDITABLE_FIELDS:
        if key == "english" and values is not None and "term" not in values:
            continue                                   # the English name is how we found the term, not new information
        raw = values.get(key, "")
        if not raw or raw in CLEAR:
            continue
        if key in LIST_FIELDS:
            parsed[key] = Append(split_values("\n".join(l.lstrip().removeprefix("+") for l in raw.split("\n")), key))
        elif ws.terms[target].data.get(key) and fold(ws.terms[target].data[key]) != fold(raw):
            link = form_url("3-edit-term.yml", term=target)
            fi_name, en_name = FIELD_NAMES.get(key, (key, key))
            raise SubmissionError(
                f"Termillä on jo {fi_name}. Jos haluat muuttaa sitä, käytä muokkauslomaketta{f' ({link})' if link else ''}. / "
                f"The term already has a {en_name}. To change it use the edit form{f' ({link})' if link else ''}.")
        else:
            parsed[key] = field_value(key, raw, allow_plus=False)
    if not parsed:
        raise SubmissionError("Yhtään lisättävää kenttää ei täytetty / Nothing to add was filled in")
    ws.update(target, parsed, contributor)


def too_many_open(issue: dict) -> str | None:
    """Per-person limit first (such an issue is never queued), then the board-wide limit (queued)."""
    n = _ascii_int(os.environ.get("OPEN_SUBMISSIONS", ""))
    if n is not None and n > _env_int("MAX_OPEN_SUBMISSIONS", 5):
        return (f"Sinulla on jo {n} avointa ehdotusta. Odota, että hallitus käsittelee ne, ja muokkaa sitten tätä ehdotusta (⋯ → Edit), "
                f"niin se käsitellään. / You already have {n} open submissions. Wait until the board has handled them, then edit this "
                f"submission (⋯ → Edit) and it will be processed.")
    total = _ascii_int(os.environ.get("OPEN_BOT_PRS", ""))
    if total is not None and total >= _env_int("MAX_OPEN_BOT_PRS", 50):
        return ("Hallituksella on juuri nyt paljon käsittelemättömiä ehdotuksia, joten tämä ehdotus on jonossa. Sinun ei tarvitse tehdä "
                "mitään: botti käsittelee sen automaattisesti, kun jokin muutosehdotus on hyväksytty tai suljettu ja tilaa vapautuu (viimeistään noin 30 minuutissa). / The board "
                "currently has many unprocessed suggestions, so this submission is queued. You do not need to do anything: the bot "
                "processes it automatically, at the latest in about 30 minutes after a pull request is merged or closed.")
    return None


def contributor_from_issue(issue: dict, credit_name: str = "") -> dict:
    user = issue.get("user") or {}
    c = {}
    if credit_name.strip():
        c["name"] = clean(credit_name)[:100]
    if user.get("login") and user.get("type", "User") == "User":
        c["github"] = user["login"]
    return c


def process_issue(issue: dict, terms_dir: Path = TERMS_DIR, forms: dict | None = None,
                  today: str | None = None, token: str | None = None) -> Result | None:
    forms = forms or load_forms()
    labels = {(l.get("name") if isinstance(l, dict) else l) for l in issue.get("labels") or []}
    if "rejected" in labels:
        return None          # a rejected submission does not spawn new pull requests
    kind = detect_kind(issue, forms)
    if kind is None:
        return None
    today = today or _dt.date.today().isoformat()
    try:
        values = parse_fields(issue.get("body") or "", forms[kind])
    except SubmissionError as exc:
        return Result(kind, report=Report([str(exc)], []))
    if (msg := too_many_open(issue)):
        return Result(kind, report=Report([msg], []), queued="paljon käsittelemättömiä" in msg)
    consent_label = next((k for k, v in forms[kind]["labels"].items() if v == "consent"), None)
    if consent_label and "[x]" not in split_sections(issue.get("body") or "").get(consent_label, "").casefold():
        return Result(kind, report=Report(["Lisenssiehto puuttuu: valitse lomakkeen lopussa oleva Lisenssi-ruutu. / "
                                           "The license box is not ticked: tick the License box at the end of the form."], []))
    if (msg := personal_data_problem(values)):
        return Result(kind, report=Report([msg], []))
    ws = Workspace(terms_dir)
    credit_name = clean(values.get("credit_name", ""))[:60]
    notes_extra: list[str] = []
    for key in ("term", "english", "abbrev", "finnish", "see_also"):           # Cyrillic look-alikes inside Latin words
        if values.get(key):
            fixed_text, changes = repair_homoglyphs(values[key])
            if changes:
                values[key] = fixed_text
                notes_extra.append(f"Sanassa oli kirjain, joka näyttää latinalaiselta mutta on kyrillinen, ja se korjattiin: {'; '.join(changes)}. / "
                                   f"A word contained a Cyrillic letter that looks Latin; it was replaced: {'; '.join(changes)}.")
    if (bad := screening.screen_credit(credit_name)):
        credit_name = ""
        notes_extra += bad
    elif credit_name and SUSPECT_NAME_RE.search(credit_name):
        notes_extra.append(f"Kiitoksissa annettu nimi ”{credit_name[:60]}” näyttää viralliselta, joten sitä ei käytetty; GitHub-tunnus riittää. / "
                           f"The credit name “{credit_name[:60]}” looks official, so it was not used; the GitHub username is enough.")
        credit_name = ""
    contributor = contributor_from_issue(issue, credit_name)
    if no_credit_requested(issue):
        contributor = None
    result_errors: list[str] = []
    try:
        if kind == "new":
            parsed = {k: field_value(k, values.get(k, ""), allow_plus=False) for k in EDITABLE_FIELDS}
            wanted = {k: v for k, v in parsed.items() if v}
            existing = ws.find_by_english(wanted.get("english") or [])
            if existing and any(wanted.get(k) for k in ("finnish", "definition", "definition_en", "sources", "note", "see_also", "abbrev")):
                # The term is already in the dictionary: what the person wrote is added to it (nothing is replaced),
                # which is what they almost certainly wanted ("here is the definition of gene").
                notes_extra.append(f"Termi ”{ws.terms[existing].label}” oli jo sanakirjassa, joten kirjoittamasi tiedot lisättiin siihen "
                                   f"(mitään ei korvattu). / The term “{ws.terms[existing].label}” was already in the dictionary, so what "
                                   f"you wrote was added to it (nothing was replaced).")
                extend_term(ws, existing, {k: values.get(k, "") for k in EDITABLE_FIELDS}, contributor)
            else:
                ws.add(wanted, contributor, today)
        elif kind == "extend":
            extend_term(ws, ws.resolve(values.get("term", "")), values, contributor)
        elif kind == "edit":
            target = ws.resolve(values.get("term", ""))
            parsed = {k: field_value(k, values[k]) for k in EDITABLE_FIELDS if values.get(k, "")}
            if not parsed:
                raise SubmissionError("Yhtään muutettavaa kenttää ei täytetty / No fields to change were filled in")
            if not ws.update(target, parsed, contributor):
                raise SubmissionError("Ehdotus ei muuta mitään / The suggestion does not change anything")
        elif kind == "remove":
            ws.delete(ws.resolve(values.get("term", "")))
        elif kind == "bulk":
            table_text = table_text_from_field(values.get("data", ""), token)
            if (msg := personal_data_problem({"data": table_text})):
                raise SubmissionError(msg)
            rows = read_table(table_text)
            result_errors = apply_table(ws, rows, contributor, today, partial=partial_requested(issue))
            if not ws.changes and not result_errors:
                raise SubmissionError("Taulukko ei muuta mitään / The table does not change anything")
    except SubmissionError as exc:
        result_errors.append(str(exc))
    result = ws.result(kind)
    if kind == "bulk" and partial_requested(issue):
        result = drop_invalid_entries(ws, result, kind)
    result.notes = notes_extra + result.notes
    result.credit = ("ei lisätä / not credited" if no_credit_requested(issue) else
                     f"{credit_name + ' ' if credit_name else ''}(@{(issue.get('user') or {}).get('login', '?')})")
    extra_flags = submitter_flags(issue, values.get("credit_name", ""))
    result.flags = extra_flags + result.flags
    result.reason = clean(values.get("reason") or values.get("description") or "")[:1500]
    if not result.changes and not result_errors and result.report.ok:
        result_errors.append("Ehdotus ei muuta mitään / The suggestion does not change anything")
    result.report.errors = result_errors + result.report.errors
    if result.report.ok:
        ws.write()
    return result
