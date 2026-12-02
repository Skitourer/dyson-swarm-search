# ADR 0004: Gaia DR4 reaches AllWISE through the DR3 cross-match

- **Context**: Gaia DR4 publishes no AllWISE cross-match; the only WISE table of the
  archive, `external.catwise2020`, lacks W3 and W4, which carry the swarm's waste heat. DR4
  also drops `phot_bp_rp_excess_factor`.
- **Decision**: a DR4 source reaches AllWISE through `gaiadr4.dr3_neighbourhood` (probable
  matches only), then `gaiadr3.allwise_best_neighbour` (Marrese et al. 2019, A&A 621,
  A144). A source with several probable DR3 matches is dropped (ambiguous infrared
  photometry). The excess factor is recomputed from its definition
  C = (I_BP + I_RP) / I_G (Riello et al. 2021, A&A 649, A3).
- **Consequences**: W3 and W4 stay available with the official cross-match; sources new in
  DR4 have no AllWISE photometry, which affects controls only (every candidate comes from
  DR3); the C* colour trend of Riello et al. was fitted on DR3, but candidate and controls
  share it, so the matching is relative.
- **Rejected**: CatWISE2020 (no W3, W4); our own positional cross-match with AllWISE
  (heavier, and less reliable than Gaia's proper-motion-aware one).
