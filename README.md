# Bioinformatiikan sanakirja · Finnish Bioinformatics Dictionary

[![Validate](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/actions/workflows/validate.yml/badge.svg)](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/actions/workflows/validate.yml)
[![Deploy](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/actions/workflows/deploy.yml/badge.svg)](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/actions/workflows/deploy.yml)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-002f6c.svg)](https://creativecommons.org/licenses/by/4.0/)

**🔎 Sanakirja / Dictionary: https://finnish-society-for-bioinformatics.github.io/dictionary/**

🇫🇮 Avoin, yhteisön ylläpitämä englanti–suomi-sanakirja bioinformatiikan termeille.
Ylläpitäjä: [Finnish Society for Bioinformatics](https://bioinf.fi/).

🇬🇧 An open, community-maintained English–Finnish dictionary of bioinformatics terms,
maintained by the [Finnish Society for Bioinformatics](https://bioinf.fi/).

---

## Osallistu · Contribute

Kuka tahansa GitHub-tunnuksen omaava voi ehdottaa muutoksia. Hallitus tarkistaa jokaisen
ehdotuksen; hyväksytyt muutokset julkaistaan automaattisesti ja ehdottaja saa nimensä tekijöihin.

Anyone with a GitHub account can suggest changes. The board reviews every suggestion; approved
changes are published automatically and the submitter is credited.

| | |
|---|---|
| ⚡ [Pikalisäys / Quick add](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=0-quick-add.yml) | Helpoin tapa: termi, suomennos ja selitys omin sanoin (ei nimen piilotusvalintaa) / Easiest: term, Finnish and an explanation in your own words (no credit opt-out) |
| ➕ [Uusi termi / New term](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=1-new-term.yml) | Ehdota puuttuvaa termiä / Suggest a missing term |
| 🔗 [Lisää termiin tietoa / Add to a term](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=2-add-to-term.yml) | Lisää vastine, lähde tai linkki toiseen termiin; mitään ei korvata / Add a translation, reference or link; nothing is replaced |
| ✏️ [Muokkaa / Edit](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=3-edit-term.yml) | Korjaa käännös tai määritelmä / Fix a translation or definition |
| 🗑️ [Poista termi / Remove](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=4-remove-term.yml) | Kaksoiskappale tai virhe / Duplicate or error |
| 📦 [Joukkoehdotus / Bulk](https://github.com/Finnish-Society-for-Bioinformatics/dictionary/issues/new?template=5-bulk.yml) | Monta termiä taulukolla / Many terms via a spreadsheet |

Lisätietoja / More: [CONTRIBUTING.md](CONTRIBUTING.md)

## Miten tämä toimii · How it works

```
 Issue-lomake           Botti (GitHub Actions)            Hallitus             Verkkosivu
 Issue form      ──▶    tarkistaa, avaa PR:n      ──▶     hyväksyy (merge) ──▶ päivittyy
                        validates, opens a PR             approves (merge)     site updates
                        (ehdottaja = commitin tekijä)
                        (submitter = commit author)
```

- Each term is one YAML file in [`terms/`](terms/), e.g. [`terms/alignment.yaml`](terms/alignment.yaml).
- [`submission.yml`](.github/workflows/submission.yml) turns issue forms into pull requests.
- [`validate.yml`](.github/workflows/validate.yml) checks every PR and posts a change summary for reviewers.
- [`resync.yml`](.github/workflows/resync.yml) refreshes the other open submissions after each merge, so they never conflict.
- [`pr-closed.yml`](.github/workflows/pr-closed.yml) tells the submitter when a pull request is merged or rejected.
- [`health.yml`](.github/workflows/health.yml) makes a monthly quality and dead-link report; [`stale.yml`](.github/workflows/stale.yml) tidies unanswered submissions.
- [`deploy.yml`](.github/workflows/deploy.yml) builds the site to GitHub Pages on every merge.
- The site is static, with client-side search and no server. It also offers downloads in CSV, JSON and YAML.

## Tiedostomuoto · Term format

```yaml
english:            # pakollinen / required; first = main term, rest = synonyms
  - multiple sequence alignment
finnish:            # suomenkieliset vastineet / Finnish translations
  - monen sekvenssin rinnastus
abbrev:
  - MSA
definition: Sekvenssiaineiston esittäminen niin, että samankaltaiset kohdat on aseteltu päällekkäin.
definition_en: ...  # valinnainen / optional
see_also:           # toisten termien englanninkieliset nimet / English names of other entries
  - alignment
sources:            # linkki, DOI, PMID, kirja tai artikkeli / link, DOI, PMID, book or article
  - https://doi.org/10.1093/nar/gkab1112
  - Durbin ym. 1998. Biological Sequence Analysis. Cambridge University Press.
contributors:       # lisätään automaattisesti / added automatically
  - name: Maija Meikäläinen
    github: maijam
added: 2026-11-10
```

## Käytä dataa · Use the data

All files are generated on every release of the site, under stable URLs (`https://finnish-society-for-bioinformatics.github.io/dictionary/downloads/…`):

| File | Use |
|---|---|
| `dictionary.json` / `.yaml` | everything, every term has all keys; `schema_version`, `generated`, `license` included |
| `dictionary.csv` | spreadsheets (UTF-8 BOM; pandas: `encoding="utf-8-sig"`); `see_also` holds term ids |

```python
import pandas as pd
df = pd.read_csv("https://finnish-society-for-bioinformatics.github.io/dictionary/downloads/dictionary.csv", encoding="utf-8-sig")
```

Term URLs are permanent: `https://finnish-society-for-bioinformatics.github.io/dictionary/t/<id>.html`. Renaming a term keeps its id. Every GitHub
release also attaches the data files; with Zenodo connected each release gets a DOI. Cite: see [CITATION.cff](CITATION.cff)
or the "Cite this entry" text on each term page.

## Ylläpitäjille · For maintainers

```bash
pip install -r requirements.txt
python scripts/cli.py validate            # tarkista / check everything
python scripts/cli.py build               # rakenna sivusto / build site into _site/
python -m http.server -d _site            # esikatsele / preview at http://localhost:8000
python scripts/cli.py import-csv file.csv --name "Etunimi Sukunimi" --dry-run
python scripts/cli.py export-csv all.csv
python scripts/cli.py health              # laaturaportti / quality report
python scripts/cli.py check-links         # kuolleet lähdelinkit / dead reference links
python scripts/cli.py rename TERM "New name"   # nimeä termi uudelleen, linkit seuraavat / rename safely
python scripts/cli.py configure --check   # mitä asennuksesta puuttuu / what setup still lacks
python scripts/cli.py redact-contributor NAME --dry-run   # tietosuoja / privacy: remove a name
python scripts/cli.py contributions NAME  # kenen nimi on missä / who is credited on what
make check                                # kaikki tarkistukset / all checks before a pull request
python -m unittest discover -s tests
```

Setup, review and runbook: [docs/MAINTAINERS.md](docs/MAINTAINERS.md) · handover checklist: [docs/HANDOVER.md](docs/HANDOVER.md) · courses: [docs/CLASSROOM.md](docs/CLASSROOM.md) · importing a Word/Excel glossary: [docs/TUO-SANASTO.md](docs/TUO-SANASTO.md) · other language pairs: [docs/FORKING.md](docs/FORKING.md) · what testers found: [docs/USABILITY-LOG.md](docs/USABILITY-LOG.md) · adoption decision: [docs/LAUNCH-CHECKLIST.md](docs/LAUNCH-CHECKLIST.md) · accessibility statement draft: [docs/SAAVUTETTAVUUSSELOSTE.md](docs/SAAVUTETTAVUUSSELOSTE.md). Suomenkielinen arvioijan opas (ei koodia): [docs/ARVIOIJAN-OPAS.md](docs/ARVIOIJAN-OPAS.md).

**Dokumenttien kielet / Doc languages:** README, CONTRIBUTING and the issue forms are bilingual; `docs/ARVIOIJAN-OPAS.md`, `CLASSROOM.md` and `TUO-SANASTO.md` are in Finnish; `MAINTAINERS.md`, `HANDOVER.md`, `FORKING.md` and `USABILITY-LOG.md` are in English.

## Lisenssi · License

Sanakirjan sisältö (`terms/`) / Dictionary content: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Ohjelmakoodi / Code: [MIT](LICENSE-CODE). Katso / See [LICENSE](LICENSE) ja [CITATION.cff](CITATION.cff).
