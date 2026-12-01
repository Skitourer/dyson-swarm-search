# ADR 0001: Python with uv, astropy and numpy

- **Context**: the work is numerical astronomy on tables and time series from the Gaia
  archive; the community tooling is Python.
- **Decision**: Python 3.13 managed by uv; numpy for arrays, astropy for tables, units and
  the Lomb-Scargle periodogram, ruff, pyright strict and pytest for quality.
- **Consequences**: direct reuse of community code and tutorials; astropy has partial type
  stubs, so pyright's unknown-type reports are relaxed for it in `pyproject.toml`.
- **Rejected**: pandas as the main table type (astropy tables keep units and metadata from
  VOTable); Julia (smaller astronomy ecosystem).
