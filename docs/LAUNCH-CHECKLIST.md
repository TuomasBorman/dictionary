# Käyttöönoton tarkistuslista · Launch checklist

For the board of the society (from an adoption review). Items are in the order they should be settled; the "who" is a suggestion.

| # | Settle before launch | Who | Where |
|---|---|---|---|
| 1 | **Rights to the 515 original entries**: does the society (or the original editors) permit publishing them under CC BY 4.0? Write the answer down in `LICENSE`. | chair (+ lawyer / original editors) | `config.yaml` `legacy_credit`, `LICENSE` |
| 2 | **Privacy notice**: the site has a generic privacy page (`#/privacy`). Have the board (and a lawyer) confirm controller, legal basis and retention wording; replace by your own page if needed. | secretary | `site/app.js` (`privacy_page`), `docs/MAINTAINERS.md` |
| 3 | **Role mailbox** for `contact_email` (takedown, GDPR, people without GitHub); name who reads it. | treasurer / IT volunteer | `config.yaml`, `docs/HANDOVER.md` |
| 4 | **Official Finnish name** of the society in `maintainer.fi`; then `python3 scripts/cli.py configure --check` must pass. | chair / secretary | `config.yaml` |
| 5 | **Logo and brand**: `site/logo.png` and the society name are **not** covered by the CC BY / MIT licences. Decide whether forks may use them and say so in `LICENSE`. | chair | `site/logo.png`, `LICENSE` |
| 6 | Two named **organization owners**, both with 2-factor authentication. | board | `docs/MAINTAINERS.md` steps 1, 8 |
| 7 | Fill in the **Owner** column of the handover table. | whoever sets it up | `docs/HANDOVER.md` |
| 8 | **Reviewer rota**: at least three named reviewers and a promise on response time (e.g. two weeks). Expect about 1 h/month at 10 submissions, 4–6 h at 50, 16–25 h at 200 (use batches for courses). | vice-chair | `docs/ARVIOIJAN-OPAS.md`, `docs/CLASSROOM.md` |
| 9 | A named **technical volunteer** who does the setup (about 2–3 h including the test with a second account). | board | `docs/MAINTAINERS.md` steps 1–9 |
| 10 | **Policy decisions**: who has the last word in a translation dispute, accessibility statement (voluntary; see `docs/SAAVUTETTAVUUSSELOSTE.md` draft), exit plan (yearly backup of the repository and downloads to society storage). | board | `docs/ARVIOIJAN-OPAS.md` §5 |

## Luonnos jäsenille tiedotettavaksi (≈150 sanaa)

> Hyvät jäsenet, seuran bioinformatiikan sanakirja uudistuu. Sanakirja julkaistaan avoimena verkkopalveluna, jossa jokainen voi ehdottaa uusia termejä,
> suomennoksia ja korjauksia. Palvelu toimii GitHub-alustalla: ehdotuksen tekeminen vaatii ilmaisen GitHub-tunnuksen mutta ei ohjelmointitaitoa. Hallituksen
> nimeämät arvioijat tarkistavat jokaisen ehdotuksen ennen julkaisua; mitään ei julkaista ilman ihmisen hyväksyntää.
>
> Sisältö julkaistaan avoimella CC BY 4.0 -lisenssillä, ja ehdottajan nimi tai GitHub-tunnus kirjataan tekijätietoihin, ellei hän kieltäydy siitä. Julkaistua
> nimeä ei voi aina poistaa kaikista kopioista. Tietosuojaseloste löytyy sivuston alareunasta.
>
> Hallitus päättää käyttöönotosta kokouksessaan. Haluamme kuulla mielipiteenne ja kaipaamme vapaaehtoisia arvioijiksi: ilmoittaudu osoitteeseen [sähköpostiosoite].
> Vanha sanakirjatiedosto säilyy ladattavana.
