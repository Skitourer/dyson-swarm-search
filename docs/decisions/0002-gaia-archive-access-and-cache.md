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
