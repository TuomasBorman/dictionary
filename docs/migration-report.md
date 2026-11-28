# Migration report

Automatic migration of `legacy/dictionary.recfile` to `terms/*.yaml`.
Items below were fixed automatically or need a human look.

- `agglomerative hierarchical clustering`: definition “kokoava hierarkkinen klusterointi” looks like a Finnish translation
- `alignment`: merged Finnish terms split at a parenthesis → “rinnastus (kohdistus, linjaus)”
- `amplification`: split Finnish value at ';' → “vahvistus”; “suurennus”; “erityisesti PCR:n yhteydessä myös monistaminen”
- `backbone`: merged Finnish terms split at a parenthesis → “pääketju (selkäranka, ranka)”
- `double-stranded DNA`: merged Finnish terms split at a parenthesis → “kaksijuosteinen (-nauhainen, -säikeinen) DNA”
- `double-stranded RNA`: merged Finnish terms split at a parenthesis → “kaksijuosteinen (-nauhainen, -säikeinen) RNA”
- `double-stranded`: merged Finnish terms split at a parenthesis → “kaksijuosteinen (-nauhainen, -säikeinen)”
- `genetic map`: legacy id was “genetic map, linkage map” (not used any more)
- `minus-strand`: merged Finnish terms split at a parenthesis → “miinus-juosteinen (-nauhainen, säikeinen)”
- `splicing`: merged Finnish terms split at a parenthesis → “silmukoituminen (pujonta, liittäminen)”
- `Transport Control Protocol/Internet Protocol`: legacy id was “Transport Control Protocol/Internet Protoco” (not used any more)
- `Z-score`: abbreviation is identical to the English term

Migrated 515 entries; 53 have no Finnish translation yet.
