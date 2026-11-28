# Legacy data

`dictionary.recfile` is the dictionary as it was before moving to GitHub, in GNU recfile
format. It was converted to `terms/*.yaml` with `scripts/finbiodic/migrate.py`; see
[`docs/migration-report.md`](../docs/migration-report.md) for what was fixed automatically and what
needs a human look.

This file is kept only for reference. **Do not edit it.** The source of truth is `terms/`.
Nothing in `legacy/` or `scripts/finbiodic/migrate.py` is needed to build, run or maintain the site; they are kept for provenance
only (the migration report lists items that were fixed by hand later).
