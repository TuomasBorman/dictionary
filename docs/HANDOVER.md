# Handover checklist · Luovutuslista

Keep this table current and **fill in the Owner column before the first release**. When a person leaves the board, go through every row.

| Asset | Where | Owner (name, contact) | Expires / review |
|---|---|---|---|
| GitHub organization owners (at least 2) | Organization → People | | each board change |
| `board` team (merge rights) | Organization → Teams | | each board change |
| Bot token `SUBMISSION_TOKEN` | Repo → Settings → Secrets → Actions (machine user / GitHub App) | | write the **expiry date** here |
| Pages / custom domain (DNS) | Repo → Settings → Pages; domain registrar | | domain renewal date |
| Contact e-mail in `config.yaml` | `contact_email` | | check yearly that mail arrives |
| Zenodo account / record | zenodo.org → GitHub integration | | yearly release |
| Dependabot PRs | monthly, `.github/dependabot.yml` | | merge or close them |
| Python version in workflows | `.github/workflows/*.yml` (`python-version`) | | Python 3.12 ends Oct 2028 |
| Bot account (login, 2FA device, recovery e-mail) | the GitHub account that owns the token | | when its owner changes |
| Mailbox behind `contact_email` (who reads it) | `config.yaml` | | each board change |
| Society website link, CITATION authors | `config.yaml`; edit `CITATION.cff` authors by hand | | yearly |

What breaks first after years of no maintenance (in this order): the bot token expires (bot PRs stop; see MAINTAINERS runbook),
scheduled workflows are paused (60 days of inactivity), GitHub changes the issue-form body format (the bot reads
`### Label` headings: `tests/` contain sample bodies for every form), a GitHub Action reaches end of life (Dependabot proposes updates).

## Handover in 30 minutes
1. Add the successor to the organization as **owner** (*Organization → People → Role: Owner*) and to the `board` team.
2. Hand over the bot account (password, 2FA device, recovery e-mail) and note it in the table above.
3. Move the forwarding of `contact_email` to the successor.
4. Successor does a test submission (MAINTAINERS setup step 9) and a test GDPR dry run (`redact-contributor … --dry-run`).
5. Remove the old owner from the organization and rotate `SUBMISSION_TOKEN` if the old owner created it.

A new release in the same year is `v2027.2`; the repository's own `CITATION.cff` keeps the old version number (the release workflow stamps it only in the release copy). Second release naming: `git switch main && git pull && git tag v2027.2 && git push --tags`.
