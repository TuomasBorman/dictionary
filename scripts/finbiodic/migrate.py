"""One-time migration from the legacy GNU recfile to one YAML file per term.

Also used to read recfiles in general (e.g. bulk submissions in recfile format).
"""
from __future__ import annotations

from pathlib import Path

from .model import Term, clean, fold, save_term, sort_key, unique_id

LEGACY_KEYS = {"english": "english", "finnish": "finnish", "abbrev": "abbrev",
               "definition": "definition", "see-also": "see_also", "id": "id"}


def parse_recfile(text: str) -> list[dict[str, list[str]]]:
    records, current, last_key = [], {}, None
    for raw in text.splitlines():
        if raw.startswith("#") or raw.startswith("%"):
            continue
        if not raw.strip():
            if current:
                records.append(current)
            current, last_key = {}, None
            continue
        if raw.startswith("+") and last_key:  # continuation line
            current[last_key][-1] += "\n" + raw[1:].lstrip(" ")
            continue
        key, sep, value = raw.partition(":")
        if not sep:
            raise ValueError(f"cannot parse recfile line: {raw!r}")
        key = key.strip()
        current.setdefault(key, []).append(value.strip())
        last_key = key
    if current:
        records.append(current)
    return records


def merge_split_parentheses(values: list[str]) -> tuple[list[str], bool]:
    """Undo a legacy conversion bug that split 'a (b, c)' into 'a (b' and 'c)'."""
    out, changed, i = [], False, 0
    while i < len(values):
        v = values[i]
        while v.count("(") > v.count(")") and i + 1 < len(values):
            i += 1
            v = f"{v}, {values[i]}"
            changed = True
        out.append(v)
        i += 1
    return out, changed


def migrate(recfile: Path, terms_dir: Path) -> list[str]:
    """Convert recfile into terms_dir. Returns human-readable report lines."""
    records = parse_recfile(recfile.read_text(encoding="utf-8"))
    report: list[str] = []
    legacy_to_new: dict[str, str] = {}
    pending: list[tuple[Term, dict]] = []
    used: set[str] = set()

    for rec in records:
        unknown = set(rec) - set(LEGACY_KEYS)
        if unknown:
            raise ValueError(f"unknown recfile fields {unknown} in {rec}")
        english = [clean(x) for x in rec.get("english", [])]
        finnish, changed = merge_split_parentheses([clean(x) for x in rec.get("finnish", [])])
        if any(";" in f for f in finnish):
            finnish = [clean(p) for f in finnish for p in f.split(";") if clean(p)]
            report.append(f"`{english[0]}`: split Finnish value at ';' → "
                          + "; ".join(f"“{f}”" for f in finnish))
        if changed:
            report.append(f"`{english[0]}`: merged Finnish terms split at a parenthesis → "
                          + "; ".join(f"“{f}”" for f in finnish))
        new_id = unique_id(english[0], used)
        used.add(new_id)
        legacy_id = rec.get("id", [english[0]])[0]
        if legacy_id != english[0]:
            report.append(f"`{english[0]}`: legacy id was “{legacy_id}” (not used any more)")
        legacy_to_new[legacy_id] = new_id
        legacy_to_new.setdefault(english[0], new_id)
        data = {
            "english": english,
            "finnish": finnish,
            "abbrev": [clean(x) for x in rec.get("abbrev", [])],
            "definition": rec.get("definition", [""])[0].strip(),
        }
        if len(rec.get("definition", [])) > 1:
            report.append(f"`{english[0]}`: several definitions, only the first was kept")
        pending.append((Term(new_id, data), rec))

    by_id = {t.id: t for t, _ in pending}
    for term, rec in pending:
        refs = []
        for ref in rec.get("see-also", []):
            target = legacy_to_new.get(ref)
            if target is None:
                report.append(f"`{term.label}`: dropped see-also “{ref}” (no such entry)")
                continue
            refs.append(by_id[target].label)
        if refs:
            term.data["see_also"] = refs
        abbrevs = term.data.get("abbrev", [])
        if any(fold(a) in {fold(e) for e in term.english} for a in abbrevs):
            report.append(f"`{term.label}`: abbreviation is identical to the English term")
        d = term.data.get("definition", "")
        if d and not term.finnish and len(d.split()) <= 5 and d[:1].islower() and not d.endswith("."):
            report.append(f"`{term.label}`: definition “{d}” looks like a Finnish translation")
        save_term(term, terms_dir)

    report.append(f"Migrated {len(pending)} entries; "
                  f"{sum(1 for t, _ in pending if not t.finnish)} have no Finnish translation yet.")
    return report
