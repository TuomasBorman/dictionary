# Sanakirja kurssilla · Using the dictionary in a course

Opettajille, jotka haluavat 10–100 opiskelijaa osallistumaan yhdellä kertaa. Lue viikkoa ennen. / For teachers who want 10-100 students
to contribute in one session. Read it a week ahead.

## 1. Ennen tuntia · Before the session
1. Kerro yhdistyksen hallitukselle päivä, opiskelijamäärä ja odotettu ehdotusten määrä. **Reitillä B** (yksi taulukkoehdotus per opiskelija) rajoja ei tarvitse
   muuttaa alle 45 opiskelijalla. **Reitillä A** hallitus nostaa rajoja arkiston muuttujilla (*Settings → Secrets and variables → Actions → Variables → New repository variable*):
   `MAX_OPEN_BOT_PRS` (oletus 50; aseta opiskelijat × termit) ja `MAX_OPEN_SUBMISSIONS` (oletus 5 per ihminen). Tapahtuman jälkeen muuttujat poistetaan.
2. Opiskelijat luovat GitHub-tunnuksen **vähintään 3 päivää ennen** (alle 30 päivän tunnukset ja ensikertalaiset merkitään hallitukselle).
3. Anna jokaiselle **oma termilista** (tai ilmoittautumislista). Botti toimii ensin tullut, ensin palveltu: jos kaksi ehdottaa samaa
   uutta termiä, jälkimmäinen saa viestin "termi on jo sanakirjassa" eikä kiitosta.
4. Kerro, että GitHub-tunnus ja nimi julkaistaan pysyvästi sivustolla. Kiitosnimen voi antaa lomakkeella; *Älä lisää nimeäni* poistaa nimen
   sivustolta, mutta silloin arvostelu tehdään GitHubin ehdotuksista.
5. Valitse reitti: **A** yksi ehdotus per termi, tai **B** yksi taulukkoehdotus per opiskelija (suositus yli 20 hengen ryhmille).

## 2. Reitti B (suositus): yksi taulukkoehdotus per opiskelija
Opiskelija avaa *Joukkoehdotus*-lomakkeen (sivustolla: *Monta termiä kerralla*) ja liittää taulukon (sarakkeet kuten `templates/bulk-template.csv`, erotin `;`):

```
action;english;finnish;sources;see_also
add;qcterm;laaduntarkistusterminesimerkki;doi:10.1093/nar/gkab1112;alignment
add;qcterm2;toinen esimerkki;PMID: 2231712;qcterm
```
- Yksi ehdotus ja yksi muutosehdotus per opiskelija: 30 opiskelijaa = 30 ehdotusta.
- Saman taulukon uudet termit voivat linkittyä toisiinsa; toisten opiskelijoiden keskeneräisiin termeihin ei voi linkittää.
- Erotin `;` tai `,` (molemmat toimivat). Käytä termejä, joita ei vielä ole sanakirjassa (hae ensin sivustolta); esimerkin `alignment` on jo olemassa, ja siihen linkittäminen on sallittua.
- Lähteeksi kelpaa DOI, PMID tai linkki (ei pelkkä "Wikipedia" tai "Smith 2020").

## 3. Reitti A: yksi ehdotus per termi
Käytä lomaketta *Uusi termi* (tai *Pikalisäys*, jos haluat vain termin, suomennoksen ja selityksen). Kirjoita lähde ja linkit **samaan lomakkeeseen** (ei erillisiä ilmoituksia), jotta yhden ihmisen avoimien
ehdotusten raja (5) ei täyty. Linkitä vain termeihin, jotka ovat jo sivustolla (hae ensin).

## 4. Opiskelijoiden säännöt
- Hae ensin sivustolta. Jos termi on siellä, käytä lomaketta *Lisää termiin tietoa*.
- Englanniksi pääterminä yleisin nimi, synonyymit omille riveilleen.
- Suomennos: yksi per rivi, ei pilkkulistaa, ei konekäännöstä, ei englanninkielistä sanaa ellei sitä oikeasti käytetä suomessa.
- Lähde: linkki, DOI tai PMID, yksi per rivi.
- Jos botti vastaa punaisella ristillä, lue luettelo, paina kolmea pistettä (⋯) → *Edit*, korjaa ja tallenna.
- Jos botti sanoo, että ehdotus on jonossa (hallituksella on paljon käsittelemättömiä ehdotuksia), **älä tee uutta ehdotusta**. Ehdotus saa tunnisteen
  `queued`, ja botti käsittelee sen automaattisesti, kun jokin muutosehdotus on hyväksytty tai suljettu ja tilaa on (viimeistään noin 30 minuutissa). Tunnistetta `retry` tarvitaan vain, jos ehdotus jää silti jumiin.
  Jos botti sanoo, että sinulla on jo liian monta avointa ehdotusta, odota ja muokkaa ehdotusta myöhemmin (⋯ → Edit).
- Älä muokkaa muutosehdotusta vaan omaa ehdotustasi.

## 5. Tunnin aikana
- Porrasta aloitus: 4 ryhmää, 5 minuutin välein (GitHub Actions ajaa ehdotukset rinnakkain; kommentti- ja PR-rajat voivat hidastaa).
- Pidä näytöllä *Actions*-välilehti ja avoimet muutosehdotukset.
- Ristiriitainen muutosehdotus korjautuu automaattisesti seuraavan hyväksynnän jälkeen; muuten lisää ilmoitukseen tunniste `retry`.

## 6. Tarkistus (hallituksen jäsen tai opettaja, jolla on oikeudet)
- Varaa aikaa: noin 3 minuuttia per muutosehdotus, kun siinä on 5–10 termiä (30 opiskelijaa ≈ 1,5 tuntia).
- Hyväksy vanhimmasta uusimpaan, noin 10 kerrallaan, ja odota julkaisu: jokainen hyväksyntä käynnistää sivuston päivityksen ja päivittää muut avoimet ehdotukset, ja
  hyväksyntä pitää antaa uudelleen, jos botti päivittää muutosehdotuksen.
- Hylkää *Close pull request* + syy (roskaviesti: lisää ensin tunniste `spam`). Opiskelija saa viestin.
- Sopikaa ennen tuntia, mikä on riittävä lähde.

## 7. Arviointi
- `python3 scripts/cli.py contributions GITHUB-TUNNUS` näyttää, mihin termeihin henkilö on merkitty tekijäksi ja onko niillä
  suomennos, lähde ja linkki (väärä tunnus antaa virheen, ei nollaa).
- GitHubista: `gh issue list --state all --label submission --author TUNNUS` (muutosehdotuksen tekijä on botti, joten PR-haku tunnuksella ei toimi).
- Opiskelijat, jotka valitsivat *Älä lisää nimeäni*, kertovat PR-numeronsa.
- Myöhästyneet ja hylätyt: ehdotukset, joilla on tunniste `needs-changes`, `queued` tai `rejected`.

## 8. Jälkeenpäin
- Hylätyt ehdotukset eivät käynnisty uudelleen; keskeneräiset (`needs-changes`) suljetaan 5 viikon kuluttua ja pitkään jonossa olleet (`queued`) 74 päivän kuluttua.
- Poista `MAX_*`-muuttujat.

---
*English summary:* give each student a disjoint term list; prefer one bulk issue per student; students put source and links inside the form;
ask the board to raise `MAX_OPEN_BOT_PRS` / `MAX_OPEN_SUBMISSIONS` for the day; over-limit issues get the label `queued` and are retried automatically;
grade with `cli.py contributions USER` or `gh issue list --label submission --author USER`.
