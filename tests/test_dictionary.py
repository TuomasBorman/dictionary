"""Tests for the data model, submissions, bulk import and website build."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from finbiodic import render  # noqa: E402
from finbiodic.build import build  # noqa: E402
from finbiodic.migrate import merge_split_parentheses, parse_recfile  # noqa: E402
from finbiodic.model import (Term, dump_term, load_terms, save_term, slugify, sort_key,  # noqa: E402
                             validate)
from finbiodic.submissions import (Workspace, apply_table, load_forms, process_issue,  # noqa: E402
                                   read_table, split_sections)

FORMS = load_forms()


def form_body(kind: str, values: dict) -> str:
    """Render an issue body exactly like GitHub does for issue forms."""
    labels = {v: k for k, v in FORMS[kind]["labels"].items()}
    parts = []
    for field_id, label in labels.items():
        if field_id == "consent":
            parts.append(f"### {label}\n\n- [X] I agree")
        else:
            parts.append(f"### {label}\n\n{values.get(field_id) or '_No response_'}")
    return "\n\n".join(parts)


def issue(kind, values, label=None, number=7):
    labels = [{"name": "submission"}] + ([{"name": label}] if label else [])
    return {"number": number, "title": "x", "body": form_body(kind, values), "labels": labels,
            "user": {"login": "octocat", "id": 1, "type": "User"}}


class TempTerms(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        for t in [
            Term("alignment", {"english": ["alignment"], "finnish": ["rinnastus"],
                               "definition": "Sekvenssien asettaminen kohdakkain."}),
            Term("local-alignment", {"english": ["local alignment"], "finnish": ["paikallinen rinnastus"],
                                     "see_also": ["alignment"]}),
            Term("domain", {"english": ["domain"], "finnish": ["domeeni"]}),
        ]:
            save_term(t, self.dir)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def terms(self):
        return load_terms(self.dir)


class ModelTests(TempTerms):
    def test_slugify_and_sort(self):
        self.assertEqual(slugify("Bayes' rule"), "bayes-rule")
        self.assertEqual(slugify("Ångström"), "angstrom")
        self.assertEqual(slugify("(-)-strand"), "strand")
        words = ["öljy", "äiti", "zeta", "åbo", "alpha"]
        self.assertEqual(sorted(words, key=sort_key), ["alpha", "zeta", "åbo", "äiti", "öljy"])

    def test_round_trip_is_canonical(self):
        for term in self.terms().values():
            self.assertEqual((self.dir / f"{term.id}.yaml").read_text(encoding="utf-8"), dump_term(term))

    def test_validation_errors(self):
        terms = self.terms()
        terms["bad"] = Term("bad", {"english": ["Alignment"], "colour": "x", "see_also": ["nothing"]})
        errors = "\n".join(validate(terms).errors)
        self.assertIn("unknown field 'colour'", errors)
        self.assertIn("already exists in alignment.yaml", errors)
        self.assertIn("see_also 'nothing'", errors)

    def test_repository_data_is_valid(self):
        report = validate(load_terms())
        self.assertEqual(report.errors, [])


class MigrationTests(unittest.TestCase):
    def test_parse_and_merge(self):
        recs = parse_recfile("english: a\nfinnish: x (y\nfinnish: z)\ndefinition: one\n+ two\n\nenglish: b\n")
        self.assertEqual(len(recs), 2)
        self.assertEqual(recs[0]["definition"], ["one\ntwo"])
        self.assertEqual(merge_split_parentheses(recs[0]["finnish"])[0], ["x (y, z)"])


class IssueTests(TempTerms):
    def test_forms_have_unique_labels(self):
        import yaml
        from finbiodic.submissions import KIND_BY_FORM, FORMS_DIR
        for name in KIND_BY_FORM:
            spec = yaml.safe_load((FORMS_DIR / name).read_text(encoding="utf-8"))
            items = [i for i in spec["body"] if i.get("type") != "markdown"]
            labels = [i["attributes"]["label"].strip() for i in items]
            ids = [i["id"] for i in items]
            self.assertEqual(len(labels), len(set(labels)), name)
            self.assertEqual(len(ids), len(set(ids)), name)

    def test_section_parsing(self):
        self.assertEqual(split_sections("### A\n\nx\ny\n\n### B\n\n_No response_"),
                         {"A": "x\ny", "B": "_No response_"})

    def test_new_term(self):
        res = process_issue(issue("new", {
            "english": "next-generation sequencing\nhigh-throughput sequencing",
            "finnish": "uuden sukupolven sekvensointi", "abbrev": "NGS",
            "definition": "Rinnakkainen sekvensointi.", "see_also": "alignment",
            "credit_name": "Maija Meikäläinen"}), self.dir, FORMS, today="2026-11-10")
        self.assertTrue(res.report.ok, res.report.errors)
        term = self.terms()["next-generation-sequencing"]
        self.assertEqual(term.english, ["next-generation sequencing", "high-throughput sequencing"])
        self.assertEqual(term.data["contributors"], [{"name": "Maija Meikäläinen", "github": "octocat"}])
        self.assertEqual(term.data["added"], "2026-11-10")
        self.assertIn("Lisää / Add: next-generation sequencing", render.pr_title(res, {"number": 7}))
        self.assertIn("Closes #7", render.pr_body(res, {"number": 7, "user": {"login": "octocat"}}))

    def test_kind_detected_without_labels(self):
        data = issue("new", {"english": "genome", "finnish": "genomi"})
        data["labels"] = [{"name": "submission"}]          # kind label missing: recognised from the headings
        res = process_issue(data, self.dir, FORMS)
        self.assertEqual(res.kind, "new")
        data["labels"] = []                                  # no label at all (e.g. made through the API): ignored
        self.assertIsNone(process_issue(data, self.dir, FORMS))

    def test_new_term_that_exists_adds_the_information_to_it(self):
        res = process_issue(issue("new", {"english": "Alignment", "finnish": "kohdistus", "definition": "Jotain muuta."}), self.dir, FORMS)
        self.assertFalse(res.report.ok)                          # the existing definition is never replaced: clear message
        self.assertIn("määritelmä", res.report.errors[0])
        res = process_issue(issue("new", {"english": "Alignment", "finnish": "kohdistus"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["alignment"].finnish, ["rinnastus", "kohdistus"])
        self.assertTrue(any("oli jo sanakirjassa" in n for n in res.notes))
        self.assertEqual(len(self.terms()), 3)                   # no second file

    def test_english_only_term_is_accepted_as_translation_request(self):
        res = process_issue(issue("new", {"english": "lonely"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertTrue(any("no Finnish translation" in w for w in res.report.warnings))

    def test_unknown_see_also_is_dropped_with_warning_not_error(self):
        res = process_issue(issue("new", {"english": "bagging", "finnish": "pussitus",
                                          "see_also": "alignment\nlocal alignmnt\nnonexistent thing"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["bagging"].data["see_also"], ["alignment"])
        text = "\n".join(res.report.warnings)
        self.assertIn("nonexistent thing", text)
        self.assertIn("Did you mean", text)  # typo gets a suggestion

    def test_see_also_accepts_finnish_names_and_normalises(self):
        res = process_issue(issue("new", {"english": "bagging", "finnish": "pussitus",
                                          "see_also": "RINNASTUS"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["bagging"].data["see_also"], ["alignment"])

    def test_plus_adds_instead_of_replacing(self):
        res = process_issue(issue("edit", {"term": "alignment", "finnish": "+ kohdistus\n+ linjaus",
                                           "sources": "+ doi:10.1016/S0022-2836(05)80360-2"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        term = self.terms()["alignment"]
        self.assertEqual(term.finnish, ["rinnastus", "kohdistus", "linjaus"])
        self.assertEqual(term.data["sources"], ["https://doi.org/10.1016/S0022-2836(05)80360-2"])

    def test_mixing_plus_and_plain_lines_is_an_error(self):
        res = process_issue(issue("edit", {"term": "alignment", "finnish": "+ kohdistus\nlinjaus"}),
                            self.dir, FORMS)
        self.assertFalse(res.report.ok)

    def test_add_to_term_is_additive(self):
        res = process_issue(issue("extend", {"term": "rinnastus", "finnish": "kohdistus",
                                             "see_also": "domain", "sources": "PMID: 2231712"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        term = self.terms()["alignment"]
        self.assertEqual(term.finnish, ["rinnastus", "kohdistus"])
        self.assertEqual(term.data["see_also"], ["domain"])
        self.assertEqual(term.data["sources"], ["https://pubmed.ncbi.nlm.nih.gov/2231712/"])
        self.assertEqual(res.kind, "extend")

    def test_add_to_term_refuses_to_overwrite_definition(self):
        res = process_issue(issue("extend", {"term": "alignment", "definition": "Jotain muuta."}),
                            self.dir, FORMS)
        self.assertFalse(res.report.ok)
        res = process_issue(issue("extend", {"term": "domain", "definition": "Rakenneyksikkö."}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)

    def test_not_found_suggests_close_matches(self):
        res = process_issue(issue("edit", {"term": "alignmnt", "finnish": "x"}), self.dir, FORMS)
        self.assertFalse(res.report.ok)
        self.assertIn("alignment", res.report.errors[0])

    def test_reference_identifiers_become_links(self):
        from finbiodic.model import normalize_source
        self.assertEqual(normalize_source("PMID: 2231712"), "https://pubmed.ncbi.nlm.nih.gov/2231712/")
        self.assertEqual(normalize_source("doi:10.1093/nar/gkab1112"), "https://doi.org/10.1093/nar/gkab1112")
        self.assertEqual(normalize_source("Breiman 2001"), "Breiman 2001")

    def test_spelling_variant_of_existing_term_is_flagged(self):
        res = process_issue(issue("new", {"english": "Local-Alignments", "finnish": "x"}), self.dir, FORMS)
        self.assertTrue(res.report.ok)
        self.assertTrue(any("spelling variant" in w for w in res.report.warnings))

    def test_edit_term(self):
        res = process_issue(issue("edit", {"term": "https://x.github.io/d/#/t/alignment",
                                           "finnish": "rinnastus\nkohdistus", "definition": "-"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        term = self.terms()["alignment"]
        self.assertEqual(term.finnish, ["rinnastus", "kohdistus"])
        self.assertNotIn("definition", term.data)
        self.assertEqual(term.data["contributors"], [{"github": "octocat"}])
        self.assertEqual(res.changes[0].before["finnish"], ["rinnastus"])

    def test_edit_unknown_term(self):
        res = process_issue(issue("edit", {"term": "nope", "finnish": "x"}), self.dir, FORMS)
        self.assertFalse(res.report.ok)

    def test_edit_without_changes(self):
        res = process_issue(issue("edit", {"term": "domain", "finnish": "domeeni"}), self.dir, FORMS)
        self.assertFalse(res.report.ok)

    def test_remove_term_cleans_references(self):
        res = process_issue(issue("remove", {"term": "alignment", "reason": "test"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        terms = self.terms()
        self.assertNotIn("alignment", terms)
        self.assertNotIn("see_also", terms["local-alignment"].data)
        self.assertEqual({c.action for c in res.changes}, {"delete", "update"})

    def test_bulk_pasted_tsv(self):
        table = ("action\tenglish\tfinnish\tdefinition\n"
                 "\tgenome\tgenomi\tPerimä.\n"
                 "update\tdomain\tdomeeni; rakenneyksikkö\t\n"
                 "delete\tlocal alignment\t\t\n")
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS, today="2026-11-10")
        self.assertTrue(res.report.ok, res.report.errors)
        terms = self.terms()
        self.assertIn("genome", terms)
        self.assertEqual(terms["domain"].finnish, ["domeeni", "rakenneyksikkö"])
        self.assertNotIn("local-alignment", terms)

    def test_bulk_errors_block_everything(self):
        table = "english,finnish\ngenome,genomi\n,orphan\n"
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertFalse(res.report.ok)
        self.assertNotIn("genome", self.terms())

    def test_bulk_finnish_excel_csv(self):
        rows = read_table("englanti;suomi\nexon;eksoni\n")
        ws = Workspace(self.dir)
        self.assertEqual(apply_table(ws, rows, None, "2026-01-01"), [])
        self.assertEqual(ws.terms["exon"].finnish, ["eksoni"])

    def test_non_submission_issue_is_skipped(self):
        data = {"number": 1, "body": "Hello, I have a question", "labels": [], "user": {"login": "a", "id": 2}}
        self.assertIsNone(process_issue(data, self.dir, FORMS))

    def test_comment_rendering(self):
        res = process_issue(issue("edit", {"term": "nope", "finnish": "x"}), self.dir, FORMS)
        text = render.comment(res, {"number": 7})
        self.assertIn("❌", text)
        self.assertIn("nope", text)


class RobustnessTests(TempTerms):
    def test_rename_keeps_links_valid_and_never_breaks_the_dictionary(self):
        res = process_issue(issue("edit", {"term": "alignment", "english": "sequence alignment"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["local-alignment"].data["see_also"], ["sequence alignment"])
        self.assertTrue(any("no longer be searchable" in n for n in res.notes))
        self.assertEqual(validate(self.terms()).errors, [])

    def test_replacing_a_list_reports_what_was_removed(self):
        res = process_issue(issue("edit", {"term": "alignment", "finnish": "kohdistus"}), self.dir, FORMS)
        self.assertTrue(any("Removed from" in n and "rinnastus" in n for n in res.notes))

    def test_bulk_synonym_row_is_flagged_and_later_rows_still_find_renamed_terms(self):
        table = ("english;finnish\nlocal alignment;paikallinen kohdistus\n"
                 "domain;domeeni (rakenne)\n")
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        table = "action;english;finnish\nupdate;domain;alue\nupdate;domain;osa-alue\n"
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertTrue(any("same entry" in w for w in res.report.warnings))

    def test_markdown_pipe_table_is_accepted(self):
        rows = read_table("| englanti | suomi |\n|---|---|\n| exon | eksoni |\n")
        self.assertEqual([{k: v for k, v in r.items() if k != "_row"} for r in rows], [{"english": "exon", "finnish": "eksoni"}])

    def test_unknown_column_lists_accepted_headers(self):
        with self.assertRaises(Exception) as ctx:
            read_table("englanti;liittyvät termit\nexon;x\n")
        self.assertIn("katso myös", str(ctx.exception))

    def test_screening_flags_spam_links_and_profanity(self):
        res = process_issue(issue("new", {"english": "pillstore", "finnish": "paska",
                                          "definition": "buy cheap pills http://spam.example.com",
                                          "sources": "http://cheap-pills.biz/buy now"}), self.dir, FORMS)
        self.assertTrue(res.report.ok)           # the board decides; the bot only warns loudly
        text = "\n".join(res.flags)
        for needle in ("web address", "spam-like", "offensive", "unfamiliar website"):
            self.assertIn(needle, text.lower())
        body = render.pr_body(res, {"number": 7, "user": {"login": "octocat"}})
        self.assertLess(body.index("Check especially"), body.index("Muutokset"))

    def test_reason_is_shown_in_pr(self):
        res = process_issue(issue("remove", {"term": "domain", "reason": "Kaksoiskappale"}), self.dir, FORMS)
        self.assertIn("Kaksoiskappale", render.pr_body(res, {"number": 7, "user": {"login": "o"}}))

    def test_control_and_bidi_characters_are_removed(self):
        from finbiodic.model import clean
        self.assertEqual(clean("ab\u202ecd\x00 \u200bef"), "abcd ef")

    def test_csv_export_escapes_formulas_and_import_undoes_it(self):
        from finbiodic.build import csv_safe
        self.assertEqual(csv_safe("=1+1"), "'=1+1")
        self.assertEqual(read_table("english\n'=1+1\n")[0]["english"], "=1+1")

    def test_health_report_runs(self):
        from finbiodic.health import health_report
        self.assertIn("Sanakirjan kunto", health_report(self.terms()))


class HardeningTests(TempTerms):
    def test_adversarial_bulk_input_is_fast(self):
        import time
        start = time.time()
        for body in ("| english | finnish |\n" + " " * 60000 + "x", "### a" + " " * 60000 + "x" + " " * 60000):
            try:
                process_issue(issue("bulk", {"data": body}), self.dir, FORMS)
            except Exception:
                pass
        self.assertLess(time.time() - start, 3)

    def test_markdown_and_issue_reference_injection_is_neutralised(self):
        res = process_issue(issue("new", {"english": "trap", "finnish": "ansa",
                            "definition": "closes #1 <img src=https://evil.example/p.png> [click](https://evil.example) ![a](https://e/x.png)"}),
                            self.dir, FORMS)
        body = render.pr_body(res, {"number": 7, "user": {"login": "o"}})
        self.assertNotIn("<img", body)
        self.assertNotIn("[click](", body); self.assertNotIn("![a](", body)
        self.assertNotIn("#1 ", body)

    def test_big_bulk_pr_shows_every_row_and_stays_under_github_limit(self):
        rows = "\n".join(f"term{i};käännös{i};https://x.example/{i}" for i in range(300))
        rows += "\nzzz harmless;Väärä käännös huijaus;https://evil.example/buy"
        res = process_issue(issue("bulk", {"data": "english;finnish;sources\n" + rows}), self.dir, FORMS)
        body = render.pr_body(res, {"number": 7, "user": {"login": "o"}})
        self.assertIn("huijaus", body)
        self.assertLess(len(body), 65000)
        self.assertTrue(any("evil.example" in f for f in res.flags))

    def test_mass_deletion_is_flagged(self):
        rows = "action;english\n" + "\n".join(["delete;alignment", "delete;domain", "delete;local alignment"])
        res = process_issue(issue("bulk", {"data": rows}), self.dir, FORMS)
        self.assertTrue(any("Mass deletion" in f for f in res.flags))

    def test_hidden_characters_and_lookalikes(self):
        res = process_issue(issue("new", {"english": "stealth", "finnish": "x",
                            "definition": "v\u200biagra \U000e0041 \u202etext, eksοni, Visit evil.com/seo"}), self.dir, FORMS)
        text = self.terms()["stealth"].data["definition"]
        self.assertNotIn("\u200b", text); self.assertNotIn("\u202e", text); self.assertNotIn("\U000e0041", text)
        joined = "\n".join(res.flags)
        self.assertIn("spam-like", joined.lower()); self.assertIn("mixes alphabets", joined); self.assertIn("without http", joined)

    def test_trusted_host_needs_dot_boundary(self):
        res = process_issue(issue("new", {"english": "x1", "finnish": "y",
                            "sources": "https://evilnih.gov/pills\nhttps://pubmed.ncbi.nlm.nih.gov/1/"}), self.dir, FORMS)
        flagged = "\n".join(res.flags)
        self.assertIn("evilnih.gov", flagged); self.assertNotIn("pubmed.ncbi", flagged)

    def test_attachment_path_traversal_rejected(self):
        from finbiodic.submissions import fetch_attachment
        with self.assertRaises(Exception):
            fetch_attachment("https://github.com/user-attachments/files/../../evil/repo/raw/main/x.csv")

    def test_open_submission_cap(self):
        import os
        os.environ["OPEN_SUBMISSIONS"] = "9"
        try:
            res = process_issue(issue("new", {"english": "capped", "finnish": "x"}), self.dir, FORMS)
        finally:
            del os.environ["OPEN_SUBMISSIONS"]
        self.assertFalse(res.report.ok)

    def test_first_timer_and_fake_official_credit_name_flagged(self):
        data = issue("new", {"english": "official1", "finnish": "x", "credit_name": "Hallitus / Society (official)"})
        data["author_association"] = "FIRST_TIME_CONTRIBUTOR"
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(any("First-time" in f for f in res.flags))
        self.assertTrue(any("credit name" in f for f in res.flags))

    def test_rejected_issue_is_ignored(self):
        data = issue("new", {"english": "again", "finnish": "x"}, label="rejected")
        self.assertIsNone(process_issue(data, self.dir, FORMS))


class Round3Tests(TempTerms):
    def test_greek_and_dash_and_quote_variants_are_one_term(self):
        from finbiodic.model import fold, slugify
        self.assertEqual(fold("α‐helix"), fold("alpha-helix"))
        self.assertEqual(slugify("β-sheet"), "beta-sheet")
        self.assertEqual(slugify("nul"), "nul-term")

    def test_pdf_and_cjk_paste_is_repaired_but_notation_is_kept(self):
        from finbiodic.model import clean
        self.assertEqual(clean("ﬁnger ＤＮＡ 5’ UTR"), "finger DNA 5' UTR")
        self.assertEqual(clean("Ca²⁺ H₂O"), "Ca²⁺ H₂O")
        self.assertEqual(clean("foo\tbar\nbaz"), "foo bar baz")

    def test_fullwidth_separator_and_pdf_hyphenation(self):
        res = process_issue(issue("new", {"english": "valkuainen\nsequen-\ncing", "finnish": "proteiini；valkuaisaine"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        term = self.terms()["valkuainen"]
        self.assertEqual(term.finnish, ["proteiini", "valkuaisaine"])
        self.assertEqual(term.english, ["valkuainen", "sequencing"])

    def test_inline_doi_in_citation_is_linked(self):
        from finbiodic.model import normalize_source
        self.assertIn("https://doi.org/10.1023/A:1010933404324", normalize_source("Breiman 2001. doi 10.1023/A:1010933404324"))
        self.assertIn("https://doi.org/10.1007/BF00058655", normalize_source("see doi.org/10.1007/BF00058655."))

    def test_new_term_keeps_leading_plus(self):
        res = process_issue(issue("new", {"english": "+1 frameshifting", "finnish": "+1-kehyksensiirros"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["1-frameshifting"].english, ["+1 frameshifting"])

    def test_bom_nbsp_and_cr_in_issue_body(self):
        data = issue("new", {"english": "bomterm", "finnish": "x"})
        data["body"] = "\ufeff" + data["body"].replace("### ", "###\u00a0").replace("\n", "\r")
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)

    def test_lone_cr_in_bulk_table_does_not_crash(self):
        res = process_issue(issue("bulk", {"data": "english;finnish\nfoo\rbar;x"}), self.dir, FORMS)
        self.assertIsNotNone(res)

    def test_duplicate_form_heading_is_an_error(self):
        data = issue("new", {"english": "a", "finnish": "b"})
        data["body"] += "\n\n### Englanninkielinen termi / English term\n\nsecond"
        res = process_issue(data, self.dir, FORMS)
        self.assertFalse(res.report.ok)

    def test_bulk_duplicate_rows_warn_and_unchanged_rows_are_listed(self):
        table = "english;finnish\nGWAS;a\nGWAS;b\nexon;eksoni\nexon;eksoni\n"
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertTrue(any("same entry" in w for w in res.report.warnings))

    def test_partial_mode_applies_valid_rows_only(self):
        table = "action;english;finnish\nadd;good;hyvä\nupdate;does not exist;x\n"
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertFalse(res.report.ok)
        data = issue("bulk", {"data": table})
        data["body"] = data["body"].replace("- [X] I agree", "- [X] I agree\n- [X] Käytä vain virheettömät rivit / Apply only the valid rows")
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertIn("good", self.terms())
        self.assertTrue(any("skipped" in x.lower() for x in res.skipped))

    def test_no_credit_request_and_link_in_credit_name(self):
        data = issue("new", {"english": "ghost", "finnish": "aave", "credit_name": "http://evil.biz"})
        data["body"] = data["body"].replace("- [X] I agree", "- [X] I agree\n- [X] Älä lisää nimeäni tekijöihin / Do not credit me")
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertNotIn("contributors", self.terms()["ghost"].data)

    def test_pr_title_has_no_autolinks(self):
        res = process_issue(issue("new", {"english": "Fix #1 @octocat [x](http://e) <img>", "finnish": "x"}), self.dir, FORMS)
        title = render.pr_title(res, {"number": 7})
        for ch in "#@[]<>":
            self.assertNotIn(ch, title.replace("(#7)", ""))

    def test_closing_keywords_are_defused(self):
        self.assertNotIn("Fixes GH-1", render.esc("Fixes GH-1"))

    def test_junk_values_are_not_stored(self):
        res = process_issue(issue("new", {"english": "junk", "finnish": "null\nN/A\nreal"}), self.dir, FORMS)
        self.assertEqual(self.terms()["junk"].finnish, ["real"])

    def test_list_length_cap(self):
        res = process_issue(issue("new", {"english": "long", "finnish": "\n".join(f"v{i}" for i in range(200))}), self.dir, FORMS)
        self.assertFalse(res.report.ok)


class Round4Tests(TempTerms):
    def test_personal_data_is_refused(self):
        for text in ("potilas Matti Meikäläinen", "synt. 12.3.1980", "tunnus 010190-123N"):
            res = process_issue(issue("new", {"english": "pd", "finnish": "x", "note": text}), self.dir, FORMS)
            self.assertFalse(res.report.ok, text)
            self.assertIn("henkilötietoja", res.report.errors[0])

    def test_over_ceiling_is_marked_queued(self):
        import os
        os.environ["OPEN_BOT_PRS"] = "50"
        try:
            res = process_issue(issue("new", {"english": "queuedterm", "finnish": "x"}), self.dir, FORMS)
        finally:
            del os.environ["OPEN_BOT_PRS"]
        self.assertFalse(res.report.ok)
        self.assertTrue(res.queued)

    def test_bulk_swedish_and_latin_columns_go_to_note(self):
        table = "Englanti\tSuomi\tRuotsi\tLatina\tHuomautus\npromoter\tpromoottori\tpromotor\tpromotor\tpuhek.: promoottori\n"
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        note = self.terms()["promoter"].data["note"]
        self.assertIn("SV: promotor", note); self.assertIn("Lat.: promotor", note); self.assertIn("puhek.", note)

    def test_bibtex_entries_in_sources_become_one_line_references(self):
        from finbiodic.submissions import split_values
        bib = ("@article{a90,\n  author = {Altschul, Stephen F. and Gish, Warren},\n  title = {Basic local {A}lignment search tool},\n"
               "  journal = {J Mol Biol}, year = {1990}, volume = {215}, number = {3}, pages = {403--410},\n"
               "  doi = {10.1016/S0022-2836(05)80360-2}\n}\nPMID: 2231712")
        out = split_values(bib, "sources")
        self.assertEqual(len(out), 2)
        self.assertTrue(out[0].startswith("Altschul SF, Gish W (1990). Basic local Alignment search tool. J Mol Biol 215(3):403–410."))
        self.assertIn("10.1016/S0022-2836(05)80360-2", out[0])
        # e-mail addresses, stray @ and unbalanced braces are left alone
        self.assertEqual(split_values("a@b.fi; @x {", "sources"), ["a@b.fi", "@x {"])

    def test_sources_split_on_semicolon_and_wrapping_quotes_removed(self):
        res = process_issue(issue("new", {"english": "“promoter”", "finnish": "promoottori",
                            "sources": "Käypä hoito 2020; ACMG 2015 PMID: 25741868"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        term = self.terms()["promoter"]
        self.assertEqual(term.english, ["promoter"])
        self.assertEqual(len(term.data["sources"]), 2)

    def test_beginner_mistakes_get_notes(self):
        res = process_issue(issue("new", {"english": "zz four", "finnish": "zz four\nzz viisi, zz kuusi",
                            "sources": "Wikipedia"}), self.dir, FORMS)
        text = "\n".join(res.notes)
        self.assertIn("sama kuin englanninkielinen", text)
        self.assertIn("pilkun", text)
        self.assertIn("ei löytynyt linkkiä", text)

    def test_preferred_translation_change_is_called_out(self):
        res = process_issue(issue("edit", {"term": "alignment", "finnish": "kohdistus\nrinnastus"}), self.dir, FORMS)
        self.assertTrue(any("ensisijainen suomennos vaihtuu" in n for n in res.notes))


    def test_malformed_term_file_gives_readable_error(self):
        (self.dir / "broken.yaml").write_text("english: [a\n  : :", encoding="utf-8")
        from finbiodic.model import TermFileError
        with self.assertRaises(TermFileError) as ctx:
            load_terms(self.dir)
        self.assertIn("broken.yaml", str(ctx.exception))

    def test_bad_date_is_a_validation_error_not_a_crash(self):
        (self.dir / "baddate.yaml").write_text("english: [x]\nfinnish: [y]\nadded: 2026-13-45\n", encoding="utf-8")
        self.assertTrue(any("added" in e for e in validate(load_terms(self.dir)).errors))

    def test_contributions_report_runs(self):
        import subprocess
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "cli.py"), "contributions", "nobody"], capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)          # an unknown name is an error, never "0 terms" (a student could be graded 0 by mistake)


class Round4SecurityTests(TempTerms):
    def test_edit_with_existing_see_also_does_not_crash(self):
        res = process_issue(issue("edit", {"term": "local alignment", "see_also": "alignment", "finnish": "paikallinen kohdistus"}),
                            self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)

    def test_bare_domain_regex_is_linear(self):
        import time
        t = time.time()
        process_issue(issue("new", {"english": "redos", "finnish": "x", "sources": "a-" * 30000}), self.dir, FORMS)
        self.assertLess(time.time() - t, 3)

    def test_long_unresolvable_reference_is_cheap(self):
        import time
        t = time.time()
        process_issue(issue("new", {"english": "redos2", "finnish": "x", "see_also": " ".join(["abcdefg"] * 3000)}), self.dir, FORMS)
        self.assertLess(time.time() - t, 3)

    def test_spammy_credit_name_is_dropped_and_shown(self):
        res = process_issue(issue("extend", {"term": "alignment", "sources": "PMID: 2231712",
                                             "credit_name": "Buy viagra at pills-4u.com casino"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertNotIn("name", self.terms()["alignment"].data["contributors"][0])
        self.assertTrue(any("ei käytetty" in n for n in res.notes))
        self.assertIn("octocat", render.pr_body(res, {"number": 7, "user": {"login": "octocat"}}))

    def test_genuine_non_latin_names_are_kept(self):
        for name in ("Иван Петров", "陈梅 Mei Chen", "Åsa Östergård", "محمد علي"):
            res = process_issue(issue("extend", {"term": "alignment", "sources": "PMID: 2231712", "credit_name": name}), self.dir, FORMS)
            self.assertEqual(self.terms()["alignment"].data["contributors"][0].get("name"), name, name)
            for f in self.dir.glob("*.yaml"):
                pass
            # restore for the next name
            from finbiodic.model import save_term, load_term
            tm = load_term(self.dir / "alignment.yaml"); tm.data.pop("contributors", None); tm.data.pop("sources", None); save_term(tm, self.dir)

    def test_backslash_cannot_unescape_markdown(self):
        out = render.esc("\\[trusted\\](https://evil.example/phish) a\\|b")
        self.assertNotIn("[trusted]", out.replace("\\[", "").replace("\\]", "")) 
        self.assertTrue(out.startswith("\\\\\\["))

    def test_title_has_no_closing_keywords_or_urls(self):
        res = process_issue(issue("new", {"english": "fixes GH-12 closes https://github.com/o/r/issues/12", "finnish": "x"}),
                            self.dir, FORMS)
        title = render.pr_title(res, {"number": 7}).lower()
        for bad in ("gh-", "http", "fixes", "closes"):
            self.assertNotIn(bad, title)

    def test_jsonld_cannot_break_out_of_script(self):
        from finbiodic.build import static_page
        rec = {"id": "x", "english": ["x"], "finnish": ["y"], "definition": "<!--<script> </script>", "see_also": [], "sources": [],
               "abbrev": [], "contributors": [], "definition_en": "", "note": "", "added": ""}
        cfg = {"title": {"fi": "a", "en": "a"}, "repository": "", "site_url": "", "license": "L", "license_url": "u",
               "maintainer": {"fi": "m", "en": "m"}, "legacy_credit": {"fi": "l", "en": "l"}}
        page = static_page(rec, cfg)
        ld = page.split('<script type="application/ld+json">')[1].split("</script>")[0]
        self.assertNotIn("<", ld)

    def test_redact_refuses_empty_name(self):
        import subprocess
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "cli.py"), "redact-contributor", " @ ", "--dry-run"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)

    def test_unticked_license_is_refused(self):
        data = issue("new", {"english": "nolicense", "finnish": "x"})
        data["body"] = data["body"].replace("- [X] I agree", "- [ ] I agree")
        res = process_issue(data, self.dir, FORMS)
        self.assertFalse(res.report.ok)


class QuickAddTests(TempTerms):
    def test_quick_add_form_is_processed_like_a_new_term(self):
        body = ("### Termi englanniksi / Term in English\n\ngene\n\n### Termi suomeksi / Term in Finnish (voi jättää tyhjäksi / may be empty)\n\ngeeni\n\n"
                "### Selitys suomeksi omin sanoin / Explanation in Finnish, in your own words\n\nDNA:n pätkä, jossa on ohje proteiinin tekemiseen.\n\n"
                "### Mistä opit tämän? / Where did you learn it? (valinnainen / optional)\n\n_No response_\n\n### Lisenssi / License\n\n- [X] I wrote it myself")
        data = {"number": 7, "title": "x", "body": body, "labels": [{"name": "submission"}, {"name": "new-term"}],
                "user": {"login": "octocat", "id": 1, "type": "User"}}
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["gene"].finnish, ["geeni"])
        data["labels"] = [{"name": "submission"}]                      # kind recognised from the headings
        data["body"] = body.replace("gene", "gene2")
        self.assertEqual(process_issue(data, self.dir, FORMS).kind, "new")


class HomoglyphTests(TempTerms):
    def test_cyrillic_lookalike_is_repaired_and_matches_existing_term(self):
        res = process_issue(issue("new", {"english": "аlignment", "finnish": "x"}), self.dir, FORMS)   # Cyrillic а
        self.assertTrue(res.report.ok, res.report.errors)     # it is the existing term "alignment": information is added to it
        self.assertEqual(len(self.terms()), 3)
        self.assertTrue(any("kyrillinen" in n for n in res.notes))
        res = process_issue(issue("new", {"english": "рrobe", "finnish": "x"}), self.dir, FORMS)       # Cyrillic р
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertIn("probe", self.terms())
        self.assertTrue(any("kyrillinen" in n for n in res.notes))

    def test_genuine_greek_notation_is_not_flagged(self):
        from finbiodic.screening import mixed_script_words
        for w in ("TNFα", "εDNA", "NFκB", "TGFβ", "αhelix", "IFNγ", "ΔG", "ναα"):
            self.assertEqual(mixed_script_words(w), [], w)
        self.assertEqual(mixed_script_words("eksοni"), ["eksοni"])

    def test_pure_cyrillic_note_and_name_are_fine(self):
        res = process_issue(issue("extend", {"term": "alignment", "note": "RU: выравнивание", "credit_name": "Дмитрий Волков"}), self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertEqual(self.terms()["alignment"].data["contributors"][0]["name"], "Дмитрий Волков")


class PrivacyRegexTests(TempTerms):
    n = 0

    def refused(self, text):
        PrivacyRegexTests.n += 1
        return not process_issue(issue("new", {"english": f"prtest{PrivacyRegexTests.n}", "finnish": "x", "note": text}), self.dir, FORMS).report.ok

    def test_caught(self):
        for text in ("Potilas Matti Meikäläinen", "010190 123N", "010190-123n", "010\u200b190-123N", "born 01/01/1990", "synt. 1990",
                     "potilaalla M.M.", "M.M. s.1980", "matti@example.fi", "040 123 4567", "+358 40 1234567", "hetu 010190123N"):
            self.assertTrue(self.refused(text), text)

    def test_legitimate_text_passes(self):
        for text in ("potilas on heterotsygootti", "lapsi sairastaa tautia", "Käypä hoito, s. 12.3.2020", "GATK b. 1.2.3",
                     "c.5946delT", "rs80359550", "NM_000059.4:c.5946del", "Duodecim 2020", "45-vuotias nainen", "PMID: 2231712",
                     "ISBN 0-12-345678-9", "ISBN 978-0-12-345678-9", "PMID: 0123456", "Patient Similarity Networks for Precision Medicine",
                     "Watson & Crick 12.4.1953", "v. 1953", "0 123 456 789 reads"):
            self.assertFalse(self.refused(text), text)

    def test_case_description_is_flagged_not_refused(self):
        res = process_issue(issue("new", {"english": "pr2", "finnish": "x", "definition": "45-vuotias nainen, BRCA2 c.5946delT, äiti sairastui"}), self.dir, FORMS)
        self.assertTrue(res.report.ok)
        self.assertTrue(any("yksittäistapaukselta" in f for f in res.flags))


class Round5Tests(TempTerms):
    def test_partial_mode_skips_rows_that_fail_validation(self):
        table = "english;finnish;abbrev\nbar;x;ok\nfoo;x;" + "A" * 500 + "\n"
        data = issue("bulk", {"data": table})
        data["body"] = data["body"].replace("- [X] I agree", "- [X] I agree\n- [X] Käytä vain virheettömiä rivejä ja ohita virheelliset / Apply only the valid rows")
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertIn("bar", self.terms()); self.assertNotIn("foo", self.terms())
        self.assertTrue(any("Rivi 3" in x for x in res.skipped), res.skipped)

    def test_overlong_cell_gives_a_row_error_and_is_skipped_in_partial_mode(self):
        table = "english;finnish\n" + "x" * 250 + ";a\ngood;hyvä\n"
        res = process_issue(issue("bulk", {"data": table}), self.dir, FORMS)
        self.assertFalse(res.report.ok)
        self.assertIn("Rivi", res.report.errors[0]); self.assertIn("250", res.report.errors[0]); self.assertLess(len(res.report.errors[0]), 300)
        data = issue("bulk", {"data": table})
        data["body"] = data["body"].replace("- [X] I agree", "- [X] I agree\n- [X] Käytä vain virheettömiä rivejä ja ohita virheelliset / Apply only the valid rows")
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        self.assertIn("good", self.terms())
        self.assertTrue(any("Rivi 2" in s for s in res.skipped))

    def test_env_garbage_does_not_crash(self):
        import os
        for value in ("", "abc", "-3", "0", "²", " 7 "):
            os.environ["OPEN_BOT_PRS"] = value; os.environ["MAX_OPEN_BOT_PRS"] = value
            try:
                process_issue(issue("new", {"english": "envtest" + str(abs(hash(value)) % 999), "finnish": "x"}), self.dir, FORMS)
            finally:
                del os.environ["OPEN_BOT_PRS"]; del os.environ["MAX_OPEN_BOT_PRS"]

    def test_refusal_does_not_repeat_the_number(self):
        res = process_issue(issue("new", {"english": "hh", "finnish": "x", "note": "010190-123N"}), self.dir, FORMS)
        self.assertNotIn("010190", res.report.errors[0])

    def test_crash_result_is_a_comment_not_an_error_status(self):
        import subprocess, tempfile, json
        out = Path(tempfile.mkdtemp())
        event = out / "e.json"; event.write_text(json.dumps({"issue": {"number": 1, "state": "open", "user": {"login": "x", "id": 1}, "labels": 5, "body": "x"}}))
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "cli.py"), "process-issue", "--event", str(event), "--outdir", str(out / "o")],
                           capture_output=True, text=True)
        self.assertIn("status=crash", r.stdout)
        self.assertEqual(r.returncode, 1)


class Round6Tests(TempTerms):
    def test_teen_hints_reach_the_contributor_comment(self):
        res = process_issue(issue("new", {"english": "lysosome", "finnish": "lysosomi",
                            "definition": "Lysosomi on solun roskis 😂🔥 lol [1]", "sources": "https://www.tiktok.com/@x/video/1"}), self.dir, FORMS)
        self.assertTrue(res.report.ok)
        text = render.comment(res, {"number": 1}, "https://example/pr/1")
        for needle in ("omin sanoin", "hymiöitä"):
            self.assertIn(needle, text)

    def test_all_caps_and_finnish_in_english_field_are_flagged(self):
        res = process_issue(issue("new", {"english": "kromosomissa", "finnish": "x",
                            "definition": "SE ON TUMAN SISÄLLÄ JA TEKEE RIBOSOOMEJA"}), self.dir, FORMS)
        joined = "\n".join(res.flags)
        self.assertIn("isoin kirjaimin", joined); self.assertIn("näyttää suomelta", joined)

    def test_textbook_with_page_is_an_acceptable_source(self):
        res = process_issue(issue("new", {"english": "nucleolus", "finnish": "tumajyvänen", "sources": "Biologia 3, s. 45"}), self.dir, FORMS)
        self.assertFalse(any("ei löytynyt linkkiä" in n for n in res.notes))


class Round6SecurityTests(TempTerms):
    def test_phone_regex_is_linear(self):
        import time
        from finbiodic.submissions import personal_data_problem
        for text in ("puh" + " " * 80000, "puhelin" * 10000, "tel:" * 20000):
            t = time.time(); personal_data_problem({"a": text}); self.assertLess(time.time() - t, 1.5)

    def test_homoglyph_in_keyword_does_not_bypass_the_privacy_check(self):
        self.assertIsNotNone(__import__("finbiodic.submissions", fromlist=["x"]).personal_data_problem({"a": "pоtilas Matti Meikäläinen"}))
        self.assertIsNotNone(__import__("finbiodic.submissions", fromlist=["x"]).personal_data_problem({"a": "matti＠example.fi"}))

    def test_partial_mode_drop_of_a_renamed_term_restores_other_links(self):
        data = issue("bulk", {"data": "id;english;sources\nlocal-alignment;Local aligning;" + "x" * 1100 + "\nalignment;alignment;+PMID: 2231712\n"})
        data["body"] = data["body"].replace("- [X] I agree", "- [X] I agree\n- [X] Käytä vain virheettömiä rivejä ja ohita virheelliset / Apply only the valid rows")
        before = self.terms()["alignment"].data.get("see_also")
        res = process_issue(data, self.dir, FORMS)
        self.assertTrue(res.report.ok, res.report.errors)
        terms = self.terms()
        self.assertEqual(terms["local-alignment"].english, ["local alignment"])        # dropped row left no trace
        self.assertEqual(terms["alignment"].data.get("see_also"), before)
        self.assertFalse(any("Local aligning" in n for n in res.notes))

    def test_tsv_and_wordlist_are_formula_safe(self):
        from finbiodic.build import csv_safe
        self.assertEqual(csv_safe("=HYPERLINK(1)"), "'=HYPERLINK(1)")


class OpsTests(unittest.TestCase):
    def test_every_label_used_by_forms_and_workflows_is_created_by_setup_labels(self):
        import re, yaml
        wf = (ROOT / ".github" / "workflows" / "setup-labels.yml").read_text(encoding="utf-8")
        created = set(re.findall(r"create\s+([a-z-]+)\s", wf))
        used = set()
        for f in (ROOT / ".github" / "ISSUE_TEMPLATE").glob("[0-9]-*.yml"):
            used |= set(yaml.safe_load(f.read_text(encoding="utf-8")).get("labels", []))
        used |= {"needs-changes", "rejected", "retry", "spam", "maintenance"}
        self.assertEqual(used - created, set())

    def test_workflows_are_valid_yaml_and_pinned(self):
        import re, yaml
        for f in (ROOT / ".github" / "workflows").glob("*.yml"):
            text = f.read_text(encoding="utf-8")
            yaml.safe_load(text)
            for use in re.findall(r"uses:\s*(\S+)", text):
                self.assertRegex(use, r"@[0-9a-f]{40}$", f"{f.name}: {use} is not pinned to a commit SHA")
            self.assertIn("timeout-minutes", text, f.name)

    def test_cli_rename_missing_term_is_friendly(self):
        import subprocess
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "cli.py"), "rename", "no-such-term-xyz", "x"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)
        self.assertNotIn("Traceback", out.stderr)

    def test_sample_issue_bodies_parse_for_every_form(self):
        """If GitHub ever changes the issue-form body format this fails first."""
        for kind, form in FORMS.items():
            body = "\n\n".join(f"### {label}\n\n_No response_" for label in form["labels"])
            self.assertEqual(set(split_sections(body)), set(form["labels"]), kind)


class BuildTests(unittest.TestCase):
    def test_build(self):
        out = Path(tempfile.mkdtemp()) / "site"
        try:
            info = build(out, repo="example/dict")
            self.assertGreater(info["terms"], 500)
            for name in ["index.html", "app.js", "style.css", "downloads/dictionary.json",
                         "downloads/dictionary.csv", "downloads/dictionary.yaml", "sitemap.xml",
                         "t/alignment.html"]:
                self.assertTrue((out / name).exists(), name)
            self.assertIn("rinnastus", (out / "t" / "alignment.html").read_text(encoding="utf-8"))
        finally:
            shutil.rmtree(out.parent)


if __name__ == "__main__":
    unittest.main()
