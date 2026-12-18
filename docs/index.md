# gaia-technosignatures

Two technosignature searches in Gaia DR4 epoch photometry: partial Dyson swarms, below,
and [SN 1987A SETI ellipsoid](technical/seti-ellipsoid-plan.md) crossings. The Python
package and command keep the name `dyson-swarm-search`.

A partial Dyson swarm leaves two traces. Its elements absorb part of the starlight and
re-emit it as waste heat in the mid-infrared, and, because they orbit the star, they cross
our line of sight irregularly and dim it.

Earlier searches used the first trace only and even **rejected optically variable stars**
to limit contamination. Gaia Data Release 4 (2 December 2026) publishes epoch photometry
for every source, so the second trace can now be searched for directly.

- [Overview](project/overview.md), [status](project/status.md) and
  [light curves](project/light-curves.md): the project explained and followed.
- [Getting started](guide/getting-started.md): install and run the pipeline.
- [Research plan](technical/research-plan.md): hypotheses, signatures, steps and pitfalls.
- [Architecture](technical/architecture.md): modules and data flow.
- [SETI ellipsoid plan](technical/seti-ellipsoid-plan.md): second strand, signals
  synchronised with SN 1987A searched in the same epoch photometry.
- [Wow! signal fields](technical/wow-signal-plan.md): exploratory third strand, Gaia stars
  and gas in the two fields of the 1977 Wow! signal.

There is nothing to deploy: the project is a library and a command-line tool run locally.
