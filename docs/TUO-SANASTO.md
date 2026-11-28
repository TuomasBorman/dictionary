# Tuo olemassa oleva sanasto (Word/Excel)

Onko sinulla valmis sanasto Wordissa tai Excelissä? Sinun ei tarvitse opetella GitHubia: lähetä tiedosto sähköpostilla
yhdistyksen yhteysosoitteeseen (sivuston *Osallistu*-sivu näyttää sen), niin hallituksen jäsen tai avustaja muuntaa sen ja
tekee ehdotuksen puolestasi. Nimesi tulee kiitoksiin, jos haluat.

## Ehdottajalle: mitä lähetän
1. Lähetä Word- tai Excel-tiedosto sellaisenaan. Kerro sähköpostissa, millä nimellä haluat kiitoksiin (esim. "Prof. Pekka Laine,
   emeritus") ja että sisältö on omaasi (ei muiden tekijänoikeuden alaista).
2. Kerro, että hyväksyt julkaisun CC BY 4.0 -lisenssillä (vapaa käyttö, nimi mainitaan).
3. Kursiivi, yliviivaus ja marginaalikommentit katoavat kopioitaessa. Kirjoita ne sanoin: `puhek.` (puhekielinen), `vanh.`
   (vanhentunut) omaan sarakkeeseen tai kerro niistä sähköpostissa.

## Avustajalle: Word-taulukko → CSV → ehdotus
1. Word: valitse taulukko, Ctrl+C. Liitä Exceliin (A1). Poista solujen yhdistykset ja tyhjät rivit.
2. Otsikkorivi, esimerkiksi: `englanti | suomi | ruotsi | latina | huomautus`. Sallitut otsikot on lueteltu
   [CONTRIBUTING.md](../CONTRIBUTING.md):ssä. Sarakkeet **ruotsi** ja **latina** hyväksytään: botti kirjaa ne
   käyttöhuomautukseen muodossa `SV: …; Lat.: …`. Muut tuntemattomat sarakkeet pitää poistaa (poikkeus: *kommentti*, *huomio*).
3. Useat vastineet samassa solussa puolipisteellä (`;`). Kaarevat lainausmerkit ja rivinvaihdot solujen sisällä korjataan
   automaattisesti, mutta tarkista silti.
4. Tallenna: **CSV UTF-8 (puolipisteellä erotettu)**.
5. Tarkista ennen lähetystä: `python3 scripts/cli.py import-csv tiedosto.csv --dry-run` (näyttää saman esikatselun kuin botti).
6. **Yli 300 rivin tiedosto:** vedä .csv-tiedosto lomakkeen kenttään liittämisen sijaan (GitHub-ilmoituksen enimmäiskoko on 65 536
   merkkiä). Jaa mieluummin 100–200 rivin eriin, niin tarkistus on helpompaa.
7. Täytä *Nimi kiitoksissa* ja kerro *Kuvaus*-kentässä alkuperä ("Pekka Laineen sanasto, 600 termiä").
8. Valitse *Käytä vain virheettömiä rivejä*, jos virheelliset rivit saa ohittaa. Muuten mitään ei tallenneta ennen kuin kaikki
   rivit ovat kunnossa.
9. Jos ehdottaja ei käytä GitHubia, kiitosnimi annetaan lomakkeella; ylläpitäjä voi tuoda tiedoston myös suoraan:
   `python3 scripts/cli.py import-csv tiedosto.csv --name "Prof. Pekka Laine, emeritus"`.

## Käyttöhuomautus-kentän sovittu muoto
`puhek.` (puhekieli), `vanh.` (vanhentunut), `SV: …`, `Lat.: …`. Esimerkki: `vanh. SV: promotor; Lat.: promotor`.
