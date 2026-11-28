# Arvioijan opas (hallituksen jäsenille)

Ei koodia, ei YAML:ia. Yhden ehdotuksen tarkistus kestää noin viisi minuuttia. Tarvitset vain GitHub-tunnuksen ja
kirjoitusoikeuden (*Write*) sanakirjan arkistoon.

## 1. Mistä ehdotukset tulevat?

Kuka tahansa täyttää lomakkeen GitHubissa. Botti tarkistaa sen ja tekee **muutosehdotuksen** (englanniksi *pull request*,
lyhyesti PR). Näet ne arkiston välilehdellä **Pull requests**. Jos haluat sähköpostiviestin uusista, paina arkiston
oikeasta yläkulmasta **Watch → Custom → Pull requests**. Mitään ei julkaista ennen kuin **sinä** hyväksyt.

## 2. Mitä muutosehdotuksessa näkyy? (ylhäältä alas)

1. **⚠️ Tarkista erityisesti**: botin epäilyt. Tässä voi olla esimerkiksi verkko-osoitteita määritelmässä, tuntemattomia sivustoja,
   roskapostimaisia tai loukkaavia sanoja, ensikertalainen ehdottaja tai uusi GitHub-tili. Jos tätä osiota ei ole, mitään
   epäilyttävää ei löytynyt. Se ei silti tarkoita, että sisältö on oikein: lue silti käännökset.
2. **Perustelu**: ehdottajan oma selitys (muokkauksissa ja poistoissa).
3. **Muutokset**: yhteenvetotaulukko ja jokaisesta termistä ennen/jälkeen-taulukko. **➕** = lisätty, **➖ ~~yliviivattu~~** =
   poistuu, **•** = kenttä muuttui. Isossa taulukkoehdotuksessa kaikki rivit ovat taitettavassa kohdassa "Kaikki muutetut arvot".
4. **Huomiot / Varoitukset / Ohitetut rivit**: esim. "sama suomennos on jo toisella termillä", "linkki jätettiin pois,
   koska termiä ei ole", "rivi ei muuttanut mitään".
5. **Tarkistuslista**: voit merkitä kohdat rastilla sitä mukaa kun käyt ne läpi.

**Nyrkkisääntö:** jos "Tarkista erityisesti" -osiossa on spam-sanoja, loukkaavia sanoja tai vieraita linkkejä, sulje muutosehdotus (ks. 4).
Jos siinä on vain ensikertalainen ehdottaja, lue sisältö normaalia tarkemmin.

## 3. Kolme vaihtoehtoa

| Haluan… | Tee näin |
|---|---|
| **Hyväksyä** | Avaa välilehti **Files changed**, paina **Review changes**, valitse **Approve** ja **Submit review**. Paina sitten vihreää **Merge pull request** ja **Confirm merge**. Validate-merkintää ei ehkä näy botin muutosehdotuksessa; se on normaalia, jos `SUBMISSION_TOKEN` puuttuu. Ehdottaja saa kiitoksen, sivusto päivittyy minuuteissa. Jos nappi on harmaa ja kertoo odottavansa tarkistusta (*checks*), pyydä ylläpitäjää. |
| **Muuttaa jotain** (esim. suomennos) | Avaa ehdotus, josta muutosehdotus syntyi (muutosehdotuksen ensimmäisellä rivillä lukee ehdotuksen numero, ja kolmannella rivillä on *Closes #…*). Paina ehdotuksen oikean yläkulman **⋯ → Edit**. Ehdotuksen teksti koostuu lomakkeen otsikoista (esim. `### Suomenkielinen vastine / Finnish translation`) ja niiden alla olevista vastauksista. Muuta vain vastauksen tekstiä, esim. `rinnastus` → `kohdistus`, ja jätä otsikot paikalleen. Tallenna: botti päivittää muutosehdotuksen minuutissa. **Älä muokkaa muutosehdotuksen tiedostoja**, botti ylikirjoittaa ne. Voit myös kysyä ehdottajalta kommentilla ehdotuksessa. Muutoksen voi tehdä vain, kun ehdotus on auki. Kun botti on päivittänyt muutosehdotuksen, tarkista se ja hyväksy uudelleen. |
| **Hylätä** | Paina muutosehdotuksessa **Close pull request** ja kirjoita syy kommenttikenttään samalla. Botti kertoo ehdottajalle, merkitsee ehdotuksen hylätyksi ja sulkee sen. |

Jos muokattu ehdotus ei kelpaa botille, botti sulkee vanhan muutosehdotuksen ja kommentoi ehdottajalle, mitä pitää korjata. Kun ehdottaja on korjannut ehdotuksensa, botti avaa uuden muutosehdotuksen.

## 4. Epäilyttävä tai loukkaava ehdotus (roskaviesti)

1. Lisää muutosehdotukseen tunniste **spam** (oikealla *Labels*) ja paina **Close pull request**. Silloin ehdottaja ei saa ystävällistä
   "tee uusi ehdotus" -viestiä; ehdotus suljetaan hylättynä ja jää näkyviin, joten kukaan ei ihmettele, minne se katosi.
2. Jos ehdottaja jatkaa, avaa hänen profiilinsa (linkki muutosehdotuksen ensimmäisellä rivillä) → **Block user**. Organisaation
   tasolla estäminen ja ehdotuksen poistaminen (*Delete issue*) vaativat ylläpitäjän oikeudet: pyydä ylläpitäjää.
3. Loukkaava teksti kannattaa pyytää ylläpitäjää poistamaan kokonaan.

## 4b. Henkilötietoja sisältävä ehdotus

Botti ei tee muutosehdotusta, jos ehdotuksessa on henkilötunnus, syntymäaika, potilaan nimi, sähköposti tai puhelinnumero; se kertoo ehdottajalle syyn ja
lainaa epäilyttävän kohdan (kyseessä voi olla virhehälytys, esim. lähdeviite). Ehdotus on silti **julkinen**. Jos kyse on aidosti henkilötiedosta,
pyydä ylläpitäjää (yhteystieto: sivuston *Osallistu*-sivu tai yhdistyksen sähköposti) poistamaan ehdotus heti (*Delete issue*), älä vain sulje sitä, sillä vanha teksti jää muutoshistoriaan.

## 4c. Muut botin huomautukset

- **Kiitoksissa näkyvä nimi** näkyy muutosehdotuksen alussa. Nimi on julkinen pysyvästi: tarkista, että se on ehdottajan oma nimi (tarkistuslistassa on rivi tälle).
  Jos nimi näyttää viralliselta ("hallitus"), sisältää linkin tai roskaposti-sanoja tai sekoittaa aakkosia, botti jättää nimen pois, kertoo siitä kohdassa Huomiot ja kirjaa tekijäksi pelkän GitHub-tunnuksen.
- **Kyrillinen kirjain latinalaisessa sanassa**: botti korjaa sen ja kertoo asiasta; tarkista huomioista, että korjaus on oikea.
- **Taulukkoehdotus**: rivien numerointi on sama kuin taulukossa (otsikkorivi on rivi 1). "Ohitetut rivit" ovat rivejä, jotka eivät muuttaneet mitään tai jotka
  ehdottaja pyysi ohittamaan (valinta *Käytä vain virheettömiä rivejä*).
- **Nimen muutos**: otsikossa lukee "Nimen muutos"; muut termit, joiden linkit päivittyivät, listataan huomioissa.

## 5. Kiistanalainen suomennos

1. Älä hyväksy muutosehdotusta ennen kuin kiista on ratkaistu.
2. Pyydä molempia asiantuntijoita perustelemaan lähteellä (TSK, Kielitoimiston sanakirja, oppikirja ja sivunumero) ehdotuksen kommenteissa.
3. Kun yhteisymmärrys löytyy, ehdottaja muokkaa ehdotustaan (ensisijainen suomennos ensimmäiseksi) tai hallituksen jäsen tekee sen. Muutosehdotus näyttää
   huomiona, kun ensisijainen suomennos vaihtuu.
4. Jos sopua ei synny, ensimmäiseksi tulee vakiintunein ja lähteellä tuettu vastine; toinen kirjataan käyttöhuomautukseen (`Myös X (lähde)`).
5. Kirjaa perustelu käyttöhuomautukseen, jotta ratkaisu säilyy. Jos kaksi asiantuntijaa muokkaa samaa termiä, tarkista molemmat
   muutosehdotukset ennen kuin hyväksyt kumpaakaan: myöhempi muokkaus voi korvata aiemman huomautuksen.

## 6. Kaksi ehdotusta samasta termistä

Botti päivittää ristiriitaiset avoimet ehdotukset automaattisesti jokaisen hyväksynnän jälkeen. Jos PR näyttää silti
vanhentuneelta tai ristiriitaiselta, lisää ehdotukseen tunniste (*label*) **retry**; botti ajaa ehdotuksen uudelleen ja poistaa tunnisteen.

## 7. Kun jokin menee pieleen

Pyydä apua ylläpitäjältä ja kerro muutosehdotuksen numero. Tekniset vaiheet: [MAINTAINERS.md](MAINTAINERS.md) (englanniksi).

## Hyvän suomennoksen tunnusmerkit

- Vakiintunut käyttö: Kielitoimiston sanakirja, alan oppikirjat. Esimerkki: *alignment* → **rinnastus**
  (tärkein ensin), *kohdistus*, *linjaus* (vaihtoehtoja).
- Useita vaihtoehtoja: tärkein ensin. Lyhenteet omalle riville.
- Lähde mukaan aina kun mahdollista. Määritelmä 1–2 selkeää virkettä.
- Katso termin *Katso myös* -linkit: samalla alalla käytetyt termit kannattaa kääntää johdonmukaisesti.
