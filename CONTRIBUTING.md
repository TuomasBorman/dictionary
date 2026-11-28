# Osallistuminen · Contributing

Kiitos, että haluat parantaa sanakirjaa! · Thank you for helping to improve the dictionary!

You need a free [GitHub account](https://github.com/signup). You do not need to know git
or how to program.

## 1. Yksittäinen termi · A single term (easiest)

Use one of the issue forms:

- ⚡ [Pikalisäys / Quick add](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=0-quick-add.yml): three fields plus an optional source, easiest for beginners and phones; it has no credit opt-out (use *New term* for that)
- ➕ [Uusi termi / New term](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=1-new-term.yml): you do not need to know the Finnish translation, leave it empty and the term is listed under "Needs a translation"
- 🔗 [Lisää termiin tietoa / Add to a term](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=2-add-to-term.yml): add a translation, synonym, **reference** or **link to a related term**. Nothing existing is replaced, so this is the safe way to improve a term
- ✏️ [Muokkaa termiä / Edit term](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=3-edit-term.yml): correct or rewrite values. Every term page on the website has an "Edit" button that opens this form **prefilled with the current values**; what you submit replaces them
- 🗑️ [Poista termi / Remove a term](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=4-remove-term.yml)

What happens next:

1. A bot checks your submission within a minute.
   - ✅ If it is fine, the bot opens a **pull request** and links it in a comment.
   - ❌ If something is wrong (e.g. the term already exists), the bot explains what to fix in a comment. **Edit the issue** (⋯ → Edit) and it is checked again automatically.
2. A board member reviews the pull request. They may adjust the wording or ask questions in the issue.
3. When it is merged, the website updates within a few minutes. You are listed as a contributor on the term, on the Contributors page, and as the commit author in GitHub, so it shows on your GitHub profile.

**Muokkauslomake / Edit form rules:** a filled-in field replaces the whole current value, so list every value you want, one per line (the bot shows ➕ added and ➖ removed values in the pull request).
Leave a field empty to keep it unchanged; write `-` to clear it. Start every line with `+` to *add* to the current values instead.
If you rename a term's main English name, links from other terms follow automatically; the old name is no longer searchable unless you keep it as a synonym line.

### Linkit ja lähteet · Links and references

- **Synonym** (same thing, other name) → another line under *English term*.
- **See also** (related but different) → *See also*. Use English, Finnish or abbreviation of a term that is already in the dictionary. The link shows on both terms. If the other term does not exist yet, the bot leaves the link out and tells you; submit the other term first, or put both in one [bulk](#2-monta-termiä--many-terms-bulk) submission where they can link to each other.
- **References**: one per line. A link, a DOI (`10.1093/nar/gkab1112`), a PubMed id (`PMID: 2231712`), or a book/article citation. DOIs and PMIDs become links automatically.

## 2. Monta termiä · Many terms (bulk)

1. Download the whole dictionary as [CSV](https://finnish-society-for-bioinformatics.github.io/dictionary/downloads/dictionary.csv)
   or start from [`templates/bulk-template.csv`](templates/bulk-template.csv).
2. Edit it in Excel, LibreOffice or Google Sheets. **Keep only the rows you changed.**
3. Open the [bulk submission form](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=5-bulk.yml)
   and either drag the `.csv` file into the table field, or copy the cells (including the header row)
   and paste them directly.

| Sarake / Column | Merkitys / Meaning |
|---|---|
| `action` | `add`, `update` or `delete`. If left empty, existing terms are updated and new ones added. |
| `id` | Term identifier (file name without `.yaml`). Optional; the English term is used to find the entry otherwise. |
| `english` | Main English term; synonyms after it, separated by `;` |
| `finnish` | Finnish translations, separated by `;` |
| `abbrev`, `see_also`, `sources` | Several values separated by `;` |
| `definition`, `definition_en`, `note` | Free text (`note` = usage note: which translation is preferred or discouraged, context of use) |

- On `update`, an empty cell means "no change" and `-` clears the field. A filled cell **replaces** the current values (the bot lists what disappears); start the cell with `+` to **add** to them (`+ kohdistus; linjaus`).
- A row whose English term is only a *synonym* of an existing entry updates that entry; the bot warns you.
- Accepted column names: `action/toiminto`, `id/tunniste`, `english/englanti`, `finnish/suomi`, `abbrev/lyhenne`, `definition/määritelmä`, `definition_en/määritelmä_en`, `note/käyttöhuomautus`, `see_also/katso myös`, `sources/lähteet`, and the other-language columns `ruotsi/svenska/sv` and `latina/latin/lat` (stored in the usage note). Columns `contributors` and `added` (in the full export) are ignored.
- You can also paste a markdown table (`| englanti | suomi |`). In Finnish Excel use *Save as → CSV UTF-8 (semicolon delimited)*.
- Comma-, semicolon- and tab-separated files all work, including Finnish Excel CSV.
- Columns can have Finnish names (`englanti`, `suomi`, `lyhenne`, `määritelmä`, …).
- If any row has an error, nothing is applied and the bot lists the problems by row number.

## 3. Suoraan GitHubissa · Directly on GitHub (advanced)

Every term is a small YAML file in [`terms/`](terms/). You can edit a file on GitHub (pencil icon),
or fork the repository and open a pull request that changes many files. The *Validate* check
tells you if something is wrong, and posts a readable summary of your changes for the reviewers.
Please add yourself to `contributors` in the files you change:

```yaml
contributors:
  - name: Your Name
    github: your-username
```

Locally (Python 3.10 or newer; if your system only has `python3`, use that name):

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make check            # tests, format check, validate, JS syntax check  (or run the commands in the Makefile by hand)
make fix              # python scripts/cli.py format: rewrites files into the canonical layout
```

One file per term in `terms/<id>.yaml`; the file name is the permanent id (the term's first English name in lower case with dashes) and does not
change when the term is renamed (use `python scripts/cli.py rename "old" "new"`). To add many terms at once use the bulk form or
`python scripts/cli.py import-csv file.csv --dry-run`; keep a pull request small and focused. Your first pull request from a fork waits for a board
member to *Approve and run* the checks. Crediting yourself in `contributors` is optional; leave it out to not be listed in the files (your git commit author stays in the history).

## Hyvä termi · What makes a good entry

- Write definitions **in your own words**; do not copy from textbooks, Wikipedia or AI (copyright). Plain-language explanations by students are welcome and checked by the board.

- Prefer translations that are **established in Finnish usage**, and give a source if you can.
- Several good translations? List them all, the preferred one first.
- Definitions are written in Finnish: one or two clear sentences.
- Use `see_also` for related terms, and extra `english` lines for synonyms. Add a reference (DOI, PMID, link, book) whenever you can: it helps the board approve faster.
- Do not paste advertising, personal remarks or links to unrelated sites. Submissions are screened and reviewed by people.

## Muuta · Also good to know

- Issues that are not made from one of the forms are ignored by the bot on purpose.
- You keep the copyright of what you write; it is published under CC BY 4.0.
- Your GitHub username (and the optional name) are published permanently as contributor credit; tick *Do not credit me* in the form if you prefer not to be listed. See the privacy notes in `docs/MAINTAINERS.md`.
- Each person may have at most 5 open issues at the same time.

## Lisenssi · License

By contributing you agree that your contribution is published under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
