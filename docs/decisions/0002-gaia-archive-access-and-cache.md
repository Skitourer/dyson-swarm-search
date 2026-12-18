# ADR 0002: Gaia archive through astroquery, cached as Parquet

- **Context**: Gaia DR4 is about 400 TB; only small subsets are needed, and the archive is
  slow and sometimes busy.
- **Decision**: query the ESA Gaia archive with astroquery (TAP for catalogues, DataLink for
  epoch photometry) and cache every result as a Parquet file named after the query hash or
  the source id; the schema (`gaiadr3`, `gaiadr4`) comes from `DSS_GAIA_SCHEMA`.
- **Consequences**: reruns are offline and reproducible; the cached ADQL is stored in the
  file metadata; the cache is not versioned (`data/` is git-ignored).
- **Rejected**: bulk download of epoch files (far too large); FITS or VOTable on disk
  (larger and slower than columnar Parquet); a database (no need yet).
- **Amendment (2026-12-18, ADR 0007)**: the `wow-fields` command may query the Heidelberg
  GAVO TAP service, synchronously and without astroquery. Its Gaia DR3 and Bailer-Jones
  tables are copies of the ESA ones; `DSS_GAIA_TAP=gavo` switches to them when the ESA
  archive is down (`esa` stays the default). The XP parameters (Zhang, Green & Rix 2023)
  and the Bayestar19 map (Green et al. 2019) are served only by GAVO, so they always come
  from there. Results go to the same Parquet cache.
