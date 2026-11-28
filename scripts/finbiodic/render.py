"""Markdown rendering for pull requests, issue comments and review summaries."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import yaml

from .model import EDITABLE_FIELDS, REPO_ROOT, Term
from .submissions import Change, Result

FIELD_LABELS = {
    "english": "Englanniksi", "finnish": "Suomeksi", "abbrev": "Lyhenne / Abbrev.",
    "definition": "Määritelmä / Definition", "definition_en": "Määritelmä (EN)", "note": "Käyttöhuomautus",
    "see_also": "Katso myös", "sources": "Lähteet",
    "contributors": "Tekijät", "added": "Lisätty",
}
ACTION_LABELS = {"add": "➕ Lisäys / Addition", "update": "✏️ Muutos / Change",
                 "delete": "🗑️ Poisto / Removal"}
KIND_TITLES = {"new": "Uusi termi / New term", "extend": "Lisäys termiin / Add to term",
               "edit": "Muokkaus / Edit",
               "remove": "Poisto / Removal", "bulk": "Joukkoehdotus / Bulk"}
MAX_DETAILED = 40


MAX_BODY = 60_000          # GitHub refuses pull-request bodies and comments above 65,536 characters
MAX_LIST = 40


def esc(text, limit: int = 1500) -> str:
    """Make untrusted text safe for a markdown table cell: no HTML, links, images, @mentions,
    #123 references (which could close other issues) or line breaks that fake the layout."""
    if isinstance(text, list):
        if text and isinstance(text[0], dict):
            text = ", ".join((f"{c['name']} (@{c['github']})" if c.get("name") and c.get("github")
                              else c.get("name") or "@" + c.get("github", "")) for c in text)
        else:
            text = "; ".join(text)
    text = str(text or "")
    if len(text) > limit:
        text = text[:limit] + f"… (+{len(text) - limit} merkkiä / chars)"
    def one(piece: str, url: bool) -> str:
        piece = piece.replace("\\", "\\\\")
        if not url:
            piece = piece.replace("&", "&amp;")
        piece = (piece.replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")
                 .replace("`", "'").replace("\r", "").replace("\n", " ⏎ ").replace("@", "@\u200b"))
        return piece if url else piece.replace("!", "!\u200b")

    parts = re.split(r"(https?://[^\s<>)\]]+)", text)
    text = "".join(one(p, i % 2 == 1) for i, p in enumerate(parts))
    text = re.sub(r"#(?=\d)", "#\u200b", text)
    text = re.sub(r"(?i)\bGH-(?=\d)", "GH-\u200b", text)
    text = re.sub(r"(?i)\b(clos(?:e[sd]?|ing)|fix(?:e[sd]|ing)?|resolv(?:e[sd]?|ing))\b(?=\s*:?\s*(?:#|GH-|https?://|[\w.-]+/[\w.-]+#))",
                  lambda m: m.group(1) + "\u200b", text)
    return text or "—"


def _diff_cell(key: str, b, a) -> str:
    """For lists show exactly what was added and removed; otherwise the plain after value."""
    if isinstance(b, list) and isinstance(a, list) and key != "contributors":
        fb, fa = {v.casefold() for v in b}, {v.casefold() for v in a}
        parts = [f"➕ {esc(v)}" for v in a if v.casefold() not in fb]
        parts += [f"➖ ~~{esc(v)}~~" for v in b if v.casefold() not in fa]
        kept = [esc(v) for v in a if v.casefold() in fb]
        if kept:
            parts.append("= " + "; ".join(kept))
        return "<br>".join(parts) or esc(a)
    if isinstance(b, list) and not a:
        return "➖ ~~" + esc(b) + "~~"
    if isinstance(a, list) and not b:
        return "➕ " + esc(a)
    return esc(a)


def change_table(change: Change) -> str:
    before, after = change.before or {}, change.after or {}
    keys = [k for k in [*EDITABLE_FIELDS, "contributors"] if k in before or k in after]
    rows = ["| Kenttä / Field | Ennen / Before | Jälkeen / After |", "|---|---|---|"]
    for key in keys:
        b, a = before.get(key), after.get(key)
        if change.action == "update" and (a == b or key == "contributors"):
            continue            # the submitter is credited automatically; not worth a row on edits
        mark = "" if a == b else " **•**"
        rows.append(f"| {FIELD_LABELS.get(key, key)}{mark} | {esc(b)} | "
                    f"{_diff_cell(key, b, a) if change.action == 'update' else esc(a)} |")
    return "\n".join(rows)


def changes_markdown(changes: list[Change]) -> str:
    if not changes:
        return "_Ei muutoksia / No changes._"
    counts = {a: sum(1 for c in changes if c.action == a) for a in ("add", "update", "delete")}
    out = [" · ".join(f"{ACTION_LABELS[a]}: **{n}**" for a, n in counts.items() if n), ""]
    if len(changes) > 1:
        out += ["| | English | Suomi / Finnish |", "|---|---|---|"]
        for c in changes[:MAX_DETAILED]:
            fi = (c.after or c.before or {}).get("finnish")
            out.append(f"| {ACTION_LABELS[c.action].split(' ')[0]} | {esc(c.label)} | {esc(fi)} |")
        out.append("")
    if len(changes) > MAX_DETAILED:
        out += ["<details><summary>Kaikki muutetut arvot / Every changed value (" + str(len(changes)) + ")</summary>", "",
                "| | English | Suomi | Määritelmä | Lähteet |", "|---|---|---|---|---|"]
        for c in changes:
            d = c.after or c.before or {}
            out.append(f"| {ACTION_LABELS[c.action].split(' ')[0]} | {esc(c.label, 120)} | {esc(d.get('finnish'), 200)} | "
                       f"{esc(d.get('definition'), 160)} | {esc(d.get('sources'), 200)} |")
        out += ["", "</details>", ""]
    for change in changes[:MAX_DETAILED]:
        out += [f"#### {ACTION_LABELS[change.action]}: {esc(change.label)}", "", change_table(change), ""]
    if len(changes) > MAX_DETAILED:
        rest = changes[MAX_DETAILED:]
        out += [f"<details><summary>…ja {len(rest)} muuta / and {len(rest)} more</summary>", ""]
        out += [f"- {ACTION_LABELS[c.action]}: {esc(c.label, 100)}" for c in rest[:300]]
        out += ["", "</details>", ""]
    return "\n".join(out)


def _rename_title(result: Result) -> str | None:
    for c in result.changes:
        b, a = (c.before or {}).get("english"), (c.after or {}).get("english")
        if c.action == "update" and b and a and b[0] != a[0]:
            others = len(result.changes) - 1
            return f"Nimen muutos / Rename: {b[0]} → {a[0]}" + (f" (+{others} {'linkki / link' if others == 1 else 'linkkiä / links'})" if others else "")
    return None


def pr_title(result: Result, issue: dict) -> str:
    if (rename := _rename_title(result)):
        title = rename
    elif result.kind == "remove" and any(c.action == "delete" for c in result.changes):
        gone = [c.label for c in result.changes if c.action == "delete"]
        title = f"Poista / Remove: {gone[0]}" + (f" (+{len(gone) - 1})" if len(gone) > 1 else "")
    elif len(result.changes) == 1:
        c = result.changes[0]
        verb = {"add": "Lisää / Add", "update": "Muokkaa / Edit", "delete": "Poista / Remove"}[c.action]
        title = f"{verb}: {c.label}"
    else:
        title = f"{KIND_TITLES[result.kind]}: {len(result.changes)} termiä / terms"
    title = re.sub(r"https?://\S+|(?i:GH-\d+)|(?i:\b(?:clos(?:e[sd]?|ing)|fix(?:e[sd]|ing)?|resolv(?:e[sd]?|ing))\b)", "", title)
    title = re.sub(r"[#@\[\]<>`!\\]", "", title)
    title = re.sub(r"\s+", " ", title).strip()[:120]            # no autolinks or closing keywords in titles
    return f"{title} (#{issue['number']})"


CHECKLISTS = {
    "new": ["Suomennos on oikea ja vakiintunut / Translation is correct and established",
            "Termi ei ole kaksoiskappale / Not a duplicate",
            "Määritelmä on selkeä / Definition is clear",
            "Lähteet ovat uskottavia ja linkit avautuvat / Sources are credible and the links open"],
    "extend": ["Lisäys on oikein ja hyödyllinen / The addition is correct and useful",
               "Lähteet ja linkit ovat uskottavia / Sources and links are credible"],
    "edit": ["Muutos on perusteltu (ks. perustelu) / The change is justified (see reason)",
             "Poistuvat arvot saa poistaa (➖) / Removed values (➖) may be removed",
             "Suomennos on vakiintunut / Translation is established"],
    "remove": ["Poisto on perusteltu (ks. perustelu) / The removal is justified (see reason)",
               "Muut termit eivät tarvitse tätä termiä / No other term depends on it"],
    "bulk": ["Yhteenvetotaulukon termit on silmäilty / The summary table has been skimmed",
             "Muutetut suomennokset ja poistot (➖) on tarkistettu / Changed translations and removals (➖) are checked",
             "Ei kaksoiskappaleita / No duplicates"],
}
COMMON_CHECK = "Ei mainosta, loukkaavaa sisältöä tai epäilyttäviä linkkejä / No advertising, offensive content or suspicious links"


def _cap(items: list[str], n: int = MAX_LIST) -> list[str]:
    return items[:n] + ([f"… +{len(items) - n} muuta / more"] if len(items) > n else [])


def _fit(text: str) -> str:
    if len(text) <= MAX_BODY:
        return text
    return (text[:MAX_BODY].rsplit("\n", 1)[0] + "\n\n… **Teksti lyhennetty / Text truncated.** Katso kaikki muutokset "
            "välilehdeltä *Files changed* / See every change in the *Files changed* tab.")


def pr_body(result: Result, issue: dict) -> str:
    user = (issue.get("user") or {}).get("login", "")
    lines = [
        f"Botti loi tämän muutosehdotuksen (pull request) ehdotuksesta (issue) #{issue['number']}. Ehdottaja: "
        f"[@{user}](https://github.com/{user}). / The bot created this pull request from submission #{issue['number']}, "
        f"submitted by [@{user}](https://github.com/{user}).", "",
        f"Closes #{issue['number']}", ""]
    if result.credit:
        lines += [f"**Kiitoksissa näkyvä nimi / Name in credits:** {esc(result.credit, 120)}", ""]
    if result.flags:
        lines += ["### ⚠️ Tarkista erityisesti / Check especially", ""] + [f"- {esc(f, 300)}" for f in _cap(result.flags)] + [""]
    if result.reason:
        lines += ["### Perustelu / Reason", "", "> " + esc(result.reason).replace("<br>", "\n> "), ""]
    lines += ["### Muutokset / Changes", "", changes_markdown(result.changes),
              "_**•** = kenttä muuttui / the field changed · ➕ lisätty / added · ➖ poistuu / removed · = säilyy / kept (järjestys voi muuttua / the order may change)_", ""]
    if result.notes:
        lines += ["### Huomiot / Notes", ""] + [f"- {esc(n, 400)}" for n in _cap(result.notes)] + [""]
    if result.report.warnings:
        lines += ["### Varoitukset / Warnings", ""] + [f"- {esc(w, 400)}" for w in _cap(result.report.warnings)] + [""]
    if result.skipped:
        lines += ["### Ohitetut rivit / Skipped rows", ""] + [f"- {esc(x, 300)}" for x in _cap(result.skipped, 60)] + [""]
    lines += ["### Tarkistuslista hallitukselle / Board checklist", ""]
    extra_checks = ["Kiitoksissa näkyvä nimi on ehdottajan oma nimi / The name in the credits is the submitter's own name"] \
        if result.credit and "(@" in result.credit and not result.credit.startswith("(@") else []
    lines += [f"- [ ] {c}" for c in CHECKLISTS.get(result.kind, CHECKLISTS["new"]) + extra_checks + [COMMON_CHECK]]
    lines += [
        "", "**Hyväksy:** *Files changed → Review changes → Approve → Submit review*, sitten *Merge pull request*. **Muuta:** "
        f"muokkaa ehdotuksen tekstiä (ehdotus #{issue['number']}: ⋯ → Edit), niin botti päivittää tämän muutosehdotuksen; älä muokkaa tämän "
        "muutosehdotuksen tiedostoja. **Hylkää:** paina *Close pull request* ja kirjoita syy kommenttikenttään; botti kertoo ehdottajalle (roskaviesti: lisää ensin tunniste *spam*, jolloin ehdottaja ei saa ystävällistä viestiä). / "
        "**Approve:** *Files changed → Review changes → Approve → Submit review*, then *Merge pull request*. **Change:** edit the text of "
        f"submission #{issue['number']} (⋯ → Edit) and the bot updates this pull request; do not edit this pull request's files. "
        "**Reject:** press *Close pull request* and write the reason in the comment box; the bot informs the submitter (spam: add the label *spam* first, then no friendly message is sent).",
    ]
    return _fit("\n".join(lines))


def commit_message(result: Result, issue: dict) -> str:
    return f"{pr_title(result, issue)}\n\nSubmitted via issue #{issue['number']}."


def comment(result: Result | None, issue: dict, pr_url: str = "") -> str:
    if result is None:
        return ""
    if result.report.ok:
        lines = ["✅ **Kiitos ehdotuksestasi! / Thank you for your suggestion!**", "",
                 f"Ehdotuksesi on vastaanotettu ja tarkistettu automaattisesti. Voit seurata sen tilaa täältä / Your "
                 f"suggestion has been received and checked automatically. You can follow its status here: "
                 f"{pr_url or '(link)'}", "",
                 "**Mitä seuraavaksi?** Hallituksen jäsen lukee ehdotuksesi ja julkaisee sen tai kysyy lisää tässä. Voit korjata "
                 "ehdotusta milloin tahansa: paina kolmea pistettä (⋯) → Edit. / **What next?** A board member reads your suggestion and "
                 "publishes it or asks questions here. You can fix it any time: press the three dots (⋯) → Edit."]
        extra = ([f"💡 {h}" for h in result.hints] + [f"ℹ️ {n}" for n in result.notes] + [f"⚠️ {w}" for w in result.report.warnings])
        if extra:
            lines += ["", "**Huomioitavaa / Please note:**", ""] + [f"- {esc(e, 500)}" for e in _cap(extra)]
        if result.skipped:
            lines += ["", "**Ohitetut rivit / Skipped rows:**", ""] + [f"- {esc(x, 300)}" for x in _cap(result.skipped, 40)]
        lines += ["", "<details><summary>Esikatselu / Preview</summary>", "", changes_markdown(result.changes), "</details>"]
        return _fit("\n".join(lines))
    if result.queued:
        return _fit("\n".join(["⏳ **Ehdotus on jonossa / Your submission is queued**", ""] + [f"- {esc(e, 1800)}" for e in _cap(result.report.errors)]))
    lines = ["❌ **Ehdotusta ei voitu vielä käsitellä / The submission could not be processed yet**", ""]
    lines += [f"- {esc(e, 1800)}" for e in _cap(result.report.errors)]
    not_fixable_by_editing = any(w in e for e in result.report.errors for w in ("henkilötietoja", "jo sanakirjassa", "bot kaatui", "Botti kaatui"))
    if not not_fixable_by_editing:
        lines += ["", "**Näin korjaat / How to fix:** muokkaa tätä ehdotusta (⋯ → Edit oikeassa yläkulmassa) ja tallenna; tarkistus ajetaan "
                  "automaattisesti uudelleen. / Edit this submission (⋯ → Edit, top right) and save; it will be checked again automatically."]
    return _fit("\n".join(lines))


# --------------------------------------------------------------------------- PR review summary

def _git_show(ref: str, path: str) -> str | None:
    proc = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=REPO_ROOT,
                          capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else None


def diff_against(base: str) -> list[Change]:
    proc = subprocess.run(["git", "diff", "--name-status", "--no-renames", f"{base}...HEAD", "--", "terms/"],
                          cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    changes = []
    for line in proc.stdout.splitlines():
        status, path = line.split("\t", 1)
        if not path.endswith(".yaml"):
            continue
        term_id = Path(path).stem
        old = _git_show(base, path)
        new = (REPO_ROOT / path).read_text(encoding="utf-8") if (REPO_ROOT / path).exists() else None
        before = Term(term_id, yaml.safe_load(old) or {}).normalized() if old else None
        after = Term(term_id, yaml.safe_load(new) or {}).normalized() if new else None
        action = "add" if before is None else "delete" if after is None else "update"
        label = ((after or before).get("english") or [term_id])[0]
        changes.append(Change(action, term_id, label, before, after))
    order = {"add": 0, "update": 1, "delete": 2}
    return sorted(changes, key=lambda c: (order[c.action], c.label.casefold()))
