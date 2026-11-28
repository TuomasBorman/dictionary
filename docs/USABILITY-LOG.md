# Usability log · Käytettävyysloki

The dictionary was improved in rounds. In each round simulated people (independent agents) used the real site in a browser and the real bot
logic on realistic submissions, and reported what worked and what did not. Everything below was fixed unless it says *open*.

## Round 1 (first contact)
| Person | Found | Result |
|---|---|---|
| Aino, 20, BSc student, phone | GitHub jargon; edit form not prefilled; "did you mean" showed slugs; no "suggest translation" button | prefilled edit links, "Add to a term" form, plain wording, names instead of slugs |
| Priya, postdoc, no Finnish | Finnish-only definitions; links to missing terms blocked everything; DOI formats | translate hint, links to missing terms are dropped with a note, DOI/PMID normalised |
| Mikko, MSc student, Finnish Excel | synonym row silently overwrote an entry; no row-numbered errors; pipe tables | removal notes, `+` add syntax, row numbers, pipe tables, accepted-header list |
| Liisa, board member | no spam screening; reason not shown; unclear reject/amend; generic checklist | flags section, reason, per-kind checklists, ➕/➖ diffs, reject = close the PR, Finnish reviewer guide |
| Joonas, maintainer | rename broke the dictionary and the bot said OK; stale PRs; CSV formula injection | whole-tree validation, rename rewrites links, withdraw stale PRs, CSV escaping |

## Round 2
Kaarina (terminologist): usage notes, per-term preferred translation, data cleanup. Jussi (teacher, no GitHub): contact path, print styles, plain
wording. Sanna (blind): skip link, combobox, titles, contrast. Viktor (red team): regex DoS, hidden bulk rows, size limits, injection in PR text,
attachment token leak. Tuomas (data engineer): stable exports, JSON schema, SEO, self-hosted fonts, citation.

## Round 3
Re-tests of round 1, plus Erik (Swedish-speaking Finn: scope statement), Ravi (slow network: service worker, smaller assets), Mei (PDF/CJK paste:
Greek-letter search, full-width separators, hyphenation), automated bots (fuzzing: one crash found and fixed, caps, CODEOWNERS), Anneli (maintainer in
2030: setup order, placeholders check, privacy/takedown, handover).

## Round 4
Helmi (genetic counsellor on an iPad): privacy warning and personal-data refusal, stemming, touch targets. Dani (open-source developer): readable
YAML errors, `format --check`, Makefile, CI checks. Pekka (74, Word glossary): Swedish/Latin columns, import guide. Ilona (course with 30 students):
queued state, beginner-mistake notes, classroom guide, `contributions` report. Mari (reuse for Estonian): forking plan (*open*, see FORKING.md).
Anneli, Sanna, Kaarina, Viktor again: setup fixes, accessibility (listbox, focus rings, announcements), dispute process and Finnish wording.

## Rounds 5-7
Round 5 (re-tests plus Dmitri, a Russian-speaking student; Toni, a journalist; two lukio students; bots abusing the queue and caps; Helmi again; Anneli again):
look-alike (Cyrillic) letters repaired and folded in search, layout-fix suggestions, personal-data refusal made precise (case-sensitive names, no false positives on ISBN or
citations), fork-PR-safe counting, FIFO queue, privacy page, launch checklist, classroom guide. Round 6 (Sam, a first-time visitor; the society chair; teens with quick-add;
final red team; Liisa; Anneli; an accessibility auditor): hero and about page rework, hints for beginners shown to the submitter, definitions for existing terms are added
instead of refused, quick-add form, accessibility statement, accessible link names. Round 7 (convergence): the student on a phone and the blind auditor said **PERFECT**; the
others found only small items (overlong bulk cells, row numbering, wording), all fixed.

## Known open items
- Plain-language definitions / lay-vs-clinical marker per term (use the usage note for now).
- Per-translation sources and an explicit preferred/discouraged marker (convention: first Finnish value is preferred; note field).
- Configurable language pair (docs/FORKING.md).
- Official Finnish name of the society and a contact e-mail must be set at setup (`cli.py configure --check` lists them).
