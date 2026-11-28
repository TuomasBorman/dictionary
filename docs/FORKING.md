# Reusing this software for another language pair

The dictionary is built for English–Finnish. A language is hard-coded in about 400 places (field name `finnish`, UI strings, bot messages,
collation, screening word lists). A naive fork for Estonian or Swedish costs 25-40 hours; making the language pair configurable once costs
14-18 hours and then 4-6 hours per additional language (translation excluded). This is the plan from a reusability review; none of it is
done yet, the Finnish instance keeps working unchanged.

| Phase | What | Effort |
|---|---|---|
| 1 | `config.yaml` `language:` block (code, name, collation, extra letters, UI languages); keep the YAML key `finnish` as the target-language field with an alias; per-language collation table instead of `_FI_ORDER`; fold exceptions (õ, ö, ä, ü, š, ž) | 3 h |
| 2 | Move UI strings from `site/app.js` into `site/i18n/<code>.json`; `lang`, the collator locale, letter regex and date locale from config; generate language buttons from config | 4 h |
| 3 | Bot/screening messages as `MSG[lang][key]` tables; profanity/spam lists in `data/screening-<code>.txt`; trusted hosts to config | 5 h |
| 4 | Issue forms generated from a template at `configure --lang`; `docs/` translation checklist | 2 h |
| 5 | Golden tests that Finnish output stays byte-identical; parametrised smoke test per language; unique `localStorage`/service-worker names per fork | 2 h |

Places to touch: config.yaml, model.py (FIELDS, `_FI_ORDER`, `fold`), app.js (STRINGS, collator, letters, `fi`/`en` ternaries, prefills),
index.html (language buttons), build.py (`lang` attributes, static page labels), submissions.py + render.py (messages), screening.py (lists, field
names), ISSUE_TEMPLATE/*.yml, docs. A multi-language dictionary (fi + sv + et in one data set) needs a `translations` map and per-language
folders/boards; do per-language instances first.

Until then: for a **different language pair** fork the repository, run `cli.py configure`, delete `terms/` and `legacy/`, edit the assertion `assertGreater(info["terms"], 500)`
in `tests/test_dictionary.py::BuildTests` (or skip that test), and translate the strings listed above.
