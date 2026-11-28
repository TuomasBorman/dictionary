/* Finnish Bioinformatics Dictionary – client-side app (no dependencies). */
(() => {
  "use strict";

  // ------------------------------------------------------------------ i18n
  const STRINGS = {
    fi: {
      skip: "Siirry sisältöön", nav_browse: "Selaa", nav_contribute: "Osallistu", nav_about: "Tietoja",
      search_label: "Hae termiä", search_placeholder: "Hae englanniksi tai suomeksi…", loading: "Ladataan…",
      load_error: "Sanakirjan lataus epäonnistui.",
      terms: "termiä", contributors: "osallistujaa", needs_translation: "odottaa käännöstä",
      browse_title: "Selaa aakkosittain", by_en: "Englanti", by_fi: "Suomi",
      recent: "Viimeksi lisätyt", random: "Satunnainen termi", another: "Toinen",
      results: n => n === 1 ? "1 tulos" : `${n} tulosta`, no_results: q => `Termiä ”${q}” ei löytynyt.`,
      suggest_new: "Ehdota uutta termiä", suggest_this: q => `Ehdota termiä ”${q}”`,
      did_you_mean: "Tarkoititko", fuzzy: "lähellä",
      f_english: "Englanniksi", f_finnish: "Suomeksi", f_abbrev: "Lyhenne", f_definition: "Määritelmä",
      f_definition_en: "Määritelmä (englanniksi)", f_note: "Käyttöhuomautus", f_see_also: "Katso myös", f_sources: "Lähteet",
      f_contributors: "Tekijät", f_added: "Lisätty", synonyms: "Myös",
      no_translation: "Ei vielä suomenkielistä vastinetta", help_translate: "Ehdota käännöstä",
      suggest_edit: "Korjaa", suggest_remove: "Ehdota poistoa", copy_link: "Kopioi linkki", copied: "Linkki kopioitu",
      translate: "Käännä englanniksi ↗", next_note: "Painikkeet avaavat GitHub-lomakkeen (ilmainen GitHub-tunnus tarvitaan). Hallituksen jäsen tarkistaa ehdotuksen ennen julkaisua.",
      a11y_title: "Saavutettavuusseloste",
      a11y_page: [
        ["Tilanne", "Sivusto on suunniteltu WCAG 2.2 -tason AA mukaiseksi. Omassa arvioinnissamme (automaattinen axe-core-testaus ja käsin tehty näppäimistö-, zoomaus-, väri- ja ruudunlukijatestaus, vaalea ja tumma teema, suomi ja englanti, työpöytä ja 320 px) ei löytynyt AA-tason virheitä. Arviointia ei ole tehnyt ulkopuolinen taho, eikä sivustoa ole testattu kaikilla ruudunlukijoilla."],
        ["Tiedossa olevat puutteet", "Osallistuminen tapahtuu GitHubin lomakkeilla; GitHub on kolmannen osapuolen palvelu, emmekä voi vaikuttaa sen saavutettavuuteen. Vaihtoehtona on yhteydenotto yhdistykseen (alla), jolloin hallitus kirjaa ehdotuksen puolestasi. Hakutuloslistan toimintaa (combobox) ei ole testattu kaikilla apuvälineillä. Termien sisällön kirjoittaa yhteisö."],
        ["Palaute", "Jos huomaat saavutettavuusongelman, kerro siitä ylläpitäjälle (alla). Pyrimme vastaamaan 14 päivän kuluessa."],
        ["Valvonta", "Jos et ole tyytyväinen vastaukseemme, voit ilmoittaa asiasta Etelä-Suomen aluehallintovirastolle (saavutettavuusvaatimukset.fi)."]
      ],
      privacy_title: "Tietosuoja",
      privacy_page: [
        ["Mitä tietoja julkaistaan?", "Kun ehdotat termiä tai korjausta, GitHub-käyttäjätunnuksesi ja vapaaehtoisesti antamasi nimi julkaistaan tekijätietona termin sivulla, tekijäluettelossa, ladattavissa tiedostoissa ja muutoshistoriassa. Voit valita lomakkeelta ”Älä lisää nimeäni”: silloin nimeäsi ei näytetä sivustolla eikä tiedostoissa, mutta tunnuksesi jää ehdotuksen ja muutosehdotuksen historiaan GitHubissa."],
        ["Miksi?", "Tekijätiedot kiittävät osallistujia ja noudattavat CC BY 4.0 -lisenssin nimeämisvaatimusta. Tietoja käsitellään sanakirjan ylläpitoa ja tekijöiden kiittämistä varten."],
        ["Kuinka kauan?", "Julkaistut tiedot säilyvät pysyvästi muutoshistoriassa, julkaisuversioissa ja mahdollisissa kopioissa (esim. Zenodo, haarautumat). Sivustolta ja tiedostoista ne voidaan poistaa pyynnöstä, mutta historiasta ja kopioista ei aina kokonaan."],
        ["Oikeutesi", "Voit pyytää nimesi tai tunnuksesi poistamista, tarkistusta tai korjausta ottamalla yhteyttä ylläpitäjään (alla). Sinulla on oikeus tehdä valitus Tietosuojavaltuutetun toimistolle (tietosuoja.fi)."],
        ["Kolmannet osapuolet", "Ehdotukset tehdään GitHubissa (GitHub, Inc., Yhdysvallat), jonka omat ehdot ja tietosuojakäytäntö koskevat sitä. Tämä sivusto ei käytä evästeitä, seurantaa eikä ulkopuolisia fontteja."],
        ["Älä lähetä henkilötietoja", "Lomakkeet ovat julkisia. Älä kirjoita niihin potilas- tai muita henkilötietoja (nimiä, henkilötunnuksia, syntymäaikoja, yksittäistapauksia)."]
      ],
      privacy_contact: "Yhteystiedot tietosuoja-asioissa:",
      hero_title: "Suomennokset bioinformatiikan termeille", improve: "Täydennä tätä termiä", who_title: "Kuka ylläpitää?",
      who_text: (who, url) => `Sanakirjaa ylläpitää ${who} (${url}). Alkuperäinen sisältö on yhdistyksen aiemmin ylläpitämästä sanakirjasta; uudet ehdotukset ja korjaukset tulevat yhteisöltä, ja hallituksen jäsen tarkistaa jokaisen ennen julkaisua. Termin tekijät näkyvät termin sivulla.`,
      dl_desc: { "dictionary.csv": "taulukkolaskentaan", "dictionary.json": "ohjelmille, kaikki kentät", "dictionary.yaml": "sama kuin JSON", "bulk-template.csv": "pohja monen termin ehdotukseen" },
      coverage: (n, m) => `Sanakirjassa on ${n} termiä, joista ${m} odottaa vielä suomennosta; määritelmät ovat suomeksi. Se kattaa lähinnä klassista bioinformatiikkaa: uudemmat alat, kuten genomieditointi ja kliininen genomiikka, ovat vielä vajaasti katettuja. Ehdotukset tarkistaa hallituksen jäsen ennen julkaisua.`,
      elsewhere: "Ei löydy? Kokeile myös:", attrib: (title, who, lic) => `Lähde: ${title}, ${who}, ${lic}.`, no_exact: q => `Sanakirjassa ei ole termiä ”${q}”, mutta hakusana esiintyy näissä:`,
      privacy: "GitHub-tunnuksesi ja nimesi julkaistaan tekijätietona, ellet valitse lomakkeelta ”Älä lisää nimeäni”.",
      search_cleared: "Haku tyhjennetty", suggested: "suositeltava", share: "Jaa", add_info: "Lisää tietoa", new_tab: "avautuu uuteen välilehteen, GitHub", new_tab_plain: "avautuu uuteen välilehteen", nav_label: "Päävalikko", lang_set: "Kieli: suomi",
      search_results: "Hakutulokset", search_title: q => `Haku: ${q}`, another_label: "Näytä toinen satunnainen termi",
      back_to_search: "← Takaisin hakuun", for_term: "termille", cite: "Viittaa tähän termiin", copy_bibtex: "Kopioi BibTeX", bib_copied: "BibTeX kopioitu", cite_text: (title, url, d) => `Suomen bioinformatiikkayhdistys. Bioinformatiikan sanakirja: ”${title}”. ${url} (viitattu ${d}).`,
      none_yet_sources: "Ei vielä lähteitä", none_yet_def: "Ei vielä määritelmää", none_yet_see: "Ei vielä linkkejä toisiin termeihin",
      add_source: "Lisää lähde", add_def: "Ehdota määritelmää", add_link: "Linkitä toiseen termiin", add_def_en: "Lisää englanninkielinen määritelmä",
      back: "← Takaisin", not_found: "Termiä ei löytynyt.",
      missing_title: "Odottaa käännöstä",
      missing_intro: "Näille termeille ei vielä ole suomenkielistä vastinetta. Osaatko auttaa?",
      contributors_title: "Osallistujat",
      contributors_intro: "Kiitos kaikille, jotka ovat ehdottaneet ja korjanneet termejä!",
      n_terms: n => n === 1 ? "1 termi" : `${n} termiä`,
      legacy_note: "Sanakirjan alkuperäinen sisältö",
      hero: "Avoin, yhteisön ylläpitämä englanti–suomi-sanakirja bioinformatiikan termeille. Kuka tahansa voi ehdottaa uusia termejä tai korjauksia.",
      contribute_title: "Osallistu sanakirjan tekemiseen",
      contribute_intro: "Sanakirja on yhteisön yhteinen. Ehdotukset tehdään GitHubissa lomakkeella – koodia ei tarvitse osata. Hallitus lukee jokaisen ehdotuksen ennen julkaisua, ja nimesi lisätään tekijöihin.",
      own_words: "Kirjoita selitykset omin sanoin: älä kopioi oppikirjasta, Wikipediasta tai tekoälyltä (tekijänoikeus). Oppilaan tai opiskelijan selkokielinen selitys on tervetullut; hallituksen jäsen tarkistaa faktat.",
      pick_title: "Löydä muokattava termi", pick_hint: "Et muista täsmällistä kirjoitusasua? Hae termi: lomake aukeaa valmiiksi täytettynä.", pick_label: "Hae termiä englanniksi tai suomeksi", pick_none: "Ei osumia. Voit ehdottaa uutta termiä.", pick_edit: "Korjaa", pick_add: "Lisää tietoa", pick_remove: "Poista",
      c_new: "Uusi termi", c_new_d: "Ehdota termiä, joka puuttuu sanakirjasta. Suomennosta ei tarvitse tietää.",
      c_add: "Lisää termiin tietoa", c_add_d: "Lisää vastine, synonyymi, lähde tai linkki toiseen termiin. Mitään ei korvata.",
      c_edit: "Korjaa termiä", c_edit_d: "Korjaa käännös tai määritelmä. Helpointa: hae termi ja paina ”Korjaa”, jolloin lomake on valmiiksi täytetty.",
      c_remove: "Poista termi", c_remove_d: "Ilmoita kaksoiskappaleesta tai virheellisestä termistä.",
      c_bulk: "Monta termiä kerralla", c_bulk_d: "Lisää tai korjaa monta termiä taulukolla (Excel tai CSV).",
      how_title: "Näin se toimii",
      how: ["Paina jotakin yllä olevista painikkeista. GitHub avaa lomakkeen (tarvitset ilmaisen GitHub-tunnuksen). Täytä lomake ja paina vihreää Create-painiketta.",
            "Muutaman sekunnin kuluttua lomakkeen alle ilmestyy automaattinen viesti. Se kertoo, onko kaikki kunnossa, ja jos ei, mitä pitää korjata. Korjaat ehdotusta painamalla kolmea pistettä (⋯) → Edit.",
            "Hallituksen jäsen lukee ehdotuksen ja julkaisee sen tai kysyy lisää.",
            "Sivusto päivittyy automaattisesti, ja nimesi näkyy termin tekijöissä (jos et toisin halua)."],
      guide_title: "Mitä mihinkin kenttään?",
      guide: [["Englanninkielinen termi ja synonyymit", "Pääterminä yleisin nimi; saman asian muut nimet synonyymeinä."],
              ["Suomenkielinen vastine", "Vakiintunein ensin. Useita voi antaa, yksi per rivi."],
              ["Katso myös", "Liittyvä mutta eri asia (esim. ”alignment” ja ”BLAST”). Linkki näkyy kummallakin termillä."],
              ["Lähteet", "Linkki, DOI, PMID, kirja, artikkeli tai BibTeX-merkintä (liitä sellaisenaan). Lähteet auttavat hallitusta hyväksymään ehdotuksen nopeammin."]],
      no_github: "Ei GitHub-tunnusta?", no_github_text: "Tunnus on ilmainen ja nimeäsi ei tarvitse kertoa (koulun Google-tunnuksella kirjautuminen toimii usein myös; jos koulun verkko estää github.com-sivuston, käytä kotiverkkoa). Luo se täällä:",
      contact_text: "Et halua tunnusta? Lähetä ehdotus sähköpostilla, niin hallitus kirjaa sen puolestasi:",
      contact_society: "Et halua tunnusta? Ota yhteyttä yhdistykseen, niin hallitus kirjaa ehdotuksesi puolestasi:",
      mail_fix: "Ilmoita virheestä sähköpostilla", mail_subject: "Sanakirja: ", audience: "Opiskelijoille, opettajille ja tutkijoille.",
      bulk_title: "Isommat muutokset",
      bulk_text: "Lataa koko sanakirja CSV-tiedostona, muokkaa sitä taulukkolaskentaohjelmassa ja liitä muutetut rivit joukkoehdotuslomakkeeseen. Voit käyttää myös valmista pohjaa.",
      no_repo: "Lomakelinkit toimivat, kun sivusto on julkaistu GitHubissa.",
      about_title: "Tietoja sanakirjasta",
      about_text: "Sanakirja kokoaa bioinformatiikan englanninkielisille termeille suomenkieliset vastineet ja määritelmät. Se perustuu yhdistyksen aiemmin ylläpitämään sanakirjaan, ja nyt kuka tahansa voi osallistua sen kehittämiseen.",
      downloads: "Lataukset", downloads_text: "Koko sanakirja on vapaasti ladattavissa:",
      license_title: "Lisenssi", license_text: "Sanakirjan sisältö on julkaistu lisenssillä",
      source_code: "Lähdekoodi ja muutoshistoria", updated: "Päivitetty",
      maintained_by: "Ylläpitäjä",
    },
    en: {
      skip: "Skip to content", nav_browse: "Browse", nav_contribute: "Contribute", nav_about: "About",
      search_label: "Search for a term", search_placeholder: "Search in English or Finnish…", loading: "Loading…",
      load_error: "Could not load the dictionary.",
      terms: "terms", contributors: "contributors", needs_translation: "need a translation",
      browse_title: "Browse alphabetically", by_en: "English", by_fi: "Finnish",
      recent: "Recently added", random: "Random term", another: "Another",
      results: n => n === 1 ? "1 result" : `${n} results`, no_results: q => `No term found for “${q}”.`,
      suggest_new: "Suggest a new term", suggest_this: q => `Suggest “${q}”`,
      did_you_mean: "Did you mean", fuzzy: "close match",
      f_english: "English", f_finnish: "Finnish", f_abbrev: "Abbreviation", f_definition: "Definition (Finnish)",
      f_definition_en: "Definition", f_note: "Usage note", f_see_also: "See also", f_sources: "Sources",
      f_contributors: "Contributors", f_added: "Added", synonyms: "Also",
      no_translation: "No Finnish translation yet", help_translate: "Suggest a translation",
      suggest_edit: "Edit", suggest_remove: "Suggest removal", copy_link: "Copy link", copied: "Link copied",
      translate: "Translate to English ↗", next_note: "The buttons open a GitHub form (a free GitHub account is needed). A board member reviews every suggestion before it is published.",
      a11y_title: "Accessibility statement",
      a11y_page: [
        ["Status", "The site is designed to meet WCAG 2.2 level AA. Our own assessment (automated axe-core testing plus manual keyboard, zoom, colour and screen-reader-structure testing, light and dark theme, Finnish and English, desktop and 320 px) found no AA failures. The assessment was not made by an external party and the site has not been tested with every screen reader."],
        ["Known limitations", "Contributing happens through GitHub forms; GitHub is a third-party service whose accessibility we do not control. As an alternative, contact the society (below) and the board enters your suggestion for you. The search result list (combobox) has not been tested with all assistive technologies. Term content is written by the community."],
        ["Feedback", "If you notice an accessibility problem, tell the maintainer (below). We aim to answer within 14 days."],
        ["Enforcement", "If you are not satisfied with our answer you can report it to the Regional State Administrative Agency for Southern Finland (saavutettavuusvaatimukset.fi)."]
      ],
      privacy_title: "Privacy",
      privacy_page: [
        ["What is published?", "When you suggest a term or a correction, your GitHub username and the optional name you give are published as contributor credit on the term page, in the contributors list, in the downloadable files and in the change history. You can tick “Do not credit me” in the form: then your name is not shown on the site or in the files, but your username stays in the history of the submission and pull request on GitHub."],
        ["Why?", "Credits thank contributors and meet the attribution requirement of the CC BY 4.0 licence. The data is processed to run the dictionary and to credit contributors."],
        ["For how long?", "Published data stays permanently in the change history, in releases and in possible copies (e.g. Zenodo, forks). On request it can be removed from the site and the files, but not always completely from history and copies."],
        ["Your rights", "You can ask for your name or username to be removed, checked or corrected by contacting the maintainer (below). You have the right to complain to the Finnish Data Protection Ombudsman (tietosuoja.fi)."],
        ["Third parties", "Suggestions are made on GitHub (GitHub, Inc., USA), which has its own terms and privacy policy. This website uses no cookies, tracking or third-party fonts."],
        ["Do not send personal data", "The forms are public. Do not enter patient or other personal data (names, identity numbers, birth dates, individual cases)."]
      ],
      privacy_contact: "Contact for privacy matters:",
      hero_title: "Finnish translations of bioinformatics terms", improve: "Improve this entry", who_title: "Who runs this?",
      who_text: (who, url) => `The dictionary is run by ${who} (${url}). The original content comes from the dictionary the society maintained earlier; new suggestions and corrections come from the community, and a board member reviews each one before it is published. Contributors are listed on each term page.`,
      dl_desc: { "dictionary.csv": "for spreadsheets", "dictionary.json": "for programs, all fields", "dictionary.yaml": "same as JSON", "bulk-template.csv": "template for suggesting many terms" },
      coverage: (n, m) => `The dictionary has ${n} terms, ${m} of which still wait for a Finnish translation; definitions are in Finnish. It covers mostly classical bioinformatics: newer fields such as genome editing and clinical genomics are still thinly covered. A board member reviews each suggestion before it is published.`,
      elsewhere: "Not found? Also try:", attrib: (title, who, lic) => `Source: ${title}, ${who}, ${lic}.`, no_exact: q => `There is no entry “${q}”, but the word appears in these:`,
      privacy: "Your GitHub username and name are published as contributor credit unless you tick “Do not credit me” in the form.",
      search_cleared: "Search cleared", suggested: "preferred", share: "Share", add_info: "Add information", new_tab: "opens in a new tab, GitHub", new_tab_plain: "opens in a new tab", nav_label: "Main", lang_set: "Language: English",
      search_results: "Search results", search_title: q => `Search: ${q}`, another_label: "Show another random term",
      back_to_search: "← Back to search", for_term: "for", cite: "Cite this entry", copy_bibtex: "Copy BibTeX", bib_copied: "BibTeX copied", cite_text: (title, url, d) => `Finnish Society for Bioinformatics. Bioinformatiikan sanakirja (Finnish Bioinformatics Dictionary): “${title}”. ${url} (accessed ${d}).`,
      none_yet_sources: "No references yet", none_yet_def: "No definition yet", none_yet_see: "No links to other terms yet",
      add_source: "Add a reference", add_def: "Suggest a definition", add_link: "Link to another term", add_def_en: "Add an English definition",
      back: "← Back", not_found: "Term not found.",
      missing_title: "Needs a translation",
      missing_intro: "These terms do not have a Finnish translation yet. Can you help?",
      contributors_title: "Contributors",
      contributors_intro: "Thank you to everyone who has suggested and corrected terms!",
      n_terms: n => n === 1 ? "1 term" : `${n} terms`,
      legacy_note: "Original content of the dictionary",
      hero: "An open, community-maintained English–Finnish dictionary of bioinformatics terms. Anyone can suggest new terms or corrections.",
      contribute_title: "Contribute to the dictionary",
      contribute_intro: "The dictionary belongs to the community. Suggestions are made with a form on GitHub – no coding needed. The board reviews every suggestion; once approved it is published automatically and you are credited as a contributor.",
      own_words: "Write explanations in your own words: do not copy from textbooks, Wikipedia or AI (copyright). Plain-language explanations by students are welcome; a board member checks the facts.",
      pick_title: "Find the term to change", pick_hint: "Cannot remember the exact spelling? Search for the term: the form opens prefilled.", pick_label: "Search a term in English or Finnish", pick_none: "No matches. You can suggest a new term.", pick_edit: "Edit", pick_add: "Add information", pick_remove: "Remove",
      c_new: "New term", c_new_d: "Suggest a term that is missing from the dictionary. You do not need to know the Finnish translation.",
      c_add: "Add to a term", c_add_d: "Add a translation, synonym, reference or link to a related term. Nothing is replaced.",
      c_edit: "Correct a term", c_edit_d: "Fix a translation or definition. Easiest: find the term and press “Edit”, which opens a prefilled form.",
      c_remove: "Remove a term", c_remove_d: "Report a duplicate or an incorrect term.",
      c_bulk: "Bulk submission", c_bulk_d: "Add or edit many terms at once with a spreadsheet (CSV/Excel).",
      how_title: "How it works",
      how: ["Press one of the buttons above. GitHub opens a form (you need a free GitHub account). Fill it in and press the green Create button.",
            "A few seconds later an automatic message appears under your form. It says whether everything is fine and, if not, what to fix. To correct your suggestion press the three dots (⋯) → Edit.",
            "A board member reads the suggestion and publishes it, or asks questions.",
            "The website updates automatically and your name appears among the term's contributors (unless you prefer otherwise)."],
      guide_title: "What goes where?",
      guide: [["English term and synonyms", "The most common name as the main term; other names for the same thing as synonyms."],
              ["Finnish translation", "The best-established one first. You can give several, one per line."],
              ["See also", "Related but different things (e.g. “alignment” and “BLAST”). The link shows on both terms."],
              ["References", "A link, DOI, PMID, book, article or a BibTeX entry (paste it as it is). References help the board approve a suggestion faster."]],
      no_github: "No GitHub account?", no_github_text: "An account is free and you do not have to give your name (signing in with a school Google account often works too; if the school network blocks github.com, use another network). Create one here:",
      contact_text: "Prefer not to? Email your suggestion and the board will enter it for you:",
      contact_society: "Prefer not to? Contact the society and the board will enter your suggestion for you:",
      mail_fix: "Report a mistake by e-mail", mail_subject: "Dictionary: ", audience: "For students, teachers and researchers.",
      bulk_title: "Larger changes",
      bulk_text: "Download the whole dictionary as CSV, edit it in a spreadsheet and paste the changed rows into the bulk submission form. You can also start from the template.",
      no_repo: "The form links work once the site is published on GitHub.",
      about_title: "About the dictionary",
      about_text: "The dictionary collects Finnish translations and definitions for English bioinformatics terms. It is based on the dictionary previously maintained by the society, and anyone can now take part in developing it.",
      downloads: "Downloads", downloads_text: "The whole dictionary is freely available:",
      license_title: "License", license_text: "The content of the dictionary is published under",
      source_code: "Source code and change history", updated: "Updated",
      maintained_by: "Maintained by",
    },
  };
  const LANG_KEY = "finbiodic-lang";
  let lang = "fi";
  try {
    lang = localStorage.getItem(LANG_KEY) || ((navigator.language || "fi").toLowerCase().startsWith("fi") ? "fi" : "en");
  } catch { lang = (navigator.language || "fi").toLowerCase().startsWith("fi") ? "fi" : "en"; }
  if (!STRINGS[lang]) lang = "fi";
  const t = (key, ...args) => {
    const v = STRINGS[lang][key] ?? STRINGS.fi[key] ?? key;
    return typeof v === "function" ? v(...args) : v;
  };

  // ------------------------------------------------------------------ helpers
  const $ = sel => document.querySelector(sel);
  const main = $("#main");
  const input = $("#q");
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const GREEK = { α: "alpha", β: "beta", γ: "gamma", δ: "delta", ε: "epsilon", ζ: "zeta", η: "eta", θ: "theta", ι: "iota",
    κ: "kappa", λ: "lambda", μ: "mu", µ: "mu", ν: "nu", ξ: "xi", ο: "o", π: "pi", ρ: "rho", σ: "sigma", ς: "sigma", τ: "tau",
    υ: "upsilon", φ: "phi", χ: "chi", ψ: "psi", ω: "omega" };
  // Matching ignores case, accents, ligatures (ﬁ), full-width letters, invisible characters, hyphens/dashes and curly
  // quotes; Greek letters match their names (α-helix = alpha helix).
  const foldChar = c => {
    let x = c.toLowerCase();
    if (/[\u00ad\u200b-\u200f\u2060\ufeff]/.test(x)) return "";
    x = x.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[\u2010-\u2015\u2212-]/g, " ").replace(/[\u2019\u2018\u2032]/g, "'");
    return [...x].map(ch => GREEK[ch] ?? ch).join("");
  };
  // Cyrillic letters that look like Latin ones ("аllele" typed with a Cyrillic а): treated as the Latin letter when mixed with Latin.
  const CYR = { а: "a", е: "e", о: "o", р: "p", с: "c", х: "x", у: "y", к: "k", м: "m", н: "h", т: "t", в: "b", і: "i", ј: "j",
                А: "A", В: "B", Е: "E", К: "K", М: "M", Н: "H", О: "O", Р: "P", С: "C", Т: "T", Х: "X", У: "Y" };
  const unmix = x => /[\u0400-\u04ff]/.test(x) && /[A-Za-z]/.test(x) ? x.replace(/[\u0400-\u04ff]/g, c => CYR[c] ?? c) : x;
  const fold = s => [...unmix(String(s ?? ""))].map(foldChar).join("");
  // Small British/American spelling table, applied to the search index and the query (not to what is shown).
  const ALIASES = [[/sulph/g, "sulf"], [/colour/g, "color"], [/centre/g, "center"], [/isation/g, "ization"],
                   [/analyse/g, "analyze"], [/haem/g, "hem"], [/oestr/g, "estr"], [/fibre/g, "fiber"], [/litre/g, "liter"]];
  const norm = s => { let x = fold(s).replace(/\s+/g, " ").trim(); for (const [re, to] of ALIASES) x = x.replace(re, to); return x; };
  const collator = new Intl.Collator("fi", { sensitivity: "base", ignorePunctuation: true });
  const sortKey = s => String(s).replace(/^[^\p{L}\p{N}]+/u, "");
  const cmp = (a, b) => collator.compare(sortKey(a), sortKey(b));

  let DATA = null, TERMS = [], BY_ID = new Map(), SEARCH = [];

  function highlight(text, q) {
    text = String(text ?? "");
    if (!q) return esc(text);
    // Build a folded copy with an index map so "a" matches "ä" etc.
    let folded = "", map = [];
    for (let i = 0; i < text.length; i++) {
      const f = foldChar(text[i]);
      for (let k = 0; k < f.length; k++) { folded += f[k]; map.push(i); }
    }
    const tokens = q.split(/\s+/).filter(x => x.length > 0).sort((a, b) => b.length - a.length);
    const marks = new Array(text.length).fill(false);
    for (const tok of tokens) {
      let from = 0, idx;
      while ((idx = folded.indexOf(tok, from)) !== -1) {
        for (let k = idx; k < idx + tok.length; k++) marks[map[k]] = true;
        from = idx + tok.length;
      }
    }
    let out = "", open = false;
    for (let i = 0; i < text.length; i++) {
      if (marks[i] && !open) { out += "<mark>"; open = true; }
      if (!marks[i] && open) { out += "</mark>"; open = false; }
      out += esc(text[i]);
    }
    return out + (open ? "</mark>" : "");
  }

  function issueUrl(template, params = {}) {
    const repo = DATA?.config?.repository;
    if (!repo) return null;
    const u = new URL(`https://github.com/${repo}/issues/new`);
    u.searchParams.set("template", template);
    for (const [k, v] of Object.entries(params)) if (v) u.searchParams.set(k, v);
    return u.toString();
  }
  // GitHub prefills issue-form fields from the URL, but long URLs are refused: stay well below the limit.
  const URL_BUDGET = 6000;
  function prefilledEdit(term) {
    const params = {
      title: `[Muokkaus / Edit]: ${term.english[0]}`, term: term.id,
      english: term.english.join("\n"), finnish: (term.finnish || []).join("\n"),
      abbrev: (term.abbrev || []).join("; "), definition: term.definition || "", definition_en: term.definition_en || "", note: term.note || "",
      see_also: (term.see_also || []).map(s => s.label).join("\n"), sources: (term.sources || []).join("\n"),
    };
    let url = issueUrl("3-edit-term.yml", params);
    while (url && url.length > URL_BUDGET) {
      const biggest = Object.keys(params).filter(k => !["title", "term"].includes(k) && params[k])
        .sort((a, b) => params[b].length - params[a].length)[0];
      if (!biggest) break;
      delete params[biggest];   // an empty field means "no change", so dropping a field is safe
      url = issueUrl("3-edit-term.yml", params);
    }
    return url;
  }
  const forms = {
    new: (english = "") => issueUrl("1-new-term.yml", { english, title: english ? `[Uusi termi / New term]: ${english}` : "" }),
    add: (term, what = "") => issueUrl("2-add-to-term.yml", { term: term.id, title: `[Lisäys termiin / Add to term]: ${term.english[0]}${what ? " – " + what : ""}` }),
    edit: term => prefilledEdit(term),
    remove: term => issueUrl("4-remove-term.yml", { term: term.id, title: `[Poisto / Removal]: ${term.english[0]}` }),
    bulk: () => issueUrl("5-bulk.yml"),
  };
  const NEWTAB = (plain = false) => `<span class="visually-hidden"> (${esc(t(plain ? "new_tab_plain" : "new_tab"))})</span>`;
  // "https://bioinf.fi/" -> "bioinf.fi" for display (the link itself keeps the full address).
  const shortUrl = u => String(u).replace(/^https?:\/\//, "").replace(/\/+$/, "");
  const glyph = g => `<span aria-hidden="true">${g}</span>`;
  // `suffix` is hidden text that makes repeated links unique ("… for linkage"); it stays inside the link's name, so the visible text is part of it.
  const link = (href, label, cls = "button", suffix = "") => href
    ? `<a class="${cls}" href="${esc(href)}" target="_blank" rel="noopener">${label}${suffix ? `<span class="visually-hidden"> ${esc(suffix)}</span>` : ""}${NEWTAB()}</a>` : "";

  // Turn URLs, DOIs and PubMed ids inside a reference into links.
  const REF_RE = /(https?:\/\/[^\s<>"]*[^\s<>".,;:!?)\]'])|(?:\bdoi:\s*)?\b(10\.\d{4,9}\/[^\s<>"]*[^\s<>".,;:!?)\]'])|\bPMID:?\s*(\d{1,9})\b/gi;
  function linkify(text) {
    text = String(text ?? "");
    let out = "", last = 0;
    for (const m of text.matchAll(REF_RE)) {
      let href, label;
      if (m[1]) { href = m[1]; label = href.replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "doi:").replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, ""); }
      else if (m[2]) { href = "https://doi.org/" + m[2]; label = "doi:" + m[2]; }
      else { href = `https://pubmed.ncbi.nlm.nih.gov/${m[3]}/`; label = "PMID " + m[3]; }
      out += esc(text.slice(last, m.index)) + `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(label)}</a>`;
      last = m.index + m[0].length;
    }
    return out + esc(text.slice(last));
  }

  const ELSEWHERE = [["Tieteen termipankki", "https://tieteentermipankki.fi/"], ["Kielitoimiston sanakirja", "https://www.kielitoimistonsanakirja.fi/"]];
  const elsewhereHtml = () => `<p class="hint-empty">${esc(t("elsewhere"))} ${ELSEWHERE.map(([n, u]) =>
    `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}${NEWTAB(true)}</a>`).join(" · ")}</p>`;

  function announce(msg) {
    const live = $("#live");
    live.textContent = "";                                   // clear first so identical text is read again
    setTimeout(() => { live.textContent = msg; }, 30);
  }

  // ------------------------------------------------------------------ search
  function buildIndex() {
    SEARCH = TERMS.map(term => ({
      term,
      names: [
        ...term.english.map(v => ({ v: norm(v), w: 1, f: "en" })),
        ...(term.finnish || []).map(v => ({ v: norm(v), w: 1, f: "fi" })),
        ...(term.abbrev || []).map(v => ({ v: norm(v), w: 0.95, f: "ab" })),
      ],
      def: norm([term.definition, term.definition_en, term.note].filter(Boolean).join(" ")),
      all: norm([...term.english, ...(term.finnish || []), ...(term.abbrev || []), term.definition || "", term.definition_en || ""].join(" ")),
    }));
  }

  const WORD_START = /[\s\-(/,.'’]/;
  function nameScore(n, q) {
    if (n === q) return 100;
    if (n.startsWith(q)) return 75 - Math.min(15, (n.length - q.length) / 2);
    const idx = n.indexOf(q);
    if (idx > 0 && WORD_START.test(n[idx - 1])) return 55;
    if (idx > 0) return 35;
    // Inflected or plural query ("geenit", "sequences", "kytkentöjen"): the query is the name plus a short ending.
    if (n.length >= 4 && q.startsWith(n) && q.length - n.length <= 4) return 76;
    if (n.length >= 5) {
      const stem = n.replace(/[aeiouyäö]$/, "");   // Finnish: geeni -> geen-
      if (stem !== n && stem.length >= 4 && q.startsWith(stem) && q.length - stem.length <= 5) return 76;
    }
    return 0;
  }

  function levenshtein(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i];
      let best = i;
      for (let j = 1; j <= b.length; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        best = Math.min(best, cur[j]);
      }
      if (best > max) return max + 1;
      prev = cur;
    }
    return prev[b.length];
  }

  // Finnish case/plural endings, longest first: "aminohapposekvenssissä" -> "aminohapposekvens…", "geenejä" -> "geene…".
  const FI_ENDINGS = ["ssaan", "ssään", "ineen", "iden", "isten", "ksi", "ssa", "ssä", "sta", "stä", "lla", "llä", "lta", "ltä",
    "lle", "ien", "jen", "ten", "sten", "ita", "itä", "ia", "iä", "ja", "jä", "isena", "isenä", "isen", "iset", "isia", "isiä", "en", "in", "an", "än", "on", "ön", "un", "yn",
    "ta", "tä", "na", "nä", "t", "n", "a", "ä", "s", "i"];
  function finnishStems(word) {
    const out = new Set();
    for (const end of FI_ENDINGS) {
      if (word.length - end.length >= 4 && word.endsWith(end)) {
        const stem = word.slice(0, -end.length);
        out.add(stem);
        out.add(stem.replace(/[aeiouyäö]$/, ""));          // geeni- / geen-
        out.add(stem.replace(/nn$/, "nt").replace(/kk$/, "k").replace(/pp$/, "p").replace(/tt$/, "t"));  // kytkennän -> kytkent-
        out.add(stem.replace(/kse$/, "s").replace(/tse$/, "s"));                                       // rinnastuksen -> rinnastus-
      }
    }
    return [...out].filter(x => x.length >= 4);
  }

  // Russian keyboard layout typed by mistake ("ыутгутсу" = "sequence") and a few lecture-slide words.
  const LAYOUT = Object.fromEntries([..."йцукенгшщзхъфывапролджэячсмитьбю"].map((c, i) => [c, [..."qwertyuiop[]asdfghjkl;'zxcvbnm,."][i]]));
  const RU_ALIASES = { "днк": "dna", "рнк": "rna", "белок": "protein", "ген": "gene", "клетка": "cell", "мутация": "mutation", "геном": "genome" };
  function search(query) {
    const hits = searchCore(query);
    const raw = String(query ?? "").trim().toLowerCase();
    if (hits.length || !/^[\u0400-\u04ff\s-]+$/.test(raw)) return hits;
    const tries = [RU_ALIASES[raw], [...raw].map(c => LAYOUT[c] ?? "").join("")].filter(x => x && /[a-z]{3,}/.test(x));
    for (const alt of tries) {
      const alt_hits = searchCore(alt);
      if (alt_hits.length) return alt_hits.map(h => ({ ...h, score: Math.min(h.score, 9), field: "fuzzy" }));
    }
    return hits;
  }

  function searchCore(query) {
    const q = norm(String(query ?? "").slice(0, 200));
    if (!q) return [];
    const tokens = q.split(" ").slice(0, 8);
    const hits = [];
    for (const e of SEARCH) {
      let score = 0, field = null, nameLen = 99;
      for (const n of e.names) {
        const s = nameScore(n.v, q) * n.w;
        if (s > score || (s === score && s > 0 && n.v.length < nameLen)) { score = s; field = n.f; nameLen = n.v.length; }
      }
      if (!score && q.length >= 3 && e.def.includes(q)) { score = 12; field = "def"; }
      if (!score && tokens.length > 1 && tokens.every(tok => e.all.includes(tok))) { score = 15; field = "multi"; }
      if (score) hits.push({ term: e.term, score, field, nameLen });
    }
    if (hits.length < 3 && q.length >= 4) {
      const max = q.length >= 8 ? 2 : 1;
      const seen = new Set(hits.map(h => h.term.id));
      for (const e of SEARCH) {
        if (seen.has(e.term.id)) continue;
        let best = max + 1;
        for (const n of e.names) {
          best = Math.min(best, levenshtein(n.v, q, max));
          for (const w of n.v.split(/[\s-]+/)) if (w.length >= 6 && q.length >= 8) best = Math.min(best, levenshtein(w, q, max));
        }
        if (best <= max) hits.push({ term: e.term, score: 10 - best, field: "fuzzy" });
      }
    }
    if (!hits.some(h => h.score >= 70) && tokens.length === 1) {   // inflected Finnish word: match its stems against headwords
      const seen = new Set(hits.map(h => h.term.id));
      for (const stem of finnishStems(q)) {
        for (const e of SEARCH) {
          if (seen.has(e.term.id)) continue;
          const n = e.names.find(n => n.f !== "ab" && n.v.split(" ").some(w => w.startsWith(stem) && w.length - stem.length <= 4));
          // an inflected form counts as a direct hit (no "no entry" banner)
          if (n) { hits.push({ term: e.term, score: 76, field: n.f, nameLen: n.v.length }); seen.add(e.term.id); }
        }
      }
    }
    if (!hits.length && tokens.length > 1) {                // no entry has all words: show entries for the single words
      const seen = new Set();
      for (const tok of tokens.filter(x => x.length >= 4)) {
        for (const h of search(tok).filter(h => h.score >= 55).slice(0, 8)) {
          if (!seen.has(h.term.id)) { seen.add(h.term.id); hits.push({ ...h, score: 20, field: "part" }); }
        }
      }
    }
    if (hits.length < 3 && tokens.length > 1) {          // every word of the query is close to some word of the name
      const seen = new Set(hits.map(h => h.term.id));
      for (const e of SEARCH) {
        if (seen.has(e.term.id)) continue;
        const ok = e.names.some(n => { const words = n.v.split(" ");
          return tokens.every(t => t.length >= 3 && words.some(w => w === t || (t.length >= 5 && levenshtein(w, t, t.length >= 8 ? 2 : 1) <= (t.length >= 8 ? 2 : 1)))); });
        if (ok) hits.push({ term: e.term, score: 8, field: "fuzzy", nameLen: 99 });
      }
    }
    hits.sort((a, b) => b.score - a.score || (a.nameLen || 99) - (b.nameLen || 99) || cmp(a.term.english[0], b.term.english[0]));
    return hits.slice(0, 60);
  }

  // ------------------------------------------------------------------ views
  let resultSeq = 0;
  function resultItem(hit, q, opt = false) {
    const term = hit.term;
    const rid = `res-${resultSeq++}`;
    const fi = term.finnish?.length
      ? term.finnish.map(f => `<span lang="fi">${highlight(f, q)}</span>`).join(", ")
      : `<span class="badge warn">${esc(t("no_translation"))}</span>`;
    const syn = term.english.slice(1);
    const abbr = (term.abbrev || []).map(a => `<span class="badge">${highlight(a, q)}</span>`).join(" ");
    const defRaw = term.definition || term.definition_en || "";
    const defLang = term.definition ? "fi" : "en";
    const def = defRaw.replace(/\s*\n+\s*/g, " ");
    const short = def.length > 170 ? def.slice(0, 167).replace(/\s+\S*$/, "") + "…" : def;
    const seeOnly = !term.finnish?.length && !def && term.see_also?.length
      ? `<div class="def">→ ${term.see_also.map(s => esc(s.label)).join(", ")}</div>` : "";
    const optAttrs = opt ? ` role="option" id="${rid}" aria-selected="false" tabindex="-1" aria-labelledby="${rid}-h"${short ? ` aria-describedby="${rid}-d"` : ""}` : "";
    return `<li class="result"${opt ? ' role="presentation"' : ""}><a href="#/t/${esc(term.id)}"${optAttrs}>
      <div class="head"${opt ? ` id="${rid}-h"` : ""}><span class="en" lang="en">${highlight(term.english[0], q)}</span> ${abbr}
        <span class="arrow" aria-hidden="true">→</span><span class="fi">${fi}</span>
        ${hit.field === "fuzzy" ? `<span class="badge warn">${esc(t("fuzzy"))}</span>` : ""}</div>
      ${syn.length ? `<div class="syn">${esc(t("synonyms"))}: <span lang="en">${syn.map(s => highlight(s, q)).join(", ")}</span></div>` : ""}
      ${short ? `<div class="def" lang="${defLang}"${opt ? ` id="${rid}-d"` : ""}>${highlight(short, q)}</div>` : seeOnly}
    </a></li>`;
  }

  function viewSearch(query) {
    const q = norm(query);
    const hits = search(query);
    input.removeAttribute("aria-activedescendant");
    document.title = `${t("search_title", query.trim())} (${t("results", hits.length)}) – ${DATA.config.title[lang]}`;
    if (!hits.length) {
      announce(t("no_results", query));
      main.innerHTML = `<h1 class="visually-hidden" tabindex="-1">${esc(t("search_results"))}</h1><div class="empty"><p>${esc(t("no_results", query))}</p>
        ${link(forms.new(query.trim()), esc(t("suggest_this", query.trim())))}${elsewhereHtml()}</div>`;
      return;
    }
    const onlyFuzzy = hits.every(h => h.field === "fuzzy");
    const noExact = hits[0].score < 75;
    announce(t("results", hits.length) + (onlyFuzzy ? ". " + t("did_you_mean") + " " + hits[0].term.english[0] + "?" : noExact ? ". " + t("no_exact", query.trim()) : ""));
    const notice = onlyFuzzy
      ? `<p class="notice">${esc(t("did_you_mean"))}: <a href="#/?q=${encodeURIComponent(hits[0].term.english[0])}"><b lang="en">${esc(hits[0].term.english[0])}</b></a>?</p>`
      : noExact ? `<p class="notice">${esc(t("no_exact", query.trim()))} ${link(forms.new(query.trim()), esc(t("suggest_this", query.trim())), "nudge")}</p>` : "";
    main.innerHTML = `<h1 class="visually-hidden" tabindex="-1">${esc(t("search_results"))}</h1>
      ${notice}
      <p class="count">${esc(t("results", hits.length))}</p>
      <ul class="results" id="results" role="listbox" aria-label="${esc(t("search_results"))}">${hits.map(h => resultItem(h, q, true)).join("")}</ul>
      <p class="actions">${link(forms.new(query.trim()), esc(t("suggest_new")), "button secondary")}</p>`;
  }

  const OTHER = "#";
  function letterOf(name) {
    const ch = sortKey(name).charAt(0).toUpperCase();
    if (/\d/.test(ch)) return "0–9";
    if (/[A-ZÅÄÖ]/.test(ch)) return ch;
    const base = fold(ch).toUpperCase();
    return /^[A-Z]$/.test(base) ? base : OTHER;   // Greek letters and symbols go under #
  }

  function lettersFor(by) {
    const set = new Set();
    for (const term of TERMS) {
      const names = by === "fi" ? (term.finnish || []) : [term.english[0]];
      for (const n of names) set.add(letterOf(n));
    }
    return [...set].sort((a, b) => (a === OTHER) - (b === OTHER) || collator.compare(a, b));
  }

  function lettersHtml(by, current) {
    return `<nav class="letters" aria-label="${esc(t("browse_title"))}">${lettersFor(by).map(l =>
      `<a href="#/browse/${encodeURIComponent(l)}?by=${by}" ${l === current ? 'aria-current="page"' : ""}>${esc(l)}</a>`).join("")}</nav>`;
  }

  function viewHome() {
    const missing = TERMS.filter(x => !x.finnish?.length).length;
    const recent = TERMS.filter(x => x.added).sort((a, b) => b.added.localeCompare(a.added)).slice(0, 8);
    const random = TERMS[Math.floor(Math.random() * TERMS.length)];
    main.innerHTML = `
      <section class="hero-band"><div class="hero-inner">
        <h1>${esc(t("hero_title"))}</h1><p>${esc(t("hero"))}</p>
        <p class="audience">${esc(t("audience"))}</p>
        <p class="hero-actions"><a class="button light" href="#/contribute">${esc(t("nav_contribute"))}</a>
          <a class="button ghost" href="#/browse">${esc(t("nav_browse"))}</a></p>
      </div></section>
      <div class="stats">
        <div class="stat"><b>${DATA.count}</b><span>${esc(t("terms"))}</span></div>
        ${DATA.contributors.length ? `<a class="stat" href="#/contributors"><b>${DATA.contributors.length}</b><span>${esc(t("contributors"))}</span></a>` : ""}
        <a class="stat" href="#/missing"><b>${missing}</b><span>${esc(t("needs_translation"))}</span></a>
      </div>
      <div class="grid2">
        <section class="panel"><h2>${esc(t("browse_title"))}</h2>
          <div class="tabs"><a href="#/browse?by=en">${esc(t("by_en"))}</a><a href="#/browse?by=fi">${esc(t("by_fi"))}</a></div>
          ${lettersHtml("en")}</section>
        <section class="panel" id="random"><h2>${esc(t("random"))}</h2>${randomHtml(random)}</section>
      </div>
      ${recent.length ? `<h2>${esc(t("recent"))}</h2><ul class="results">${recent.map(term => resultItem({ term }, "")).join("")}</ul>` : ""}
      <p class="actions">${link(forms.new(), esc(t("suggest_new")))}</p>`;
    const bindAnother = () => main.querySelector("#another")?.addEventListener("click", () => {
      const next = TERMS[Math.floor(Math.random() * TERMS.length)];
      main.querySelector("#random").innerHTML = `<h2>${esc(t("random"))}</h2>` + randomHtml(next);
      announce(`${next.english[0]} → ${(next.finnish || []).join(", ")}`);
      bindAnother();
      main.querySelector("#another")?.focus();
    });
    bindAnother();
  }

  function randomHtml(term) {
    if (!term) return "";
    const def = term.definition || term.definition_en || "";
    return `<p><a href="#/t/${esc(term.id)}"><b>${esc(term.english[0])}</b></a> → ${term.finnish?.length ? esc(term.finnish.join(", ")) : `<span class="badge warn">${esc(t("no_translation"))}</span>`}</p>
      ${def ? `<p class="def" style="color:var(--muted)">${esc(def.length > 200 ? def.slice(0, 197) + "…" : def)}</p>` : ""}
      <button type="button" class="button secondary" id="another" aria-label="${esc(t("another_label"))}">${esc(t("another"))} ${glyph("↻")}</button>`;
  }

  function viewTerm(id) {
    const term = BY_ID.get(id);
    if (!term) { main.innerHTML = `<p>${esc(t("not_found"))}</p><a href="#/">${esc(t("back"))}</a>`; return; }
    document.title = `${term.english[0]} – ${DATA.config.title[lang]}`;
    const row = (key, html) => html ? `<dt>${esc(t("f_" + key))}</dt><dd>${html}</dd>` : "";
    const list = arr => arr?.length ? `<ul class="plain">${arr.map(v => `<li>${esc(v)}</li>`).join("")}</ul>` : "";
    const nudgeLink = (href, label) => `<a class="nudge" href="${esc(href || "#")}" target="_blank" rel="noopener">${glyph("＋ ")}${esc(label)}<span class="visually-hidden"> ${esc(t("for_term") + " " + term.english[0])}</span>${NEWTAB()}</a>`;
    const nudge = (msg, href, label) => `${msg ? `<span class="hint-empty">${esc(msg)}</span>` : ""}${href ? " " + nudgeLink(href, label) : ""}`;
    const addUrl = forms.add(term);
    const addSrc = forms.add(term, lang === "fi" ? "lähde" : "reference");
    const addLink = forms.add(term, lang === "fi" ? "linkki" : "link");
    const addDef = forms.add(term, lang === "fi" ? "määritelmä" : "definition");
    const addFi = forms.add(term, lang === "fi" ? "suomennos" : "translation");
    const fi = term.finnish?.length
      ? `<ul class="plain big">${term.finnish.map((v, i) => `<li lang="fi">${esc(v)}${i === 0 && term.finnish.length > 1 ? ` <small class="pref" lang="${lang}">(${esc(t("suggested"))})</small>` : ""}</li>`).join("")}</ul>`
      : `<span class="badge warn">${esc(t("no_translation"))}</span> ${link(addFi, esc(t("help_translate")), "")}`;
    const sources = term.sources?.length
      ? `<ul class="plain refs">${term.sources.map(s => `<li>${linkify(s)}</li>`).join("")}</ul>
         ${nudgeLink(addSrc, t("add_source"))}`
      : nudge(t("none_yet_sources"), addSrc, t("add_source"));
    // Links work in both directions: what this term lists, and what other terms list about it.
    const forward = term.see_also || [];
    const known = new Set(forward.map(s => s.id));
    const reverse = TERMS.filter(x => x.id !== term.id && !known.has(x.id) && x.see_also?.some(s => s.id === term.id))
      .map(x => ({ id: x.id, label: x.english[0] }));
    const related = [...forward, ...reverse].sort((a, b) => cmp(a.label, b.label));
    const see = related.length
      ? `<ul class="inline">${related.map(s => `<li><a href="#/t/${esc(s.id)}">${esc(s.label)}</a></li>`).join("")}</ul>
         ${nudgeLink(addLink, t("add_link"))}`
      : nudge(t("none_yet_see"), addLink, t("add_link"));
    const translateUrl = term.definition
      ? `https://translate.google.com/?sl=fi&tl=en&op=translate&text=${encodeURIComponent(term.definition)}` : "";
    const defFi = term.definition
      ? `<span lang="fi">${esc(term.definition)}</span>${lang === "en" ? ` <a class="nudge" href="${esc(translateUrl)}" target="_blank" rel="noopener">${esc(t("translate").replace(" ↗", ""))}${glyph(" ↗")}${NEWTAB(true)}</a>` : ""}`
      : nudge(t("none_yet_def"), addDef, t("add_def"));
    const defEn = term.definition_en
      ? `<span lang="en">${esc(term.definition_en)}</span>`
      : (lang === "en" ? nudge("", addDef, t("add_def_en")) : "");
    const missingBits = [];
    if (!term.definition) missingBits.push(nudgeLink(addDef, t("add_def")));
    else if (lang === "en" && !term.definition_en) missingBits.push(nudgeLink(addDef, t("add_def_en")));
    if (!related.length) missingBits.push(nudgeLink(addLink, t("add_link")));
    if (!term.sources?.length) missingBits.push(nudgeLink(addSrc, t("add_source")));
    const improveLine = missingBits.length ? `<p class="improve"><b>${esc(t("improve"))}:</b> ${missingBits.join(" · ")}</p>` : "";
    const people = (term.contributors || []).map(c => c.github
      ? `<a href="https://github.com/${esc(c.github)}" target="_blank" rel="noopener">${esc(c.name || "@" + c.github)}</a>`
      : esc(c.name));
    const credit = people.length ? people.join(", ") : esc(DATA.config.legacy_credit[lang]);
    const permalink = DATA.config.site_url ? `${DATA.config.site_url}t/${term.id}.html` : location.href;
    const cite = t("cite_text", term.english[0], permalink, new Date().toLocaleDateString(lang === "fi" ? "fi-FI" : "en-GB", { dateStyle: "long" }));
    const now = new Date();
    const bibtex = `@misc{finbiodic-${term.id},\n  title        = {${term.english[0]}},\n  author       = {${DATA.config.maintainer.en || DATA.config.maintainer[lang]}},\n  howpublished = {Bioinformatiikan sanakirja / Finnish Bioinformatics Dictionary},\n  year         = {${now.getFullYear()}},\n  url          = {${permalink}},\n  note         = {Accessed ${now.toISOString().slice(0, 10)}}\n}`;
    main.innerHTML = `
      <a class="back" href="#/">${glyph("← ")}${esc(t("back").replace("← ", ""))}</a>
      <article class="term-card">
        <h1 lang="en">${esc(term.english[0])}</h1>
        ${term.english.length > 1 ? `<p class="synonyms" lang="en">${esc(t("synonyms"))}: ${term.english.slice(1).map(esc).join(", ")}</p>` : ""}
        <dl class="fields">
          ${row("finnish", fi)}
          ${row("abbrev", list(term.abbrev))}
          ${row("definition", term.definition ? defFi : "")}
          ${row("definition_en", term.definition_en ? defEn : "")}
          ${row("note", term.note ? `<span lang="fi" class="note-text">${linkify(term.note)}</span>` : "")}
          ${row("see_also", related.length ? see : "")}
          ${row("sources", term.sources?.length ? sources : "")}
        </dl>
        ${improveLine}
        <p class="credits">${esc(t("f_contributors"))}: ${credit}${term.added ? ` · ${esc(t("f_added"))} ${esc(term.added)}` : ""}</p>
        <p class="actions">
          ${link(addUrl, glyph("＋ ") + esc(t("add_info")), "button", `${t("for_term")} ${term.english[0]}`)}
          ${link(forms.edit(term), glyph("✏️ ") + esc(t("suggest_edit")), "button secondary", `${t("for_term")} ${term.english[0]}`)}
          ${link(forms.remove(term), esc(t("suggest_remove")), "button secondary", `${t("for_term")} ${term.english[0]}`)}
          <button type="button" class="button secondary" id="copy">${glyph("🔗 ")}${esc(t("copy_link"))}</button>
          ${navigator.share ? `<button type="button" class="button secondary" id="share">${esc(t("share"))}</button>` : ""}
        </p>
        <p class="attrib">${esc(t("attrib", DATA.config.title[lang], DATA.config.maintainer[lang], DATA.config.license))}</p>
        <p class="next-note">${esc(t("next_note"))}${DATA.config.contact_email
          ? ` <a href="mailto:${esc(DATA.config.contact_email)}?subject=${encodeURIComponent(t("mail_subject") + term.english[0])}">${esc(t("mail_fix"))}</a>` : ""}</p>
        <details class="cite"><summary>${esc(t("cite"))}</summary><p>${esc(cite)}</p>
          <p><strong>BibTeX</strong></p><pre class="bibtex" tabindex="0">${esc(bibtex)}</pre>
          <button type="button" class="button secondary" id="copybib">${esc(t("copy_bibtex"))}</button></details>
      </article>`;
    $("#copybib")?.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(bibtex); announce(t("bib_copied")); } catch (e) { /* ignore */ }
    });
    $("#copy").addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(permalink); announce(t("copied")); $("#copy").innerHTML = glyph("✓ ") + esc(t("copied")); }
      catch { prompt(t("copy_link"), permalink); }
    });
    main.setAttribute("data-print-url", `${permalink} · ${new Date().toLocaleDateString(lang === "fi" ? "fi-FI" : "en-GB", { dateStyle: "long" })}`);
    $("#share")?.addEventListener("click", () => navigator.share({ title: term.english[0], url: permalink }).catch(() => {}));
    main.querySelector(".back").addEventListener("click", e => {
      if (history.length > 1 && document.referrer.startsWith(location.origin)) { e.preventDefault(); history.back(); }
    });
    if (!document.referrer.startsWith(location.origin) && history.length <= 1) main.querySelector(".back").setAttribute("aria-label", t("back").replace("← ", ""));
  }

  function viewBrowse(letter, by) {
    by = by === "fi" ? "fi" : "en";
    const letters = lettersFor(by);
    letter = letter || letters[0];
    const rows = [];
    for (const term of TERMS) {
      const names = by === "fi" ? (term.finnish || []) : [term.english[0]];
      for (const n of names) if (letterOf(n) === letter) rows.push({ name: n, term });
    }
    rows.sort((a, b) => cmp(a.name, b.name));
    main.innerHTML = `<h1>${esc(t("browse_title"))}</h1>
      <div class="tabs"><a href="#/browse?by=en" ${by === "en" ? 'aria-current="page"' : ""}>${esc(t("by_en"))}</a><a href="#/browse?by=fi" ${by === "fi" ? 'aria-current="page"' : ""}>${esc(t("by_fi"))}</a></div>
      ${lettersHtml(by, letter)}
      <h2>${esc(letter)} <small class="count">(${rows.length})</small></h2>
      <ul class="browse-list">${rows.map(({ name, term }) => `<li><a href="#/t/${esc(term.id)}">${esc(name)}</a>
        <span class="sub">— ${esc(by === "fi" ? term.english[0] : (term.finnish || []).join(", ") || "…")}</span></li>`).join("")}</ul>`;
  }

  function viewMissing() {
    const rows = TERMS.filter(x => !x.finnish?.length);
    main.innerHTML = `<h1>${esc(t("missing_title"))}</h1><p>${esc(t("missing_intro"))}</p>
      <ul class="results">${rows.map(term => resultItem({ term }, "")).join("")}</ul>`;
  }

  function viewContributors() {
    const people = DATA.contributors;
    const legacy = TERMS.filter(x => !x.contributors?.length).length;
    main.innerHTML = `<h1>${esc(t("contributors_title"))}</h1><p>${esc(t("contributors_intro"))}</p>
      <ul class="people">
        ${people.map(p => `<li>${p.github
          ? `<img src="https://github.com/${esc(p.github)}.png?size=80" alt="" loading="lazy" width="40" height="40">`
          : `<span class="avatar">${esc((p.name || "?").charAt(0))}</span>`}
          <div>${p.github ? `<a href="https://github.com/${esc(p.github)}" target="_blank" rel="noopener"><bdi>${esc(p.name || "@" + p.github)}</bdi></a>` : `<bdi>${esc(p.name)}</bdi>`}
          <small>${esc(t("n_terms", p.terms))}</small></div></li>`).join("")}
        ${legacy ? `<li><span class="avatar">★</span><div>${esc(DATA.config.legacy_credit[lang])}<small>${esc(t("legacy_note"))} · ${esc(t("n_terms", legacy))}</small></div></li>` : ""}
      </ul>`;
  }

  function wirePicker() {
    const input = $("#pick"), out = $("#pick-results");
    if (!input || !out) return;
    input.addEventListener("input", () => {
      const q = input.value.trim();
      if (!q) { out.innerHTML = ""; return; }
      const hits = search(q).sort((a, b) => b.score - a.score).slice(0, 6);
      out.innerHTML = hits.length ? hits.map(({ term }) => {
        const fi = (term.finnish || []).join(", ");
        const name = esc(term.english[0]) + (fi ? ` <span class="hint-empty">· ${esc(fi)}</span>` : "");
        const sfx = `${t("for_term")} ${term.english[0]}`;
        return `<li><span class="pick-name">${name}</span> ${link(forms.edit(term), esc(t("pick_edit")), "button secondary", sfx)}
          ${link(forms.add(term), esc(t("pick_add")), "button secondary", sfx)} ${link(forms.remove(term), esc(t("pick_remove")), "button secondary", sfx)}</li>`;
      }).join("") : `<li class="hint-empty">${esc(t("pick_none"))}</li>`;
    });
  }

  function viewContribute() {
    const repo = DATA.config.repository;
    const card = (href, title, desc, primary = false) => href
      ? `<a class="card${primary ? " primary" : ""}" href="${esc(href)}" target="_blank" rel="noopener"><b>${glyph(esc(title.split(" ")[0]) + " ")}${esc(title.split(" ").slice(1).join(" "))}${NEWTAB()}</b><span>${esc(desc)}</span></a>`
      : `<div class="card"><b>${esc(title)}</b><span>${esc(desc)}</span></div>`;
    const form = name => repo ? `https://github.com/${repo}/issues/new?template=${name}` : null;
    main.innerHTML = `<h1>${esc(t("contribute_title"))}</h1><p>${esc(t("contribute_intro"))}</p>
      ${repo ? "" : `<p class="note">${esc(t("no_repo"))}</p>`}
      <div class="cards">
        ${card(forms.new(), "➕ " + t("c_new"), t("c_new_d"), true)}
        ${card(form("2-add-to-term.yml"), "🔗 " + t("c_add"), t("c_add_d"))}
        ${card(form("3-edit-term.yml"), "✏️ " + t("c_edit"), t("c_edit_d"))}
        ${card(form("4-remove-term.yml"), "🗑️ " + t("c_remove"), t("c_remove_d"))}
        ${card(forms.bulk(), "📦 " + t("c_bulk"), t("c_bulk_d"))}
      </div>
      <section class="picker" aria-labelledby="pick-h">
        <h2 id="pick-h">${esc(t("pick_title"))}</h2>
        <p class="hint-empty">${esc(t("pick_hint"))}</p>
        <label for="pick" class="visually-hidden">${esc(t("pick_label"))}</label>
        <input id="pick" type="search" autocomplete="off" spellcheck="false" placeholder="${esc(t("pick_label"))}…" maxlength="200">
        <ul id="pick-results" class="plain picks" aria-live="polite"></ul>
      </section>
      <p class="note" role="note">${esc(t("privacy"))}</p>
      <p class="note" role="note">${esc(t("own_words"))}</p>
      <h2>${esc(t("how_title"))}</h2>
      <ol class="steps">${t("how").map(s => `<li>${esc(s)}</li>`).join("")}</ol>
      <h2>${esc(t("guide_title"))}</h2>
      <dl class="guide">${t("guide").map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>
      <h2>${esc(t("no_github"))}</h2>
      <p>${esc(t("no_github_text"))} <a href="https://github.com/signup" target="_blank" rel="noopener">github.com/signup</a>.
        <br>${DATA.config.contact_email
          ? `${esc(t("contact_text"))} <a href="mailto:${esc(DATA.config.contact_email)}">${esc(DATA.config.contact_email)}</a>`
          : `${esc(t("contact_society"))} <a href="${esc(DATA.config.maintainer_url)}" target="_blank" rel="noopener">${esc(shortUrl(DATA.config.maintainer_url))}</a>`}</p>
      <h2>${esc(t("bulk_title"))}</h2><p>${esc(t("bulk_text"))}</p>
      <p class="actions"><a class="button secondary" href="downloads/dictionary.csv" download>dictionary.csv</a>
        <a class="button secondary" href="downloads/bulk-template.csv" download>bulk-template.csv</a></p>`;
  }

  function viewPrivacy() { viewInfoPage("privacy_title", "privacy_page"); }

  function viewInfoPage(titleKey, bodyKey) {
    const cfg = DATA.config;
    document.title = `${t(titleKey)} – ${cfg.title[lang]}`;
    main.innerHTML = `<h1>${esc(t(titleKey))}</h1>
      ${t(bodyKey).map(([h, body]) => `<h2>${esc(h)}</h2><p>${esc(body)}</p>`).join("")}
      <p>${esc(t("privacy_contact"))} ${cfg.contact_email ? `<a href="mailto:${esc(cfg.contact_email)}">${esc(cfg.contact_email)}</a>`
        : `<a href="${esc(cfg.maintainer_url)}" target="_blank" rel="noopener">${esc(shortUrl(cfg.maintainer_url))}${NEWTAB(true)}</a>`}</p>`;
  }

  function viewAbout() {
    const cfg = DATA.config;
    const updated = new Date(DATA.generated).toLocaleDateString(lang === "fi" ? "fi-FI" : "en-GB", { dateStyle: "long" });
    const dl = (f, big) => `<li><a class="button secondary" href="downloads/${f}" download>${esc(f)}</a> <span class="hint-empty">${esc(t("dl_desc")[f] || "")}</span></li>`;
    main.innerHTML = `<h1>${esc(t("about_title"))}</h1><p>${esc(t("about_text"))}</p>
      <p>${esc(t("coverage", DATA.count, TERMS.filter(x => !x.finnish?.length).length))}</p>
      ${elsewhereHtml()}
      <h2>${esc(t("who_title"))}</h2><p>${esc(t("who_text", cfg.maintainer[lang], shortUrl(cfg.maintainer_url))).replace(`(${esc(shortUrl(cfg.maintainer_url))})`, `(<a href="${esc(cfg.maintainer_url)}" target="_blank" rel="noopener">${esc(shortUrl(cfg.maintainer_url))}${NEWTAB(true)}</a>)`)}
        ${cfg.contact_email ? `<a href="mailto:${esc(cfg.contact_email)}">${esc(cfg.contact_email)}</a>` : ""}</p>
      <h2>${esc(t("downloads"))}</h2><p>${esc(t("downloads_text"))}</p>
      <ul class="plain dl">${["dictionary.csv", "dictionary.json", "dictionary.yaml", "bulk-template.csv"].map(dl).join("")}</ul>
      <h2>${esc(t("license_title"))}</h2>
      <p>${esc(t("license_text"))} <a href="${esc(cfg.license_url)}" target="_blank" rel="noopener">${esc(cfg.license)}</a>.</p>
      ${cfg.repository ? `<p><a href="https://github.com/${esc(cfg.repository)}" target="_blank" rel="noopener">${esc(t("source_code"))}</a></p>` : ""}
      <p class="count">${esc(t("updated"))}: ${esc(updated)} · ${DATA.count} ${esc(t("terms"))}</p>`;
  }

  // ------------------------------------------------------------------ router
  function parseHash() {
    let raw = location.hash.replace(/^#/, "") || "/";
    if (raw === "main") raw = "/";
    const [path, query = ""] = raw.split("?");
    const safe = x => { try { return decodeURIComponent(x); } catch { return x; } };
    return { parts: path.split("/").filter(Boolean).map(safe), params: new URLSearchParams(query) };
  }

  function render() {
    if (!DATA) return;
    const { parts, params } = parseHash();
    document.title = `${DATA.config.title[lang]}`;
    main.removeAttribute("data-print-url");
    const q = params.get("q") || "";
    if (document.activeElement !== input) input.value = q;
    document.querySelectorAll(".main-nav a").forEach(a => {
      a.toggleAttribute("aria-current", a.getAttribute("href") === `#/${parts[0] || ""}`);
      if (a.hasAttribute("aria-current")) a.setAttribute("aria-current", "page");
    });
    const [route, arg] = parts;
    const TITLES = { browse: "browse_title", missing: "missing_title", contributors: "contributors_title",
                     contribute: "contribute_title", about: "about_title" };
    if (TITLES[route]) document.title = `${t(TITLES[route])} – ${DATA.config.title[lang]}`;
    if (!route && q) viewSearch(q);
    else if (route === "t") viewTerm(arg);
    else if (route === "browse") viewBrowse(arg, params.get("by"));
    else if (route === "missing") viewMissing();
    else if (route === "contributors") viewContributors();
    else if (route === "contribute") { viewContribute(); wirePicker(); }
    else if (route === "about") viewAbout();
    else if (route === "privacy") viewPrivacy();
    else if (route === "accessibility") viewInfoPage("a11y_title", "a11y_page");
    else viewHome();
  }

  function applyLanguage() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
    document.querySelector(".main-nav")?.setAttribute("aria-label", t("nav_label"));
    document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
    if (DATA) {
      $("#site-title").textContent = DATA.config.title[lang];
      const cfg = DATA.config;
      const maint = cfg.maintainer_url
        ? `<a href="${esc(cfg.maintainer_url)}">${esc(cfg.maintainer[lang])}</a>` : esc(cfg.maintainer[lang]);
      $("#footer").innerHTML = `<p>${esc(cfg.tagline[lang])}</p>
        <p>${esc(t("maintained_by"))}: ${maint} · <a href="${esc(cfg.license_url)}">${esc(cfg.license)}</a>
        ${cfg.repository ? ` · <a href="https://github.com/${esc(cfg.repository)}">GitHub</a>` : ""}
        · <a href="#/contributors">${esc(t("contributors_title"))}</a> · <a href="#/privacy">${esc(t("privacy_title"))}</a> · <a href="#/accessibility">${esc(t("a11y_title"))}</a></p>`;
    }
  }

  document.querySelectorAll("[data-lang]").forEach(b => b.addEventListener("click", () => {
    lang = b.dataset.lang;
    try { localStorage.setItem(LANG_KEY, lang); } catch { /* storage unavailable */ }
    applyLanguage();
    render();
    announce(t("lang_set"));
  }));

  let timer = null;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const q = input.value;
      const target = q.trim() ? `#/?q=${encodeURIComponent(q)}` : "#/";
      if (location.hash !== target) history.replaceState(null, "", target);
      render();
    }, 90);
  });
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-expanded", "false");
  input.setAttribute("aria-keyshortcuts", "/");
  new MutationObserver(() => {
    const open = !!main.querySelector("#results");
    input.setAttribute("aria-expanded", String(open));
    if (open) input.setAttribute("aria-controls", "results"); else { input.removeAttribute("aria-controls"); input.removeAttribute("aria-activedescendant"); }
  }).observe(main, { childList: true });
  input.addEventListener("keydown", e => {
    const items = [...main.querySelectorAll("#results .result a")];
    const active = main.querySelector("#results .result.active");
    let i = items.findIndex(a => a.parentElement === active);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!items.length) return;
      i = e.key === "ArrowDown" ? Math.min(items.length - 1, i + 1) : Math.max(0, i - 1);
      active?.classList.remove("active");
      active?.querySelector("a")?.setAttribute("aria-selected", "false");
      const a = items[i], li = a.parentElement;
      li.classList.add("active");
      a.setAttribute("aria-selected", "true");
      if (a.id) input.setAttribute("aria-activedescendant", a.id);
      a.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      const target = items[Math.max(0, i)];
      if (target) { history.pushState(null, "", `#/?q=${encodeURIComponent(input.value)}`); location.hash = target.getAttribute("href"); input.blur(); }
    } else if (e.key === "Escape" && (input.value || parseHash().params.get("q"))) {
      input.value = ""; input.removeAttribute("aria-activedescendant");
      history.replaceState(null, "", "#/"); render(); announce(t("search_cleared"));
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key === "/" && document.activeElement !== input && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) {
      e.preventDefault(); input.focus(); input.select();
    }
  });
  window.addEventListener("hashchange", () => {
    render();
    if (!parseHash().params.get("q")) {
      window.scrollTo(0, 0);
      const h1 = main.querySelector("h1");
      if (h1) { h1.setAttribute("tabindex", "-1"); h1.focus({ preventScroll: true }); } else main.focus({ preventScroll: true });
    }
  });
  document.querySelector(".search")?.addEventListener("submit", e => e.preventDefault());   // no inline handler: strict CSP
  document.querySelector(".skip")?.addEventListener("click", e => { e.preventDefault(); main.focus(); });

  if ("serviceWorker" in navigator && /^https?:$/.test(location.protocol)) {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => { /* offline support is optional */ }));
  }
  applyLanguage();
  fetch("downloads/dictionary.json")
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(data => {
      DATA = data;
      TERMS = data.terms;
      BY_ID = new Map(TERMS.map(x => [x.id, x]));
      buildIndex();
      applyLanguage();
      render();
    })
    .catch(err => { main.innerHTML = `<p class="note">${esc(t("load_error"))} (${esc(err.message)})</p>`; });
})();
