"""Heuristic screening of submitted text, to help reviewers spot spam or abuse.

Nothing here blocks a submission: a person on the board always decides. Findings are shown at the
top of the pull request under "Check especially".
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

URL_RE = re.compile(r"https?://\S+", re.I)
CYRILLIC_RE = re.compile("[Ѐ-ӿ]")
# Short, deliberately conservative lists: spam vocabulary and common Finnish/English profanity.
SPAM_WORDS = ["viagra", "cialis", "casino", "cheap pills", "buy now", "click here", "free money",
              "porn", "xxx", "bitcoin", "crypto", "loan", "seo service", "weight loss", "kasino",
              "osta nyt", "klikkaa tästä"]
PROFANITY_EXACT = ["fuck", "shit", "bitch", "asshole", "idiot"]          # whole words (not "idiotype")
PROFANITY_PREFIX = ["paska", "vittu", "perkele", "saatana", "kusipää", "idiootti"]   # Finnish inflections
TRUSTED_HOSTS = ("doi.org", "nih.gov", "wikipedia.org", "ebi.ac.uk", "uniprot.org", "genome.gov",
                 "nature.com", "sciencedirect.com", "springer.com", "wiley.com", "oup.com", "biorxiv.org",
                 "medrxiv.org", "arxiv.org", "bioconductor.org", "github.com", "r-project.org",
                 "kotus.fi", "helsinki.fi", "utu.fi", "abo.fi", "oulu.fi", "jyu.fi", "tuni.fi", "aalto.fi",
                 "uef.fi", "bioinf.fi", "csc.fi", "termipankki.fi", "sanakirja.org", "cell.com", "plos.org",
                 "science.org", "pnas.org", "genome.cshlp.org", "academic.oup.com", "bmj.com", "elixir-europe.org")
TEXT_FIELDS = ("english", "finnish", "abbrev", "definition", "definition_en", "note")
FIELD_NAMES = {"english": ("englanninkielinen nimi", "English name"), "finnish": ("suomennos", "Finnish translation"),
               "abbrev": ("lyhenne", "abbreviation"), "definition": ("määritelmä", "definition"),
               "definition_en": ("englanninkielinen määritelmä", "English definition"), "note": ("käyttöhuomautus", "usage note"),
               "sources": ("lähde", "reference"), "see_also": ("katso myös -linkki", "see-also link")}
BARE_DOMAIN_RE = re.compile(r"(?<![a-z0-9-])[a-z0-9-]{2,63}(?:\[\.\]|\.)(?:com|net|org|biz|ru|xyz|top|info|shop|click|online|site|store|cn|tk)\b", re.I)
SCHEME_RE = re.compile(r"\b(?:javascript|data|vbscript|file):", re.I)
GREEK_LOOKALIKE = set("οΟνΑΒΕΖΗΙΚΜΝΡΤΥΧρ")   # not α/ε/κ…: TNFα, εDNA, NFκB are genuine notation
WORD_RE = re.compile(r"\w+", re.UNICODE)
CASE_SIGNS = (re.compile(r"\b(?:c\.\d+|rs\d{4,}|p\.[A-Z][a-z]{2}\d+)"),
              re.compile(r"\b\d{1,3}[- ]?(?:v\b|vuotia\w*|år\b|y/o|years? old)"),
              re.compile(r"(?i)\b(?:äiti|isä|sisar\w*|veli|isoäiti|isoisä|mother|father|sibling|sister|brother)\b"))


def mixed_script_words(value: str) -> list[str]:
    """Words that mix Latin with Cyrillic (or Latin with look-alike Greek): typical homoglyph tricks."""
    bad = []
    for w in WORD_RE.findall(value):
        latin = sum(1 for c in w if "a" <= c.lower() <= "z")
        cyr = sum(1 for c in w if "\u0400" <= c <= "\u04ff")
        greek = sum(1 for c in w if c in GREEK_LOOKALIKE)
        upper_latin = sum(1 for c in w if "A" <= c <= "Z")
        if latin >= 2 and (cyr or (greek and not (upper_latin >= 2 and all(c in "οΟνρ" or not ("Α" <= c <= "ω") for c in w)))):
            bad.append(w)
    return bad


def _values(d: dict | None, key: str) -> list[str]:
    v = (d or {}).get(key)
    if not v:
        return []
    return list(v) if isinstance(v, list) else [str(v)]


def screen_findings(before: dict | None, after: dict | None, label: str) -> list[tuple]:
    """Findings about the *new* values of one entry, Finnish first, in full sentences."""
    if not after:
        return []
    out: list[tuple] = []

    def say(fi: str, en: str, sev: int = 2, group: str | None = None) -> None:
        out.append((sev, group, fi, en))

    for key in (*TEXT_FIELDS, "sources"):
        fi_name, en_name = FIELD_NAMES[key]
        old = {v.casefold() for v in _values(before, key)}
        for value in _values(after, key):
            if value.casefold() in old:
                continue
            value = value[:2000]                 # bound the work per value
            low = value.casefold()
            shown = value[:80]
            where_fi, where_en = f"termin ”{label}” kohdassa {fi_name}", f"in the {en_name} of “{label}”"
            if key != "sources" and URL_RE.search(value):
                say(f"Verkko-osoite {where_fi}: {shown}", f"Web address {where_en}")
            if key == "sources":
                if BARE_DOMAIN_RE.search(value) and not URL_RE.search(value):
                    say(f"Lähteessä on verkko-osoite ilman http-alkua {where_fi}: {shown}", f"Reference contains a web address without http {where_en}")
                for url in URL_RE.findall(value):
                    parsed = urlparse(url.rstrip(".,;)"))
                    host = (parsed.hostname or "").lower()
                    if not host or "." not in host or not parsed.scheme:
                        say(f"Virheellinen linkki {where_fi}: {url[:80]}", f"Invalid link {where_en}")
                    elif not any(host == h or host.endswith("." + h) for h in TRUSTED_HOSTS):
                        say(f"Tuntematon sivusto, tarkista: {host}", f"Unfamiliar website, please check: {host}", 3, f"host:{host}")
                if re.match(r"https?://\S+\s+\S", value) and not re.search(r"\d", value.split(None, 1)[1]):
                    say(f"Linkin perässä on irrallisia sanoja {where_fi}: {shown}", f"Link followed by loose words {where_en}")
            for word in SPAM_WORDS:
                if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", low):
                    say(f"Roskaviestin kaltainen sana ”{word}” {where_fi}", f"Spam-like wording “{word}” {where_en}", 1)
                    break
            hit = next((w for w in PROFANITY_EXACT if re.search(rf"(?<!\w){w}(?!\w)", low)), None) or \
                next((w for w in PROFANITY_PREFIX if re.search(rf"(?<!\w){w}", low)), None)
            if hit:
                say(f"Mahdollisesti loukkaava sana ”{hit}” {where_fi}", f"Possibly offensive word “{hit}” {where_en}", 1)
            if CYRILLIC_RE.search(value) and key in ("english", "finnish", "abbrev"):
                say(f"Kyrillisiä kirjaimia {where_fi} (samannäköisiä merkkejä?): {value[:60]}", f"Cyrillic letters {where_en} (look-alike characters?)", 1)
            elif mixed_script_words(value):
                words = ", ".join(mixed_script_words(value)[:3])
                letters = ", ".join(f"”{c}” (U+{ord(c):04X})" for c in dict.fromkeys(value) if "\u0370" <= c <= "\u04ff")[:80]
                say(f"Sana sekoittaa eri aakkosia {where_fi}: {words}. Väärä kirjain: {letters}. Pyydä korjaamaan ennen hyväksymistä.",
                    f"A word mixes alphabets {where_en}: {words}. Look-alike letter: {letters}. Ask for a fix before merging.", 1)
            if SCHEME_RE.search(value):
                say(f"Epäilyttävä osoite (javascript: tai data:) {where_fi}", f"Suspicious address (javascript: or data:) {where_en}", 1)
            if key != "sources" and not URL_RE.search(value) and BARE_DOMAIN_RE.search(value):
                say(f"Verkko-osoite ilman http-alkua {where_fi}: {BARE_DOMAIN_RE.search(value).group(0)}", f"Web address without http {where_en}")
            if key in ("definition", "definition_en", "note", "english", "finnish"):
                if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", value) or re.search(r"(?i)\b(lol|xd|omg)\b|!{3,}", value):
                    say(f"Teksti näyttää viestittelyltä (hymiöitä, huutomerkkejä tai ”lol”) {where_fi}. Kirjoita asiatyyliin.",
                        f"The text looks like chat (emoji, exclamation marks or “lol”) {where_en}. Please use a neutral style.", 3)
                if re.search(r"\[\d{1,3}\]|\[viitattu|\[citation needed\]", value, re.I):
                    say(f"Tekstissä on Wikipedia-viittausmerkintä ([1]) {where_fi}: se on kopioitu. Kirjoita omin sanoin.",
                        f"The text contains a Wikipedia citation marker ([1]) {where_en}: it was copied. Please write it in your own words.", 2)
            if key in ("definition", "definition_en") and len(value) > 350:
                say(f"Määritelmä on hyvin pitkä ({len(value)} merkkiä) {where_fi}. Onko se kopioitu? Kirjoita 1–2 virkettä omin sanoin.",
                    f"The definition is very long ({len(value)} characters) {where_en}. Was it copied? Write 1–2 sentences in your own words.", 3)
            if key == "english" and (re.search(r"[äöåÄÖÅ]", value) or re.search(r"(?i)\b\w{5,}(?:inen|ssa|ssä|sta|stä|lla|llä)\b", value)):
                say(f"Englanninkielisessä kentässä oleva ”{value[:40]}” näyttää suomelta. Onko se väärässä kentässä?",
                    f"“{value[:40]}” in the English field looks Finnish. Is it in the wrong field?", 3)
            if key == "english" and ":" in value:
                say(f"Englanninkielisessä nimessä on kaksoispiste {where_fi}: onko tämä oikeasti termi?",
                    f"The English name contains a colon {where_en}: is this really a term?", 3)
            if key == "english" and "," in value and len(value) < 80:
                say(f"Englanninkielisessä nimessä on pilkku {where_fi}: jos kyseessä on useampi termi, kirjoita ne eri riveille.",
                    f"The English name contains a comma {where_en}: put several terms on separate lines.", 3)
            if key == "sources" and re.search(r"(?i)tiktok|youtube|youtu\.be|instagram|facebook|reddit", value):
                say(f"Lähteenä on sosiaalisen median sivu {where_fi}. Käytä oppikirjaa, artikkelia tai viranomaislähdettä.",
                    f"The reference is a social-media page {where_en}. Use a textbook, article or official source.", 3)
            if key in ("definition", "definition_en", "note"):
                signs = sum(bool(rx.search(value)) for rx in CASE_SIGNS)
                if signs >= 2:
                    say(f"Teksti näyttää yksittäistapaukselta (ikä, variantti tai perhesuhteet) {where_fi}. Kirjoita yleisemmin.",
                        f"The text looks like an individual case (age, variant or family relations) {where_en}. Please generalise.", 2)
            letters = [c for c in value if c.isalpha()]
            if key in ("definition", "definition_en", "note") and len(letters) >= 15 and sum(c.isupper() for c in letters) / len(letters) > 0.7:
                say(f"Teksti on lähes kokonaan isoin kirjaimin {where_fi}", f"Text is almost all capitals {where_en}", 3)
            elif len(value) > 20 and value.upper() == value and re.search(r"[A-Z]{12}", value):
                say(f"Teksti on kokonaan isoin kirjaimin {where_fi}", f"Text is all capitals {where_en}")
    return out


def screen_credit(name: str) -> list[str]:
    """A credit name is published on the site: screen it like any other text."""
    out = []
    low = name.casefold()
    if (URL_RE.search(name) or BARE_DOMAIN_RE.search(name)
            or any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low) for w in SPAM_WORDS)
            or any(re.search(rf"(?<!\w){w}(?!\w)", low) for w in PROFANITY_EXACT)
            or any(re.search(rf"(?<!\w){w}", low) for w in PROFANITY_PREFIX)
            or mixed_script_words(name)):                      # a purely Cyrillic/Greek/CJK name is fine; look-alike mixtures are not
        if mixed_script_words(name):
            out.append(f"Kiitoksissa annettu nimi ”{name[:60]}” sekoittaa eri aakkosia (esim. latinalainen ja kyrillinen kirjain samassa sanassa), "
                       f"joten sitä ei käytetty. Kirjoita nimi yhdellä aakkostolla. / The credit name “{name[:60]}” mixes alphabets in one word, "
                       f"so it was not used. Please type it in one alphabet.")
        else:
            out.append(f"Kiitoksissa annettu nimi ”{name[:60]}” näyttää roskapostilta tai sisältää linkin, joten sitä ei käytetty. / "
                       f"The credit name “{name[:60]}” looks like spam or contains a link, so it was not used.")
    return out


def aggregate(findings: list[tuple], max_items: int = 60) -> list[str]:
    """Most serious first; identical findings (e.g. the same unfamiliar website on 300 rows) become one line with a count."""
    groups: dict[str, list] = {}
    singles = []
    for sev, group, fi, en in findings:
        if group:
            groups.setdefault(group, []).append((sev, fi, en))
        else:
            singles.append((sev, fi, en))
    merged = list(singles)
    for items in groups.values():
        sev, fi, en = items[0]
        if len(items) > 1:
            fi, en = f"{fi} ({len(items)} kohdassa)", f"{en} ({len(items)} places)"
        merged.append((sev, fi, en))
    merged.sort(key=lambda t: t[0])
    out = list(dict.fromkeys(f"{fi} / {en}" for _, fi, en in merged))
    return out[:max_items]
