# ADR 0005: Mie colour slope of silicate grains, computed in-house

- **Context**: the pre-registered grey test compares the dip colour slope with two
  literature bounds (1 and 1.7). The full paper needs the slope as a function of grain
  size, to state which grains Gaia colours cannot tell from opaque elements.
- **Decision**: a pure numpy Mie series (Bohren & Huffman 1983, BHMIE) gives Q_ext of
  spheres of Draine 2003 astronomical silicate; Q_ext is averaged over the official Gaia
  EDR3 BP and RP passbands (Riello et al. 2021), weighted by the photon rate of a black
  body. Both reference files are downloaded once from their publishers into the cache.
- **Consequences**: no new dependency; the code agrees with Wiscombe's small-particle formulas (1980) and
  the asymptotic mean of Nussenzveig & Wiscombe (1980);
  third-party data stay out of the repository. A single grain size is assumed, which
  shows resonances that a size distribution would smooth; that is a possible extension.
- **Rejected**: miepython or PyMieScatt (a dependency for about 40 lines); one effective
  wavelength per band (no citable value, and it ignores the band shapes); committing the
  passband and dielectric tables (licences of third-party data).
