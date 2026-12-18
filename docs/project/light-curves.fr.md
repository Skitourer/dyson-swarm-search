# Courbes de lumière

À quoi ressemble la photométrie par époque de Gaia DR4, et ce que cherchent les analyses.
Seules des étoiles témoins et des étoiles du réservoir apparié sont montrées tant que leurs
analyses ne sont pas faites : un candidat dyson ou une cible SETI listée n'est jamais
tracé avant son analyse (aveugle), et le script de tracé les refuse.

## Une étoile témoin

Une des 1 000 étoiles témoins du candidat dyson A : flux G, BP et RP divisés par leur
médiane, sur les 5,5 ans de DR4.

![Courbe de lumière Gaia DR4 d'une étoile témoin](../assets/light-curves/control-3496200552580297344.png)

- **G** est la bande la plus précise : ici environ ±0,5 % d'un transit à l'autre.
- **BP** est plus bruitée, environ ±5 % pour une étoile aussi faible.
- **RP** montre quelques points hauts isolés, absents en G : des valeurs aberrantes
  propres à la bande, pas un changement de l'étoile. Les deux analyses comparent chaque
  étoile à des étoiles semblables qui subissent les mêmes artefacts.
- Les transits arrivent par paquets espacés de quelques heures à quelques jours, fixés par
  la loi de balayage de Gaia, avec des trous de plusieurs semaines à plusieurs mois entre
  eux.

## Ce que cherche l'analyse SETI

La même courbe de lumière avec un assombrissement gris simulé de 2 % à partir d'une date
(ligne pointillée), l'un des signaux injectés pour mesurer la sensibilité de l'analyse.
La marche est évidente en G et noyée dans le bruit de BP : l'analyse compare la courbe de
lumière avant et après chaque date possible, et demande si le changement à la date de
croisement de l'étoile se distingue des changements aux autres dates et chez des étoiles
semblables.

![La même courbe de lumière avec une marche simulée de 2 %](../assets/light-curves/injected-step-3496200552580297344.png)

## Reproduire les figures

```bash
uv run --group docs python scripts/plot_light_curves.py 3496200552580297344
```

Le script lit le cache local de photométrie par époque (`DSS_DATA_DIR`) et écrit les
figures dans `docs/assets/light-curves/`. Données : ESA/Gaia/DPAC, Gaia DR4.
