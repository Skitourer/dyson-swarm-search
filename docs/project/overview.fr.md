# Présentation

Gaia Data Release 4 (2 décembre 2026) publie pour la première fois la luminosité de
chacune de ses étoiles à chacun de ses passages pendant 5,5 ans : environ 70 mesures par
étoile dans trois bandes, G, BP et RP. Ce projet cherche dans cette photométrie par époque
des technosignatures, des traces de technologie autour d'autres étoiles, selon trois
volets indépendants.

Toute analyse qui pourrait conduire à une affirmation est **pré-enregistrée** : ses
cibles, statistiques, seuils et critères de réussite sont écrits, étiquetés et archivés sur
Zenodo avant de récupérer la moindre courbe de lumière d'une cible, et le résultat est
publié quel qu'il soit.

## Essaims de Dyson partiels (« dyson »)

Un essaim de Dyson partiel est un grand nombre d'éléments indépendants en orbite autour
d'une étoile pour en collecter la lumière. Il laisse deux traces : ses éléments
réémettent la lumière absorbée en chaleur résiduelle dans l'infrarouge moyen, vue par
WISE, et, comme ils orbitent, ils passent irrégulièrement devant l'étoile et
l'assombrissent de la même quantité à toutes les longueurs d'onde.

Les recherches précédentes n'utilisaient que la trace infrarouge et ont trouvé quelques
candidats, dont la plupart se sont ensuite révélés contaminés par des galaxies d'arrière-
plan. Ici, les candidats restants sont testés sur la seconde trace : une variabilité faite
uniquement d'assombrissements, apériodique et grise, comparée à des étoiles témoins
appariées en luminosité, couleur, distance et position sur le ciel.

[Plan de recherche](../technical/research-plan.md) ·
[Pré-enregistrement](../technical/pre-registration.md) ·
[Guide d'exécution de la notation](../operations/scoring-runbook.md)

## Ellipsoïde SETI de SN 1987A (« seti »)

Une civilisation qui a vu la supernova SN 1987A dans le Grand Nuage de Magellan aurait pu
s'en servir de signal de synchronisation et émettre aussitôt. Les signaux de tous ces
émetteurs arrivent sur Terre à une date prévisible pour chaque étoile : les étoiles sont
sur un ellipsoïde dont les foyers sont la supernova et la Terre. Environ 72 000 étoiles
Gaia ont leur date de croisement dans la fenêtre DR4. L'analyse cherche un changement de
leur courbe de lumière à cette date, au-delà de ce que fait la même étoile à d'autres
dates et de ce que font des étoiles semblables à la même date.

[Plan](../technical/seti-ellipsoid-plan.md) ·
[Pré-enregistrement](../technical/seti-ellipsoid-pre-registration.md) ·
[Littérature](../technical/seti-ellipsoid-literature.md)

## Champs du signal Wow! (« wow »)

Un volet exploratoire, non pré-enregistré : ce que Gaia dit des étoiles et du gaz dans les
deux champs possibles du signal radio Wow! de 1977.

[Plan](../technical/wow-signal-plan.md)

## Suivre le projet

- [Avancement](status.md) : où en est chaque volet, avec les dates et les versions
  archivées.
- [Courbes de lumière](light-curves.md) : à quoi ressemble la photométrie par époque de
  Gaia DR4, et ce que cherchent les analyses.
