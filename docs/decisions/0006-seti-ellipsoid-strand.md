# ADR 0006: SETI ellipsoid search as a second strand of the same repository

- **Context**: Gaia DR4 epoch photometry covers 66 months for every source (Gaia DR4
  page). The same data allow a search for signals synchronised with SN 1987A on its SETI
  ellipsoid (Davenport et al. 2022, AJ 164, 117; Nilipour et al. 2023, AJ 166, 79), a
  question unrelated to swarms but sharing the archive access, cache and light-curve code.
- **Decision**: one repository, two strands. The ellipsoid strand gets its own pure
  modules (`ellipsoid`, `change_point`), its own commands, research plan, literature
  review and pre-registration. Only SN 1987A is pre-registered; SN 1054, 1572, 1604 and
  the Seto scheme are exploratory. The Dyson pre-registration (version 3), candidates and
  verdicts are unchanged.
- **Consequences**: `archive`, `config` and the light-curve cache are reused without
  duplication; the swarm statistics are not used to rank ellipsoid targets, and no
  ellipsoid result changes a candidate verdict. The two strands are reported separately.
- **Rejected**: a separate repository (duplicated archive and cache code, two release
  trains); amending the Dyson pre-registration (it was frozen for another question);
  pre-registering all four supernovae (their distance uncertainties of 6 to 16 % make
  crossing dates too broad, Nilipour et al. 2023, Table 1).
