# Maintainer guide

## One-time setup (about 60 minutes)

**Prerequisites:** Git, and Python 3.10 or newer (3.12 is what the workflows use; for `make check` also `make` and Node.js) (`pip install -r requirements.txt` once; if your computer only has `python3`, type `python3` wherever this guide says `python`). Do the steps in this order; each depends on the previous one.

1. **Create the repository** under the society's GitHub organization (public), e.g. `bioinf-fi/finbiodic`, **empty**
   (no README). Create a team for board members, e.g. `bioinf-fi/board`, with *Write* access. Keep **at least two
   people** as organization owners.
2. **Settings → Pages:** set *Source* to **GitHub Actions** *before the first push* (otherwise the first deploy fails).
   Optionally set a custom domain, and then also set `site_url` in `config.yaml`.
3. **Settings → Actions → General:**
   - *Workflow permissions*: **Read and write permissions** (if the organization blocks this, ask an owner to allow it
     in *Organization settings → Actions*).
   - ☑ **Allow GitHub Actions to create and approve pull requests** (if the checkbox is greyed out, the organization blocks it:
     *Organization settings → Actions → General*, or ask an owner. Without it the bot comments "ei onnistunut luomaan muutosehdotusta".)
   - *Fork pull request workflows*: **Require approval for all outside collaborators**.
4. **Fill in the placeholders** in a local copy and publish it:
   ```bash
   python scripts/cli.py configure --repo bioinf-fi/finbiodic --board-team bioinf-fi/board \
       --maintainer-fi "<the society's official Finnish name>" --contact-email board@example.fi
   python scripts/cli.py configure --check      # must say "All placeholders are filled in"
   rm -rf .git && git init -b main              # the starter folder may contain a half-finished git index
   git config user.name "Your Name" && git config user.email "you@example.fi"   # once per computer
   git add -A && git status                     # check: no _site/ and no __pycache__/
   git commit -m "Initial commit"
   git remote add origin https://github.com/bioinf-fi/finbiodic.git    # or the git@github.com: form with an SSH key
   git push -u origin main                      # HTTPS asks for your GitHub username and, as password, a token with the "workflow" scope
   ```
   Run `configure --repo …` once. To correct a mistake later rerun it with only `--maintainer-fi` or `--contact-email`, or edit the files by hand
   (a second `--repo` run finds nothing left to replace).
5. **Actions → Deploy website → Run workflow** (the push may have started it before Pages was on), then open the
   site address shown there.
6. **Actions → Setup labels → Run workflow** (creates `submission`, `new-term`, `add-info`, `edit-term`, `remove-term`,
   `bulk`, `needs-changes`, `queued`, `retry`, `rejected`, `spam`, `maintenance`, `stale`).
7. **The bot's token (`SUBMISSION_TOKEN`)** *(optional, but recommended)*. Pull requests made with the default token do not
   start other workflows, so the *Validate* check never runs on bot pull requests. **If you make *Validate* a required
   check (step 8) without this token, bot PRs wait for a check that never comes and cannot be merged by non-admins.**
   **Simple route: skip this step for now.** The bot works without it; you only lose the automatic *Validate* check on bot PRs. Then do **not**
   tick *validate* in step 8. If you do it: create a second GitHub account for the bot (e.g. `bioinf-fi-bot`), invite it to the repository with *Write*
   access, sign in as it and create a fine-grained token (resource owner: the organization; this repository only; *Contents* and *Pull requests*:
   read & write; the organization may have to allow fine-grained tokens first). A token owned by a person is a bad idea: a PR cannot be approved by
   its own author, and the token stops working when its owner leaves. Tokens expire within a year. Store it as the repository secret
   `SUBMISSION_TOKEN` and write the expiry date in [HANDOVER.md](HANDOVER.md).
8. **Settings → Rules → New branch ruleset** for `main`:
   - Require a pull request before merging, **1 approval**, ☑ **Dismiss stale approvals when new commits are pushed**
     and ☑ **Require approval of the most recent push** (the bot updates a PR when its issue is edited; this stops a
     submitter from changing a PR after you approved it)
   - ☑ Require review from **Code Owners** (CODEOWNERS also covers `.github/`, `scripts/` and `site/`)
   - Require status checks to pass: **validate**, *only if step 7 is done* (the check appears in the list only after the workflow has run once; push first,
     come back to this step after step 5)
   - Block force pushes. Board members who open their own bulk PR need a second approver or an admin bypass.
9. **Test it end to end** (a second account works well): submit a new term with the form and tick *Do not credit me / Älä lisää nimeäni tekijöihin*
   (otherwise the test account is credited permanently, see Privacy below), check the bot's comment and the PR, approve and merge it, see the site
   update, then use *Revert* on the merged PR.
10. Optional: connect the repository to [Zenodo](https://zenodo.org/) and tag a release once a year
    (`git tag v2027.1 && git push --tags`). Each release gets a citable DOI (see `CITATION.cff`, which the release
    workflow stamps with version and date).

## Privacy, credit and takedown

- A contributor's GitHub username and optional name are **published permanently**: in the term files, the website,
  the downloads, releases (and Zenodo copies) and the git history. The forms say so, and all forms except *Quick add* offer *Do not credit me*. That option removes the person from
  the term files, the site and the downloads and makes the bot the commit author; **the GitHub username still stays in the issue and the pull
  request** (and in their history). Say exactly this to requesters; never promise anonymity.
- **Removal request (GDPR), step by step. Reply within 30 days** and check that the requester is the person (ask them to comment from the credited GitHub account or
  to write from the e-mail address of that account).
  1. `python scripts/cli.py redact-contributor <github-username> --dry-run`, then without `--dry-run`. Run it **once for every spelling**: the username and
     each version of the name the person used (`"Maija Meikäläinen"`, `"Maija M"`). Afterwards `grep -ri "<username>" terms/` and `grep -ri "<each spelling of the name>" terms/` must print nothing.
  2. Commit on a branch, open a pull request and merge it. **Then `git switch main && git pull`** (a stale local main would publish the unredacted names), check that `grep -ri <username> terms/` prints nothing, and tag a new release (the site and downloads update by themselves).
  3. The person's issues and pull requests contain the name: an organization owner can *Delete issue*; a pull request cannot be deleted by you, ask
     GitHub support. Old release files: delete or replace the assets of old releases. Zenodo: mark the old record as removed (contact Zenodo).
  4. Reply honestly: **git history, forks, old releases and Zenodo copies cannot be fully purged** (rewriting the history of a public repository
     breaks everyone's clones). Template: *"Hei, olemme poistaneet nimesi ja GitHub-tunnuksesi sanakirjan tiedostoista, sivustolta ja latauksista. Muutoshistoriassa,
     vanhoissa julkaisuversioissa ja kopioissa nimi voi silti säilyä; emme voi poistaa niitä kokonaan. Pahoittelemme. / Hi, we have removed your name and GitHub username from
     the dictionary files, the site and the downloads. It may remain in the change history, old releases and copies, which we cannot erase completely."*
- Contributors keep the copyright of what they write and license it under CC BY 4.0 (stated in `CONTRIBUTING.md` and
  in the PR checkbox); there is no separate agreement.
- Keep a working contact e-mail in `config.yaml` (`contact_email`): it is shown on the site for people who cannot use GitHub
  (the board then enters their suggestion for them) and is where takedown requests arrive. It appears in clear text on every page and in the data
  files: use a role address (`board@…`), not a personal one.

## Reviewing a submission

Non-technical board members: read the one-page Finnish guide, [ARVIOIJAN-OPAS.md](ARVIOIJAN-OPAS.md).

1. The bot's PR shows, at the top, **⚠️ Check especially** (spam / suspicious-link screening), the submitter's **reason**,
   then a before/after table for every changed term (➕ added, ➖ removed values), notes, warnings and a checklist
   for that kind of submission. For PRs that people open themselves, the same table is in the *Validate* run's summary.
2. Check the translation, look for duplicates, and check the definition and sources.
3. **Approve:** *Files changed → Review changes → Approve*, then *Merge pull request* (the ruleset needs one approval and a Code Owner review). After the bot
   updates a PR (issue edited) the approval is dismissed: look and approve again. The linked issue closes, the submitter gets a "Published!" comment, the site
   redeploys in about a minute, and all other open submissions are refreshed (see below).
4. **Change something:** edit the *issue* text (⋯ → Edit; maintainers may edit anyone's issue), not the YAML in the
   PR. The bot rebuilds the PR from the issue. **Do not edit files inside a bot PR**: the bot rewrites the branch
   whenever the issue changes or another submission is merged, and would discard your edit.
   For a non-trivial change, ask the submitter in the issue instead; credit stays with them.
5. **Reject:** *Close pull request* and write the reason in the comment box. `pr-closed.yml` then comments on the
   issue, labels it `rejected` and closes it as "not planned". Closing the PR is all that is needed.

If the submitter edits their issue and it now has errors, the bot closes the old PR (it would be outdated) and the
issue gets the `needs-changes` label; unanswered ones are closed after 5 weeks (`stale.yml`).

## Several submissions at once

Every bot PR is rebuilt from the newest `main`. After each merge, `resync.yml` re-runs the bot for all other open
submissions, so two submissions that touch the same term cannot conflict. If a PR still looks stale or shows a
conflict, add the label **`retry`** to its issue (or *Actions → Process submission → Run workflow → issue number*).

## Protection against abuse and bots

- A human merge is always required. Branch rules above stop a submission from changing after approval; whenever the bot
  updates an existing PR it also posts "The pull request was updated (commit)" on the issue.
- Each person may have at most 5 open issues at once and at most 50 bot PRs may be open (repository *variables* `MAX_OPEN_SUBMISSIONS`,
  `MAX_OPEN_BOT_PRS`; set them under *Settings → Secrets and variables → Actions → Variables → New repository variable*; raise them for a course, see
  [CLASSROOM.md](CLASSROOM.md)). Over the **per-person** limit the issue gets `needs-changes` (the person edits it later). Over the **board-wide**
  limit it gets `queued` and is started again automatically after a merge **or a closed pull request**, at the latest within about 30 minutes (10 per run); `retry` is only needed if it still sits. `queued` issues get a stale warning after 60 days and are closed 14 days later.
- A submission that contains a personal identity number, a birth date, a named patient or patient initials, an e-mail address or a phone number is refused (the forms are public); the refusal quotes the suspicious text with digits masked.
- The PR shows flags for first-time submitters, accounts younger than 30 days, credit names that look official,
  mass deletions (more than 5 terms or 2 %), suspicious links, spam words and look-alike letters.
- Rejected issues (`rejected` label) are never reprocessed. Jobs time out after 5–30 minutes (normally 10). Actions are pinned to commit SHAs
  and kept current by Dependabot.
- Bulk PRs always list *every* changed value in a collapsed table, and bodies are cut safely below GitHub's size limit.
- Invisible, bidirectional-override and tag characters are removed from all text; PDF ligatures are normalised.

## Spam, abuse and blocking people

- Nothing is published without a human merging a PR. The bot only *flags*: links in definitions, links to unfamiliar
  websites, invalid links, spam or offensive words, look-alike (Cyrillic) letters, ALL-CAPS text.
- For spam: add the label `spam` to the pull request, then *Close pull request* (so that no friendly thank-you message is sent), and **Block user** from the organization (*Organization → People/Moderation*) or from the
  user's profile. Report real abuse to GitHub. Delete the issue if it contains offensive text.
- A merged mistake can be reverted with GitHub's *Revert* button on the merged PR; the site redeploys by itself.

## Renaming and removing terms

- Use the **edit form** (or `python scripts/cli.py rename "old name" "new name"`): links from other terms follow, and the id
  (the file name and URL) stays the same, so published links keep working. Keep the old name as a synonym if people
  may still search for it (the CLI does this for you).
- Removing a term deletes its file and the links to it. The URL `/t/<id>.html` then ends in 404.
- The bot refuses any submission that would leave the dictionary invalid (e.g. dangling `see_also` links).

## Runbook

| Situation | What to do |
|---|---|
| Site did not update after a merge | *Actions → Deploy website*. If red, the data is invalid: run `python scripts/cli.py validate`, fix or revert the merge. The old site stays live meanwhile. |
| Bot did not comment on a new issue | *Actions → Process submission*. Re-run with the `retry` label. Issues that are not made from a form are ignored on purpose. |
| *Validate* does not run on bot PRs | Normal without `SUBMISSION_TOKEN` (setup step 7). The bot validates before opening the PR; admins can merge. |
| `SUBMISSION_TOKEN` expires | **Symptom:** new submissions get the comment "Botti ei onnistunut luomaan muutosehdotusta" and *Actions → Process submission* is red (401/403) in the step *Create or update pull request*. **Quick fix (5 min):** *Settings → Secrets and variables → Actions* → delete `SUBMISSION_TOKEN` (the bot falls back to the default token; the *Validate* check then stops running on bot PRs, so un-require *validate* in the ruleset). **Proper fix:** sign in as the bot account, create a new fine-grained token (setup step 7), save it as `SUBMISSION_TOKEN`, write the new expiry date in [HANDOVER.md](HANDOVER.md). Then add the label `retry` to each affected open submission (or *Actions → Process submission → Run workflow → issue number*). |
| Pages outage | Nothing to do; the data lives in git. Downloads exist in every GitHub release. |
| Scheduled jobs stop (*health*, *stale*) | GitHub pauses scheduled workflows after 60 days without repository activity. Re-enable them in the *Actions* tab; the weekly *Validate* schedule makes a silent stop visible as a missing run. |
| Bot PRs wait forever for the *validate* check | `SUBMISSION_TOKEN` is missing or expired (setup step 7), or remove *validate* from the required checks until it is fixed. |
| Once a year | Open [HANDOVER.md](HANDOVER.md) and update every row; raise `python-version` in the workflows when Python 3.12 nears its end (October 2028). |
| Someone leaves the board | Remove them from the `board` team. Keep at least **two** people with admin rights (bus factor). |
| Yearly | `git switch main && git pull`, then tag a release (`git tag v2027.1 && git push --tags`; Zenodo then mints a DOI), review the monthly *Maintenance report* issue, update action versions (Dependabot PRs), check the contact e-mail in `config.yaml`. |

Monthly, `health.yml` opens or updates one issue labelled `maintenance`: missing translations, shared Finnish names,
possible duplicates, missing definitions and **dead reference links**.

## Bulk changes by the board

```bash
git switch -c bulk-update-2026
python scripts/cli.py import-csv changes.csv --name "Board" --dry-run   # preview
python scripts/cli.py import-csv changes.csv --name "Board"
python scripts/cli.py validate
git commit -am "Bulk update" && git push -u origin HEAD                  # then open a PR
```

For large edits to everything, it is often easiest to export the CSV
(`python scripts/cli.py export-csv all.csv`), edit it, and re-import it. Rows that did not change
produce no change.

## Data rules (enforced by `validate`)

- One file per entry in `terms/`; the file name (lower-case, dashes) is the permanent id that the website URLs use.
- `english` is required. Each entry needs at least one of `finnish`, `definition`, `see_also` or `abbrev`.
- English terms must be unique across the dictionary (case-insensitive).
- `see_also` values must match an English term (or id) of another entry. In submissions, Finnish names and abbreviations are accepted and converted; links to missing terms are left out with a note.
- `sources` are free text, but DOIs, PMIDs and web addresses become links. Bare identifiers are normalised to links.
- Control and invisible characters are removed from all text.
- List values may not contain `;`, because `;` is the separator in CSV files.

## Repository layout

```
terms/                 the dictionary (one YAML file per term)
site/                  website source (HTML/CSS/JS, no build tools needed)
scripts/cli.py         command-line tool
scripts/finbiodic/     model, validation, screening, submission handling, site builder, reports
templates/             CSV template for bulk submissions
legacy/                original recfile, kept for reference only (not used when building or running anything)
docs/                  this guide, the Finnish reviewer guide and the migration report
.github/               issue forms, workflows, CODEOWNERS
tests/                 unit tests
```
