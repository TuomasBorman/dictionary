"""Maintenance reports: dictionary health and source-link checking (Markdown output)."""
from __future__ import annotations

import concurrent.futures
import re
import urllib.error
import urllib.request
from collections import Counter, defaultdict

from .model import Index, Term, clean, fold, loose_key, sorted_terms

URL_RE = re.compile(r"https?://[^\s<>\"]*[^\s<>\".,;:!?)\]']")


def _rel(terms: dict[str, Term]) -> tuple[set[str], set[str]]:
    index = Index(terms)
    linked: set[str] = set()
    for t in terms.values():
        for ref in t.data.get("see_also", []) or []:
            target = index.resolve(ref)
            if target:
                linked.update((t.id, target))
    return linked, set(terms) - linked


def health_report(terms: dict[str, Term]) -> str:
    n = len(terms)
    pct = lambda k: f"{k} ({100 * k // max(n, 1)} %)"  # noqa: E731
    no_fi = [t for t in sorted_terms(terms) if not t.finnish]
    no_def = [t for t in sorted_terms(terms) if not t.data.get("definition")]
    no_src = [t for t in terms.values() if not t.data.get("sources")]
    _, orphans = _rel(terms)
    people = Counter()
    for t in terms.values():
        for c in t.data.get("contributors", []):
            people[c.get("github") or c.get("name")] += 1
    shared = defaultdict(list)
    for t in terms.values():
        for f in t.finnish:
            shared[fold(clean(f))].append(t.id)
    loose = defaultdict(list)
    for t in terms.values():
        for e in t.english:
            loose[loose_key(e)].append(t.id)
    variants = {k: sorted(set(v)) for k, v in loose.items() if len(set(v)) > 1}
    lines = ["# Sanakirjan kunto / Dictionary health", "",
             "| | |", "|---|---|",
             f"| Termejä / Terms | {n} |",
             f"| Suomenkielinen vastine / With Finnish | {pct(n - len(no_fi))} |",
             f"| Määritelmä / With definition | {pct(n - len(no_def))} |",
             f"| Lähteitä / With references | {pct(n - len(no_src))} |",
             f"| Ei linkkejä toisiin termeihin / Not linked to other terms | {pct(len(orphans))} |",
             f"| Osallistujia / Contributors | {len(people)} |", ""]
    def section(title, items, limit=40):
        if not items:
            return
        lines.extend([f"## {title} ({len(items)})", ""])
        lines.extend(f"- {i}" for i in items[:limit])
        if len(items) > limit:
            lines.append(f"- … +{len(items) - limit}")
        lines.append("")
    section("Odottaa käännöstä / Needs a Finnish translation", [f"`{t.id}`" for t in no_fi])
    section("Sama suomenkielinen vastine usealla termillä / Same Finnish name on several entries (check for duplicates)",
            [f"“{k}”: " + ", ".join(f"`{i}`" for i in v) for k, v in sorted(shared.items()) if len(v) > 1])
    section("Mahdolliset kaksoiskappaleet (kirjoitusasu) / Possible duplicates (spelling variants)",
            [", ".join(f"`{i}`" for i in v) for v in variants.values()])
    section("Ei määritelmää / No definition", [f"`{t.id}`" for t in no_def])
    return "\n".join(lines)


def _check(url: str, timeout: int = 15) -> tuple[str, str | None]:
    headers = {"User-Agent": "finbiodic-link-check (+https://github.com)"}
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status < 400:
                    return url, None
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (403, 405, 501):
                continue          # some servers refuse HEAD
            return url, f"HTTP {exc.code}"
        except Exception as exc:  # noqa: BLE001 - any network problem is a finding
            if method == "HEAD":
                continue
            return url, type(exc).__name__
    return url, "failed"


def link_report(terms: dict[str, Term], workers: int = 8) -> tuple[str, int]:
    urls: dict[str, list[str]] = defaultdict(list)
    for t in terms.values():
        for src in t.data.get("sources", []) or []:
            for u in URL_RE.findall(src):
                urls[u].append(t.id)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(lambda u: _check(u), sorted(urls)))
    bad = [(u, why) for u, why in results if why]
    lines = ["# Lähteiden linkit / Reference link check", "",
             f"Tarkistettu / Checked: {len(urls)} · Rikkinäisiä / Broken: {len(bad)}", ""]
    for u, why in bad:
        lines.append(f"- {u} ({why}) in " + ", ".join(f"`{i}`" for i in sorted(set(urls[u]))))
    return "\n".join(lines) + "\n", len(bad)
