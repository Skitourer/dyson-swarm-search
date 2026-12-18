# Light curves

What Gaia DR4 epoch photometry looks like, and what the analyses look for. Only control
stars and matched-pool stars are shown until their analyses are done: a dyson candidate or
a listed SETI target is never plotted before it is analysed (blinding), and the plotting
script refuses them.

## A control star

One of the 1,000 control stars of dyson candidate A: G, BP and RP fluxes divided by their
medians, over the 5.5 years of DR4.

![Gaia DR4 light curve of a control star](../assets/light-curves/control-3496200552580297344.png)

- **G** is the most precise band: here about ±0.5 % from transit to transit.
- **BP** is noisier, about ±5 % for a star this faint.
- **RP** shows a few isolated high points absent from G: band-specific outliers, not a
  change of the star. Both analyses compare each star with similar stars that suffer the
  same artefacts.
- Transits come in clusters a few hours to days apart, set by Gaia's scanning law, with
  gaps of weeks to months between them.

## What the SETI analysis looks for

The same light curve with a simulated 2 % grey dimming from a given date on (dashed line),
one of the signals injected to measure how sensitive the analysis is. The step is obvious
in G and lost in the noise of BP: the analysis compares the light curve before and after
each possible date, and asks whether the change at the star's crossing date stands out
from the changes at other dates and in similar stars.

![The same light curve with a simulated 2 % step](../assets/light-curves/injected-step-3496200552580297344.png)

## Reproducing the figures

```bash
uv run --group docs python scripts/plot_light_curves.py 3496200552580297344
```

The script reads the local epoch-photometry cache (`DSS_DATA_DIR`) and writes the figures
to `docs/assets/light-curves/`. Data: ESA/Gaia/DPAC, Gaia DR4.
