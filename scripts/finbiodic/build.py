"""Build the static website and downloadable data files into an output directory."""
from __future__ import annotations

import csv
import datetime as _dt
import html
import io
import json
import os
import re
import shutil
import urllib.parse
from pathlib import Path

import yaml

from .model import (FIELDS, REPO_ROOT, TERMS_DIR, Index, contributor_key, load_terms,
                    resolve_see_also, sorted_terms, validate)

SITE_SRC = REPO_ROOT / "site"
EXPORT_FIELDS = ["english", "finnish", "abbrev", "definition", "definition_en", "note",
                 "see_also", "sources", "contributors", "added"]


def load_config(repo: str | None = None, site_url: str | None = None) -> dict:
    cfg = yaml.safe_load((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"))
    cfg.setdefault("contact_email", "")
    cfg["repository"] = repo or cfg.get("repository") or os.environ.get("GITHUB_REPOSITORY", "")
    url = site_url or cfg.get("site_url") or ""
    if not url and cfg["repository"]:
        owner, name = cfg["repository"].split("/", 1)
        url = f"https://{owner.lower()}.github.io/{name}/"
    cfg["site_url"] = (url.rstrip("/") + "/") if url else ""
    return cfg


SCHEMA_VERSION = 2


def term_record(term, index: Index) -> dict:
    """One dictionary entry with ALL keys present (empty list / empty string when unset),
    so consumers get the same columns on every row."""
    d = term.normalized()
    rec = {"id": term.id}
    for key, kind in FIELDS.items():
        rec[key] = d.get(key, [] if kind in ("list", "contributors") else "")
    rec["see_also"] = resolve_see_also(term, index) if d.get("see_also") else []
    return rec


def contributors_summary(records: list[dict]) -> list[dict]:
    people: dict[str, dict] = {}
    for rec in records:
        for c in rec.get("contributors", []):
            key = contributor_key(c)
            p = people.setdefault(key, {**c, "terms": 0})
            if c.get("name") and not p.get("name"):
                p["name"] = c["name"]
            p["terms"] += 1
    return sorted(people.values(), key=lambda p: (-p["terms"], (p.get("name") or p.get("github")).casefold()))


def csv_safe(value: str) -> str:
    """Stop spreadsheet programs from running a cell as a formula (= + - @ at the start).
    Importing a CSV removes the apostrophe again."""
    return "'" + value if re.match(r"^[=+\-@\t\r]", value) else value


def to_csv(records: list[dict], delimiter: str = ",") -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
    w.writerow(["id", *EXPORT_FIELDS])
    for r in records:
        row = [r["id"]]
        for key in EXPORT_FIELDS:
            val = r.get(key, "")
            if key == "see_also":
                val = "; ".join(x["id"] for x in val) if val else ""
            elif key == "contributors":
                val = "; ".join(c.get("name") or c.get("github") for c in val) if val else ""
            elif isinstance(val, list):
                val = "; ".join(val)
            row.append(csv_safe(val) if isinstance(val, str) else val)
        w.writerow(row)
    return buf.getvalue()


PAGE = """<!doctype html>
<html lang="fi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} – {site_title}</title>
<meta name="description" content="{description}">
{canonical}
<meta property="og:type" content="article">
<meta property="og:title" content="{title} – {site_title}">
<meta property="og:description" content="{description}">
<meta property="og:site_name" content="{site_title}">
{og_url}<meta name="twitter:card" content="summary">
<link rel="icon" href="../favicon.png" type="image/png">
<meta name="theme-color" content="#002f6c">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https://github.com https://avatars.githubusercontent.com data:; font-src 'self'; connect-src 'self'; base-uri 'self'; form-action 'none'; object-src 'none'">
<link rel="license" href="{license_url}">
<link rel="stylesheet" href="../style.css">
{jsonld}
</head>
<body class="static">
<a class="skip" href="#main">Siirry sisältöön / Skip to content</a>
<header class="site-header"><div class="wrap header-row">
<a class="brand" href="../"><img class="logo" src="../logo.png" alt="" width="36" height="36"> {site_title}</a>
<nav class="main-nav" aria-label="Päävalikko / Main"><a href="../#/browse">Selaa <span lang="en">/ Browse</span></a> <a href="../#/contribute">Osallistu <span lang="en">/ Contribute</span></a> <a href="../#/about">Tietoja <span lang="en">/ About</span></a></nav>
</div></header>
<main id="main" class="wrap">
<article class="term-card">
{body}
<p class="actions"><a class="button" href="../#/t/{id}">Avaa sanakirjassa / Open in dictionary</a>
{edit}</p>
</article>
</main>
<footer class="site-footer"><div class="wrap">
<p><a href="{license_url}" rel="license">{license}</a> · <a href="../#/privacy">Tietosuoja <span lang="en">/ Privacy</span></a> · <a href="../#/accessibility">Saavutettavuus <span lang="en">/ Accessibility</span></a> · <a href="./">Kaikki termit <span lang="en">/ All terms</span></a></p>
</div></footer>
</body>
</html>
"""

NOT_FOUND = """<!doctype html>
<html lang="fi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>404 – {site_title}</title>
<link rel="icon" href="{base}favicon.png" type="image/png">
<link rel="stylesheet" href="{base}style.css">
</head>
<body class="static">
<a class="skip" href="#main">Siirry sisältöön <span lang="en">/ Skip to content</span></a>
<header class="site-header"><div class="wrap header-row">
<a class="brand" href="{base}"><img class="logo" src="{base}logo.png" alt="" width="36" height="36"> {site_title}</a>
</div></header>
<main id="main" class="wrap">
<h1>Sivua ei löytynyt · Page not found</h1>
<p>Termi on voinut siirtyä tai poistua. Hae sitä sanakirjasta. / The term may have been moved or removed. Try searching for it.</p>
<p class="actions"><a class="button" href="{base}">Hae sanakirjasta / Search the dictionary</a></p>
</main>
</body>
</html>
"""


def esc(s) -> str:
    return html.escape(str(s), quote=True)


_REF_RE = re.compile(r"(https?://[^\s<>\"]*[^\s<>\".,;:!?)\]'])|(?:\bdoi:\s*)?\b(10\.\d{4,9}/[^\s<>\"]*[^\s<>\".,;:!?)\]'])"
                     r"|\bPMID:?\s*(\d{1,9})\b", re.I)


def linkify(text: str) -> str:
    """Escape *text* and turn URLs, DOIs and PubMed ids into links (same rules as the website)."""
    out, last = [], 0
    for m in _REF_RE.finditer(text):
        if m.group(1):
            href = m.group(1)
            label = re.sub(r"/$", "", re.sub(r"^https?://(www\.)?", "",
                           re.sub(r"^https?://(?:dx\.)?doi\.org/", "doi:", href, flags=re.I)))
        elif m.group(2):
            href, label = "https://doi.org/" + m.group(2), "doi:" + m.group(2)
        else:
            href, label = f"https://pubmed.ncbi.nlm.nih.gov/{m.group(3)}/", "PMID " + m.group(3)
        out.append(esc(text[last:m.start()]) + f"<a href='{esc(href)}' rel='noopener'>{esc(label)}</a>")
        last = m.end()
    return "".join(out) + esc(text[last:])


def static_page(rec: dict, cfg: dict) -> str:
    def row(label_fi, label_en, values, lang=None, links=False):
        if not values:
            return ""
        attr = f" lang='{lang}'" if lang else ""
        items = "".join(f"<li{attr}>{linkify(v) if links else esc(v)}</li>" for v in values)
        return (f"<dt>{label_fi} <span lang='en'>/ {label_en}</span></dt>"
                f"<dd><ul class='plain'>{items}</ul></dd>")

    main_en = rec["english"][0]
    body = [f"<h1 lang='en'>{esc(main_en)}</h1>", "<dl class='fields'>",
            row("Suomeksi", "In Finnish", rec.get("finnish"), "fi"),
            row("Englanniksi", "In English", rec["english"], "en"),
            row("Lyhenne", "Abbreviation", rec.get("abbrev"))]
    if rec.get("definition"):
        body.append(f"<dt>Määritelmä <span lang='en'>/ Definition</span></dt><dd lang='fi'>{esc(rec['definition'])}</dd>")
    if rec.get("note"):
        body.append(f"<dt>Käyttöhuomautus <span lang='en'>/ Usage note</span></dt><dd lang='fi'>{esc(rec['note'])}</dd>")
    if rec.get("definition_en"):
        body.append(f"<dt lang='en'>Definition (English)</dt><dd lang='en'>{esc(rec['definition_en'])}</dd>")
    if rec.get("see_also"):
        links = "".join(f"<li><a href='{esc(s['id'])}.html' lang='en'>{esc(s['label'])}</a></li>" for s in rec["see_also"])
        body.append(f"<dt>Katso myös <span lang='en'>/ See also</span></dt><dd><ul class='plain'>{links}</ul></dd>")
    body += [row("Lähteet", "Sources", rec.get("sources"), links=True), "</dl>"]
    people = [c.get("name") or c.get("github") for c in rec.get("contributors", [])]
    body.append(f"<p class='credits'>Tekijät <span lang='en'>/ Contributors</span>: "
                f"{esc(', '.join(people) or cfg['legacy_credit']['fi'])}</p>")
    first_def = re.split(r"(?<=[.!?])\s", rec.get("definition") or rec.get("definition_en") or "", 1)[0]
    fi = ", ".join(rec.get("finnish", []))
    description = f"{main_en} suomeksi: {fi}. {first_def}".strip() if fi else (first_def or main_en)
    edit = ""
    if cfg["repository"]:
        title_q = urllib.parse.quote("[Muokkaus / Edit]: " + main_en)
        edit = (f"<a class='button secondary' href='https://github.com/{esc(cfg['repository'])}/issues/new?"
                f"template=3-edit-term.yml&amp;term={esc(rec['id'])}&amp;title={title_q}'>"
                f"Ehdota muutosta <span lang='en'>/ Suggest an edit</span></a>")
    url = f"{cfg['site_url']}t/{rec['id']}.html" if cfg["site_url"] else ""
    canonical = f"<link rel='canonical' href='{esc(url)}'>" if url else ""
    og_url = f"<meta property='og:url' content='{esc(url)}'>\n" if url else ""
    ld = {"@context": "https://schema.org", "@type": "DefinedTerm", "name": main_en,
          "inLanguage": "en", "alternateName": [*rec["english"][1:], *rec.get("finnish", []), *rec.get("abbrev", [])],
          "description": rec.get("definition") or rec.get("definition_en") or fi,
          "license": cfg["license_url"], "creditText": f"{cfg['title']['en']}, {cfg['maintainer']['en']}",
          "inDefinedTermSet": {"@type": "DefinedTermSet", "name": cfg["title"]["en"],
                               "url": cfg["site_url"] or None, "license": cfg["license_url"]}}
    if url:
        ld["url"] = url
    safe_json = (json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
                 .replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    jsonld = '<script type="application/ld+json">' + safe_json + "</script>"
    return PAGE.format(title=esc(main_en), site_title=esc(cfg["title"]["fi"]),
                       description=esc(description[:300]), canonical=canonical, og_url=og_url, jsonld=jsonld,
                       body="\n".join(body), id=esc(rec["id"]), edit=edit,
                       license=esc(f"{cfg['license']} · {cfg['maintainer']['fi']}"), license_url=esc(cfg["license_url"]))


def build(out: Path, terms_dir: Path = TERMS_DIR, repo: str | None = None,
          site_url: str | None = None) -> dict:
    terms = load_terms(terms_dir)
    report = validate(terms)
    if not report.ok:
        raise SystemExit("Validation failed:\n" + "\n".join(report.errors))
    cfg = load_config(repo, site_url)
    index = Index(terms)
    records = [term_record(t, index) for t in sorted_terms(terms)]
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE_SRC, out)
    (out / "downloads").mkdir()
    (out / "t").mkdir()

    now = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)
    sw = out / "sw.js"
    if sw.exists():     # a new cache name per build, so that visitors get the new data
        sw.write_text(sw.read_text(encoding="utf-8").replace("__BUILD__", now.strftime("%Y%m%d%H%M%S")), encoding="utf-8")
    generated = now.isoformat()
    public_cfg = {k: cfg[k] for k in ("title", "tagline", "maintainer", "maintainer_url", "legacy_credit",
                                      "repository", "site_url", "license", "license_url", "contact_email")}
    payload = {"schema_version": SCHEMA_VERSION, "generated": generated, "license": cfg["license"],
               "license_url": cfg["license_url"], "count": len(records), "config": public_cfg,
               "contributors": contributors_summary(records), "terms": records}
    dl = out / "downloads"
    (dl / "dictionary.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (dl / "dictionary.csv").write_text("\ufeff" + to_csv(records), encoding="utf-8")
    header = (f"# {cfg['title']['en']} - {cfg['license']} ({cfg['license_url']}) - generated {generated}\n")
    (dl / "dictionary.yaml").write_text(
        header + yaml.safe_dump(records, allow_unicode=True, sort_keys=False, width=10_000), encoding="utf-8")
    shutil.copy(REPO_ROOT / "templates" / "bulk-template.csv", dl / "bulk-template.csv")

    for rec in records:
        (out / "t" / f"{rec['id']}.html").write_text(static_page(rec, cfg), encoding="utf-8")
    items = "".join(f"<li><a href='{esc(r['id'])}.html' lang='en'>{esc(r['english'][0])}</a>"
                    f"{' – ' + esc(', '.join(r['finnish'])) if r['finnish'] else ''}</li>\n" for r in records)
    (out / "t" / "index.html").write_text(
        "<!doctype html>\n<html lang='fi'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>Kaikki termit / All terms – {esc(cfg['title']['fi'])}</title><link rel='stylesheet' href='../style.css'>"
        f"<link rel='license' href='{esc(cfg['license_url'])}'></head><body class='static'>"
        f"<main id='main' class='wrap'><h1>Kaikki termit <span lang='en'>/ All terms</span> ({len(records)})</h1>"
        f"<p><a href='../'>← {esc(cfg['title']['fi'])}</a></p><ul class='browse-list'>\n{items}</ul></main></body></html>\n",
        encoding="utf-8")
    base = cfg["site_url"] or "/"
    (out / "404.html").write_text(NOT_FOUND.format(site_title=esc(cfg["title"]["fi"]), base=esc(base)), encoding="utf-8")

    if cfg["site_url"]:
        day = now.date().isoformat()
        urls = [cfg["site_url"]] + [f"{cfg['site_url']}t/{r['id']}.html" for r in records]
        (out / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{esc(u)}</loc><lastmod>{day}</lastmod></url>\n" for u in urls) + "</urlset>\n",
            encoding="utf-8")
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {cfg['site_url']}sitemap.xml\n")
    (out / ".nojekyll").write_text("")
    return {"terms": len(records), "warnings": report.warnings, "out": str(out)}
