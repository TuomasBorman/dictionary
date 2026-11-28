#!/usr/bin/env python3
"""Command-line tool for maintaining the dictionary.

  python scripts/cli.py validate             check all terms
  python scripts/cli.py format               rewrite term files in canonical format
  python scripts/cli.py build [--out _site]  build the website
  python scripts/cli.py import-csv FILE      apply a bulk CSV/TSV (add/update/delete)
  python scripts/cli.py export-csv FILE      export everything to CSV
  python scripts/cli.py stats                show counts
  python scripts/cli.py health               quality report (missing translations, duplicates, ...)
  python scripts/cli.py check-links          find dead reference links
  python scripts/cli.py rename TERM NEW      rename a term; links to it follow
  python scripts/cli.py configure --repo OWNER/NAME [--board-team OWNER/TEAM] [--maintainer-fi NAME] [--contact-email ADDR]
  python scripts/cli.py configure --check    list placeholders / TODOs still to fill in
  python scripts/cli.py redact-contributor WHO   privacy: remove a name from all terms
  python scripts/cli.py contributions WHO        what a person is credited for (e.g. grading a course)
  python scripts/cli.py format --check       CI: fail if term files are not in canonical format

Used by GitHub Actions:
  process-issue, render-comment, review-summary
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
import uuid
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from finbiodic import render  # noqa: E402
from finbiodic.build import build, to_csv, term_record  # noqa: E402
from finbiodic.model import (REPO_ROOT, TERMS_DIR, Index, TermFileError, dump_term, load_terms,  # noqa: E402
                             save_term, sorted_terms, validate)
from finbiodic.submissions import (Change, Result, SubmissionError, Workspace,  # noqa: E402
                                   apply_table, decode_bytes, process_issue, read_table)
from finbiodic.model import Report  # noqa: E402


def set_output(name: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        print(f"[output] {name}={value}")
        return
    delim = f"EOF_{uuid.uuid4().hex}"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"{name}<<{delim}\n{value}\n{delim}\n")


def cmd_validate(args) -> int:
    terms = load_terms()
    report = validate(terms, check_format_dir=TERMS_DIR)
    for w in report.warnings if args.verbose else [w for w in report.warnings if "canonical" in w]:
        print(f"warning: {w}")
    for e in report.errors:
        print(f"ERROR: {e}")
        if os.environ.get("GITHUB_ACTIONS"):
            file = e.split(":", 1)[0]
            print(f"::error file=terms/{file}::{e}")
    missing = sum(1 for t in terms.values() if not t.finnish)
    print(f"{len(terms)} terms, {len(report.errors)} errors, "
          f"{missing} without Finnish translation.")
    return 0 if report.ok else 1


def cmd_format(args) -> int:
    changed = []
    for term in load_terms().values():
        path = TERMS_DIR / f"{term.id}.yaml"
        if path.read_text(encoding="utf-8") != dump_term(term):
            changed.append(path.name)
            if not args.check:
                save_term(term)
    if args.check:
        for name in changed:
            print(f"ERROR: {name}: not in canonical format (run: python scripts/cli.py format)")
        print(f"{len(changed)} file(s) need formatting." if changed else "All files are in canonical format.")
        return 1 if changed else 0
    print(f"Reformatted {len(changed)} files.")
    return 0


def cmd_build(args) -> int:
    info = build(Path(args.out), repo=args.repo, site_url=args.site_url)
    print(f"Built {info['terms']} terms into {info['out']}")
    return 0


def cmd_import_csv(args) -> int:
    """Apply (or with --dry-run only preview) a CSV/TSV. The preview is exactly what the bot would show."""
    raw = Path(args.file).read_bytes()
    try:
        rows = read_table(decode_bytes(raw))
    except SubmissionError as exc:
        print(f"ERROR: {exc}")
        return 1
    ws = Workspace()
    contributor = {}
    if args.name:
        contributor["name"] = args.name
    if args.github:
        contributor["github"] = args.github
    errors = apply_table(ws, rows, contributor or None, _dt.date.today().isoformat(), partial=args.partial)
    result = ws.result("bulk")
    if args.partial:
        from finbiodic.submissions import drop_invalid_entries
        result = drop_invalid_entries(ws, result, "bulk")
    errors += result.report.errors
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors))
        print("Nothing was written.")
        return 1
    for label, items in (("Huomioitavaa / Please note", [*result.notes, *result.report.warnings]),
                         ("Ohitetut rivit / Skipped rows", result.skipped)):
        if items:
            print(f"{label}:\n" + "\n".join(f"  - {i}" for i in items) + "\n")
    print(render.changes_markdown(result.changes))
    if result.flags:
        print("\nTarkista erityisesti / Check especially:\n" + "\n".join(f"  - {f}" for f in result.flags))
    if args.dry_run:
        print(f"\nDry run: {len(result.changes)} changes not written.")
        return 0
    ws.write()
    print(f"Wrote {len(result.changes)} changes.")
    return 0


def cmd_export_csv(args) -> int:
    terms = load_terms()
    index = Index(terms)
    records = [term_record(t, index) for t in sorted_terms(terms)]
    Path(args.file).write_text("﻿" + to_csv(records), encoding="utf-8")
    print(f"Exported {len(records)} terms to {args.file}")
    return 0


def cmd_stats(args) -> int:
    terms = load_terms()
    print(f"terms:               {len(terms)}")
    print(f"with Finnish:        {sum(1 for t in terms.values() if t.finnish)}")
    print(f"with definition:     {sum(1 for t in terms.values() if t.data.get('definition'))}")
    people = {(c.get('github') or c.get('name')) for t in terms.values()
              for c in t.data.get('contributors', [])}
    print(f"contributors:        {len(people)}")
    return 0


def cmd_health(args) -> int:
    from finbiodic.health import health_report
    text = health_report(load_terms())
    Path(args.output).write_text(text, encoding="utf-8") if args.output else print(text)
    return 0


def cmd_check_links(args) -> int:
    from finbiodic.health import link_report
    text, broken = link_report(load_terms())
    Path(args.output).write_text(text, encoding="utf-8") if args.output else print(text)
    return 0


def cmd_rename(args) -> int:
    """Rename a term's main English name safely: other entries' 'see also' links follow, and the
    old name is kept as a synonym so that it still finds the term."""
    ws = Workspace()
    try:
        target = ws.resolve(args.term)
    except SubmissionError as exc:
        print(f"ERROR: {exc}")
        return 1
    term = ws.terms[target]
    old = list(term.english)
    from finbiodic.model import clean
    new = clean(args.new)
    ws.update(target, {"english": [new, *[n for n in old if n.casefold() != new.casefold()]]}, None)
    result = ws.result("edit")
    for n in result.notes:
        print("note:", n)
    if not result.report.ok:
        for e in result.report.errors:
            m = re.search(r"English term '([^']+)' already exists in (\S+)\.yaml", e)
            print(f"ERROR: Cannot rename: '{m.group(1)}' is already the name of another entry ({m.group(2)}). "
                  f"Merge the two entries with the edit/remove forms instead." if m else f"ERROR: {e}")
        return 1
    ws.write()
    print(f"Renamed '{old[0]}' -> '{new}' (id stays '{target}', so URLs keep working); "
          f"{len(result.changes)} files changed.")
    return 0


# --------------------------------------------------------------------------- GitHub Actions helpers

def _result_to_json(result: Result | None) -> dict:
    if result is None:
        return {"status": "skip"}
    return {"status": "ok" if result.report.ok else "error", "kind": result.kind,
            "changes": [asdict(c) for c in result.changes], "notes": result.notes,
            "reason": result.reason, "flags": result.flags, "credit": result.credit, "hints": result.hints,
            "errors": result.report.errors, "warnings": result.report.warnings}


def _result_from_json(data: dict) -> Result | None:
    if data.get("status") == "skip":
        return None
    if data.get("status") == "crash":
        return Result("new", report=Report(data["errors"], []))
    return Result(data["kind"], [Change(**c) for c in data["changes"]], data["notes"],
                  Report(data["errors"], data["warnings"]), reason=data.get("reason", ""),
                  flags=data.get("flags", []), credit=data.get("credit", ""), hints=data.get("hints", []))


def cmd_process_issue(args) -> int:
    event = json.loads(Path(args.event).read_text(encoding="utf-8"))
    issue = event["issue"]
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    if issue.get("state") == "closed" or "number" not in issue:
        set_output("status", "skip")
        return 0
    token = os.environ.get("GITHUB_TOKEN")
    try:
        result = process_issue(issue, token=token)
    except SubmissionError as exc:  # pragma: no cover - defensive
        result = Result("new", report=Report([str(exc)], []))
    except Exception as exc:  # noqa: BLE001 - a bug must never end in silence: tell the submitter, keep the run red
        print(f"::error::process-issue crashed: {type(exc).__name__}: {exc}")
        crash = {"status": "crash", "kind": "new", "changes": [], "notes": [], "reason": "", "flags": [], "credit": "",
                 "errors": ["Botti kaatui odottamattomaan virheeseen. Vika ei ole sinun, ja ylläpito näkee virheen. Voit yrittää tallentaa "
                            "ehdotuksen uudelleen (⋯ → Edit). / The bot hit an unexpected error. It is not your fault and the maintainers "
                            "can see the error. You can try saving the submission again (⋯ → Edit)."],
                 "warnings": [], "issue": {"number": issue["number"], "user": {"login": issue["user"]["login"]}}}
        (outdir / "result.json").write_text(json.dumps(crash, ensure_ascii=False, indent=1), encoding="utf-8")
        set_output("status", "crash")
        set_output("queued", "false")
        return 1
    data = _result_to_json(result)
    data["issue"] = {"number": issue["number"], "user": {"login": issue["user"]["login"]}}
    (outdir / "result.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    set_output("status", data["status"])
    set_output("queued", "true" if result is not None and result.queued else "false")
    if data["status"] == "ok":
        user = issue["user"]
        (outdir / "pr_body.md").write_text(render.pr_body(result, issue), encoding="utf-8")
        set_output("title", render.pr_title(result, issue))
        set_output("commit_message", render.commit_message(result, issue))
        if result.credit.startswith("ei lisätä"):     # "Do not credit me": do not make the person the commit author either
            set_output("author", "github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com>")
        else:
            set_output("author", f"{user['login']} <{user['id']}+{user['login']}@users.noreply.github.com>")
    print(json.dumps({k: data[k] for k in ("status",)} | {"errors": data.get("errors", [])},
                     ensure_ascii=False))
    return 0


def cmd_render_comment(args) -> int:
    data = json.loads((Path(args.outdir) / "result.json").read_text(encoding="utf-8"))
    pr_url = args.pr_url if re.fullmatch(r"https://github\.com/[\w./-]+", args.pr_url or "") else ""
    text = render.comment(_result_from_json(data), data["issue"], pr_url) + "\n\n<!-- finbiodic-bot -->"
    Path(args.output).write_text(text, encoding="utf-8")
    return 0


def cmd_review_summary(args) -> int:
    changes = render.diff_against(args.base)
    text = "## Sanakirjamuutokset / Dictionary changes\n\n" + render.changes_markdown(changes)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


PLACEHOLDER_FILES = [".github/CODEOWNERS", "README.md", "CONTRIBUTING.md", "CITATION.cff", "config.yaml",
                     ".github/ISSUE_TEMPLATE/config.yml"]


def check_placeholders() -> list[str]:
    problems = []
    files = [REPO_ROOT / rel for rel in PLACEHOLDER_FILES]
    files += sorted((REPO_ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.yml"))
    for path in files:
        if not path.exists():
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("#") and path.name == "CODEOWNERS":
                continue
            if re.search(r"\bOWNER\b|\bTODO\b", line):
                problems.append(f"{path.relative_to(REPO_ROOT)}:{n}: {line.strip()[:90]}")
    cfg = Path(REPO_ROOT / "config.yaml").read_text(encoding="utf-8")
    import yaml as _yaml
    data = _yaml.safe_load(cfg)
    if data["maintainer"]["fi"] == data["maintainer"]["en"]:
        problems.append("config.yaml: maintainer.fi is the same as maintainer.en (add the society's official Finnish name: "
                        "configure --maintainer-fi \"…\")")
    if not data.get("contact_email"):
        problems.append("config.yaml: contact_email is empty (people without GitHub cannot reach the board: "
                        "configure --contact-email …)")
    return problems


def cmd_configure(args) -> int:
    """Replace OWNER/REPO placeholders after creating the GitHub repository."""
    if args.check:
        problems = check_placeholders()
        for pr in problems:
            print(f"::warning::{pr}" if os.environ.get("GITHUB_ACTIONS") else f"TODO {pr}")
        print("All placeholders are filled in." if not problems else f"{len(problems)} thing(s) still to do.")
        return 1 if problems else 0
    if args.contact_email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", args.contact_email):
        print("--contact-email must look like name@example.fi")
        return 1
    if args.board_team and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][\w.-]*", args.board_team):
        print("--board-team must look like OWNER/TEAM")
        return 1
    if not args.repo:
        return _configure_config_only(args)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][\w.-]*", args.repo) or ".." in args.repo:
        print("--repo must look like OWNER/NAME")
        return 1
    owner, name = args.repo.split("/")
    team = args.board_team or f"{owner}/board"
    replacements = {"OWNER/REPO": args.repo, "@OWNER/board": f"@{team}",
                    "OWNER.github.io/REPO": f"{owner.lower()}.github.io/{name}"}
    files = [str(p.relative_to(REPO_ROOT)) for p in sorted((REPO_ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.yml"))]
    files += [".github/CODEOWNERS", "README.md", "CONTRIBUTING.md", "CITATION.cff", "docs/MAINTAINERS.md"]
    replaced_any = False
    for rel in files:
        path = REPO_ROOT / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        new = text
        for old, rep in sorted(replacements.items(), key=lambda kv: -len(kv[0])):
            new = new.replace(old, rep)
        if new != text:
            path.write_text(new, encoding="utf-8")
            print(f"updated {rel}")
            replaced_any = True
    if not replaced_any:
        print("Nothing to replace: OWNER/REPO was already replaced. To correct a mistake, edit the files by hand "
              "(or rerun with only --maintainer-fi / --contact-email).")
    return _configure_config_only(args, done=True)


def _configure_config_only(args, done: bool = False) -> int:
    cfg_path = REPO_ROOT / "config.yaml"
    cfg = cfg_path.read_text(encoding="utf-8")
    new_cfg = cfg
    if args.maintainer_fi:
        if "\n" in args.maintainer_fi or len(args.maintainer_fi) > 120:
            print("--maintainer-fi must be a single short line")
            return 1
        new_cfg = re.sub(r"(maintainer:\n  fi: ).*", lambda m: m.group(1) + json.dumps(args.maintainer_fi, ensure_ascii=False), new_cfg, count=1)
        new_cfg = re.sub(r"# TODO: replace the Finnish value.*\n", "", new_cfg)
    if args.contact_email:
        new_cfg = re.sub(r'contact_email: ".*"', lambda m: f'contact_email: {json.dumps(args.contact_email)}', new_cfg)
    if new_cfg != cfg:
        import yaml as _y
        _y.safe_load(new_cfg)            # never write a config that does not parse
        cfg_path.write_text(new_cfg, encoding="utf-8")
        print("updated config.yaml")
    elif not done:
        print("Nothing to change. Give --repo, --maintainer-fi or --contact-email.")
    print("Done. Run `python scripts/cli.py configure --check` to see what is left.")
    return 0


def cmd_redact_contributor(args) -> int:
    """Privacy / takedown: remove a person's name and GitHub username from every term file (git history is
    not rewritten; see docs/MAINTAINERS.md)."""
    who = args.who.strip().lstrip("@").casefold()
    if not who:
        print("ERROR: give a GitHub username or a name (an empty value would match every credit).")
        return 1
    changed = 0
    for term in load_terms().values():
        people = term.data.get("contributors") or []
        kept = [c for c in people if who not in {str(c.get("github", "")).casefold(), str(c.get("name", "")).casefold()}]
        if len(kept) != len(people):
            changed += 1
            if args.dry_run:
                print(f"would change {term.id}")
                continue
            if kept:
                term.data["contributors"] = kept
            else:
                term.data.pop("contributors", None)
            save_term(term)
    if not changed:
        print(f"No term lists '{args.who}'. Check the spelling; try the GitHub username.")
        return 1
    if args.dry_run:
        print(f"Dry run: '{args.who}' would be removed from {changed} term(s). Nothing was written.")
        return 0
    print(f"Removed '{args.who}' from {changed} term(s). Next: commit on a branch, open a pull request, merge it and tag a new release. "
          f"Run it again for every other spelling of the name; git history, old releases and Zenodo copies still contain it.")
    return 0


def cmd_contributions(args) -> int:
    """Per-person report from the contributors fields (e.g. for grading a course): who is credited on what."""
    who = args.who.casefold()
    rows = []
    for term in sorted_terms(load_terms()):
        people = term.data.get("contributors") or []
        keys = [str(c.get("github", "")).casefold() for c in people] + [str(c.get("name", "")).casefold() for c in people]
        if who in keys:
            first = who in {str(people[0].get("github", "")).casefold(), str(people[0].get("name", "")).casefold()}
            rows.append((term.id, first, bool(term.finnish), bool(term.data.get("sources")), bool(term.data.get("see_also"))))
    if not rows:
        print(f"ERROR: No term lists '{args.who}'. Check the spelling (GitHub username or the exact credit name).")
        return 1
    print(f"{args.who}: credited on {len(rows)} term(s); first contributor on {sum(r[1] for r in rows)}; "
          f"with Finnish {sum(r[2] for r in rows)}, sources {sum(r[3] for r in rows)}, links {sum(r[4] for r in rows)}")
    for r in rows:
        print(f"  {r[0]:40} first={'x' if r[1] else '-'} fi={'x' if r[2] else '-'} src={'x' if r[3] else '-'} link={'x' if r[4] else '-'}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("validate"); s.add_argument("-v", "--verbose", action="store_true")
    s.set_defaults(func=cmd_validate)
    s = sub.add_parser("format"); s.add_argument("--check", action="store_true", help="only report, exit 1 if changes are needed")
    s.set_defaults(func=cmd_format)
    s = sub.add_parser("build"); s.add_argument("--out", default="_site")
    s.add_argument("--repo"); s.add_argument("--site-url"); s.set_defaults(func=cmd_build)
    s = sub.add_parser("import-csv"); s.add_argument("file")
    s.add_argument("--name", help="contributor name to credit"); s.add_argument("--github", help="GitHub username to credit")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--partial", action="store_true", help="skip rows with errors instead of stopping")
    s.set_defaults(func=cmd_import_csv)
    s = sub.add_parser("export-csv"); s.add_argument("file"); s.set_defaults(func=cmd_export_csv)
    sub.add_parser("stats").set_defaults(func=cmd_stats)
    s = sub.add_parser("health"); s.add_argument("--output"); s.set_defaults(func=cmd_health)
    s = sub.add_parser("check-links"); s.add_argument("--output"); s.set_defaults(func=cmd_check_links)
    s = sub.add_parser("rename"); s.add_argument("term"); s.add_argument("new")
    s.set_defaults(func=cmd_rename)
    s = sub.add_parser("process-issue"); s.add_argument("--event", required=True)
    s.add_argument("--outdir", required=True); s.set_defaults(func=cmd_process_issue)
    s = sub.add_parser("render-comment"); s.add_argument("--outdir", required=True)
    s.add_argument("--pr-url", default=""); s.add_argument("--output", required=True)
    s.set_defaults(func=cmd_render_comment)
    s = sub.add_parser("review-summary"); s.add_argument("--base", required=True)
    s.add_argument("--output"); s.set_defaults(func=cmd_review_summary)
    s = sub.add_parser("configure"); s.add_argument("--repo")
    s.add_argument("--board-team"); s.add_argument("--maintainer-fi", help="the society's official Finnish name")
    s.add_argument("--contact-email"); s.add_argument("--check", action="store_true", help="list placeholders still to fill in")
    s.set_defaults(func=cmd_configure)
    s = sub.add_parser("contributions"); s.add_argument("who", help="GitHub username or name"); s.set_defaults(func=cmd_contributions)
    s = sub.add_parser("redact-contributor"); s.add_argument("who", help="GitHub username or name")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_redact_contributor)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except TermFileError as exc:
        for line in str(exc).splitlines():
            print(f"ERROR: {line}")
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::error file=terms/{line.split(':', 1)[0]}::{line}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
