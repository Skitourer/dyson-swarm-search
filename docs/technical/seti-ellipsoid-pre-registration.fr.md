# Pré-enregistrement de l'ellipsoïde SETI

!!! note "Version 2, figée le 18 décembre 2026"
    Figée avec la version 0.13.1 (étiquette `dyson-swarm-search-v0.13.1`) et archivée sur
    Zenodo ([10.5281/zenodo.25381448](https://doi.org/10.5281/zenodo.25381448)), avant de récupérer la moindre courbe de lumière DR4 d'une cible d'ellipsoïde ou
    d'une étoile appariée. La version 2 remplace les étoiles appariées et la liste de
    cibles de la version 1, qui auraient demandé environ 14 millions de courbes de lumière
    une fois que `ellipsoid-targets` a listé 72 308 cibles DR4 le 18 décembre 2026 ; les
    changements sont listés à la fin. La version 1 a été figée le même jour avec la version
    0.12.0 (étiquette `dyson-swarm-search-v0.12.0`) et archivée sur Zenodo
    ([10.5281/zenodo.25373846](https://doi.org/10.5281/zenodo.25373846)). Seule une
    nouvelle version datée peut modifier ce document, et l'analyse indique quelle version
    elle a suivie. Il ne modifie pas le pré-enregistrement des essaims
    ([ADR 0006](../decisions/0006-seti-ellipsoid-strand.md)).

**Version** : 2 · **Code** : la première version qui l'implémente ·
**Données** : photométrie par époque et astrométrie de Gaia DR4.

## Aveugle

1. Aucune courbe de lumière DR4 d'une cible d'ellipsoïde ou d'une étoile appariée n'est
   récupérée avant le gel de ce document.
2. Les courbes de lumière des étoiles appariées sont récupérées d'abord. Les adaptations
   propres à DR4 sont faites et testées uniquement sur elles (elles ne sont pas sur
   l'ellipsoïde pendant la fenêtre), le critère du taux nul est vérifié sur elles, puis le
   code est de nouveau étiqueté.
3. Les courbes de lumière des cibles sont ensuite récupérées et analysées une seule fois,
   avec ce code étiqueté, et le résultat est publié quel qu'il soit.

## Événements

- **Pré-enregistré** : SN 1987A, 51,4 ± 1,2 kpc (Panagia 1999, IAU Symp. 190, 549), date
  terrestre la bouffée de neutrinos du 23 février 1987 à 07:35:35 TU (Hirata et al. 1987,
  PRL 58, 1490).
- **Exploratoires** : SN 1054, SN 1572, SN 1604 et le schéma de Seto (Seto 2021, ApJ 917,
  96) ne sont pas analysés dans cette version : leurs cibles demanderaient des courbes de
  lumière au-delà du budget d'archive ci-dessous.

## Budget d'archive

L'archive Gaia sert la photométrie par époque DR4 une source par requête tant que son
serveur DataLink est surchargé (Gaia Bulletin n° 12, décembre 2026), environ 40 s chacune
en décembre 2026 ; le téléchargement en masse des 400 To de photométrie par époque DR4 est
exclu. Cette version récupère donc au plus 1 000 courbes de lumière de cibles et 4 étoiles
appariées par cible tirée, environ 3 000 courbes de lumière en tout.

## Cibles

- **Étoiles éligibles** : étoiles listées par `ellipsoid-targets` sur Gaia DR4, parallaxe
  sur erreur ≥ 10 (1/parallaxe comme distance, Bailer-Jones 2015, PASP 127, 994) et date de
  croisement ± 2σ entièrement dans la fenêtre DR4 (25 juillet 2014 au 20 janvier 2020),
  avec RUWE ≤ 1,4 pour une solution astrométrique fiable d'étoile simple, la coupure des
  candidats essaims (Suazo et al. 2024, MNRAS 531, 695). Pas de coupure en magnitude : les
  étoiles faibles abaissent l'efficacité d'injection, que les limites supérieures
  incluent.
- **Ordre aléatoire** : les étoiles éligibles, triées par identifiant de source, sont
  mélangées une fois par `numpy.random.default_rng(19870223).permutation` (graine : la date
  terrestre de SN 1987A).
- **Échantillon** : les étoiles sont prises dans cet ordre ; une étoile est gardée quand sa
  courbe de lumière passe les règles de qualité du pré-enregistrement des essaims
  (transits écartés, flux positifs et finis en G, BP et RP) et a au moins 10 transits de
  chaque côté de chaque découpage utilisé (`change_point.MINIMUM_EPOCHS_PER_SIDE`). Le
  tirage s'arrête à K = 500 cibles gardées ou après 1 000 courbes de lumière récupérées,
  au premier des deux ; K est alors le nombre gardé. Les étoiles écartées sont listées
  avec leur motif.

## Statistiques

Les cinq statistiques de changement de `change_point.py`, chacune la différence absolue
entre les époques après et avant un découpage : flux G moyen (relatif), dispersion
robuste en G (rapport logarithmique), fraction de creux, couleur BP − RP moyenne, pic de
puissance de Lomb-Scargle. La statistique d'une fenêtre est le plus grand changement sur
les découpages dans la date de croisement ± 2σ.

## Références

- **Fenêtres placebo** : toutes les fenêtres de même largeur dans la même courbe de
  lumière qui ne partagent aucun découpage avec la fenêtre de croisement ; p-valeur
  (k + 1)/(N + 1) (Davison & Hinkley 1997).
- **Réservoir apparié** : pour chaque cible tirée, dans l'ordre des cibles, 4 étoiles
  tirées au hasard (générateur de la même graine, poursuivi) parmi les étoiles Gaia DR4
  dans les tolérances de l'échantillon témoin des essaims pour cette cible (±0,5 mag en G,
  ±0,2 mag en BP − RP, ±20 % en nombre de transits G, ±5° en latitude écliptique, ±1σ en
  facteur d'excès BP/RP corrigé), avec parallaxe sur erreur ≥ 10, RUWE ≤ 1,4, une date de
  croisement ± 2σ entièrement hors de la fenêtre DR4 et les mêmes règles de qualité de
  courbe de lumière ; une étoile qui ne les passe pas est remplacée par le tirage suivant.
  Le réservoir, environ 2 000 étoiles, suit la distribution des cibles en magnitude,
  couleur, échantillonnage et position sur le ciel.
- **P-valeur face aux étoiles appariées** : chaque étoile du réservoir est coupée dans la
  fenêtre de croisement de la cible, si bien qu'un changement d'étalonnage Gaia ou un effet
  de la loi de balayage à cette date les touche comme il touche la cible ; même formule de
  p-valeur sur tout le réservoir.

## Règle de décision

- **Signalement** : une cible est signalée pour une statistique quand sa fenêtre de
  croisement montre le plus grand changement de sa propre courbe de lumière (aucune
  fenêtre placebo ne change autant) et que sa p-valeur face aux étoiles appariées vaut au
  plus 0,01.
- **Taux nul** : la même règle appliquée à chaque étoile du réservoir comme pseudo-cible,
  dans la fenêtre de croisement de la cible pour laquelle elle a été tirée, avec ses
  propres fenêtres placebo et les autres étoiles du réservoir comme références, donne le
  taux de signalement sans signal, par statistique.
- **Test de population** : pour chaque statistique, le nombre de cibles signalées est
  comparé à une loi binomiale au taux nul ; une p-valeur unilatérale d'au plus 0,01 / 5
  (Bonferroni sur les cinq statistiques) est un excès significatif.
- **Liste de suivi** : les cibles signalées, classées par p-valeur face aux étoiles
  appariées, quel que soit le test de population ; une étoile listée est une cible pour
  une photométrie indépendante, jamais une détection.

## Injection et limites supérieures

- Signaux gris injectés dans les courbes de lumière des cibles : marches de ±0,5, 1, 2, 5
  et 10 % ; impulsions de 1, 10 et 100 jours de mêmes amplitudes. Chaque signal commence à
  une date tirée d'une loi normale centrée sur la date de croisement, de σ celui de la
  date de croisement (la moitié de la demi-largeur de la fenêtre), tronquée à la fenêtre
  de croisement. Pas de gabarit en forme de supernova.
- Efficacité ε : fraction des courbes injectées signalées par la règle ci-dessus pour au
  moins une statistique, chacune comparée à tout le réservoir comme dans l'analyse réelle.
- Graines : 1 et 2 pour les deux passages d'injection ; la graine 1 donne les efficacités
  publiées.
- Sans excès significatif, la fraction d'étoiles éligibles émettant un tel signal est
  inférieure à 3,0 / (ε K) à 95 % de confiance (limite de Poisson unilatérale pour zéro
  événement, Gehrels 1986, ApJ 303, 336), pour chaque signal et amplitude. Les K cibles
  sont un échantillon aléatoire des étoiles éligibles, la limite s'applique donc à elles.

## Critères de réussite des étapes de validation

- **Réplication** (étape 5 du plan, réussie le 18 décembre 2026) : pour chaque supernova,
  le nombre de cibles DR3 est à moins de 5 % de l'effectif publié, et au moins 95 % des
  cibles d'ellipsoïde publiées de SN 1987A sont retrouvées.
- **Taux nul** (sur le réservoir, avant toute courbe de lumière de cible) : le taux de
  signalement de chaque statistique ne dépasse pas 0,01 fois la moyenne de 1/(N + 1) sur
  les fenêtres placebo des pseudo-cibles de plus de trois écarts-types binomiaux.
- **Stabilité de l'injection** : les efficacités obtenues avec les deux graines diffèrent
  d'au plus 0,05 en chaque point de la grille.

Un critère non rempli arrête l'analyse jusqu'à la révision de la méthode, dans une
nouvelle version datée de ce document.

## Changements depuis la version 1

La version 1 a été écrite avant que la liste des cibles DR4 existe. Le 18 décembre 2026,
`ellipsoid-targets` a listé 171 813 étoiles DR4 croisant l'ellipsoïde de SN 1987A pendant
la fenêtre, dont 72 308 avec leur date de croisement ± 2σ entièrement dedans (distance
médiane 226 pc, σ médian de la date de croisement 96 jours). Jusqu'à 200 étoiles
appariées chacune voulaient dire environ 14 millions de courbes de lumière, des années au
rythme de l'archive. Aucune courbe de lumière DR4 d'une cible ou d'une étoile appariée
n'avait été récupérée.

- **Cibles** : un échantillon aléatoire de K = 500 (graine fixée, ordre fixé, plafond de
  1 000 courbes de lumière récupérées) au lieu de toutes les étoiles éligibles. La limite
  supérieure s'applique à la population éligible par l'échantillon aléatoire.
- **Étoiles appariées** : un seul réservoir de 4 étoiles appariées par cible tirée,
  partagé par toutes les cibles, au lieu de jusqu'à 200 par cible. La plus petite
  p-valeur appariée vaut environ 1/2 000, donc le seuil de 0,01 garde une large marge ; le
  réservoir contrôle les effets systématiques liés à une date calendaire communs à la
  population des cibles, les fenêtres placebo contrôlent la variabilité propre à chaque
  étoile.
- **Événements exploratoires** : non analysés dans cette version, pour la même raison de
  budget.
- **Injection** : la date du signal tirée dans la fenêtre de croisement et l'efficacité
  « pour au moins une statistique », choix d'implémentation approuvés le 18 décembre 2026
  pour la version 1, font maintenant partie du texte ; les deux graines sont fixées.
- **Critères de réussite** : le taux nul est vérifié sur le réservoir avant toute courbe
  de lumière de cible.

Points tranchés dans la version 1 et conservés : tolérances de la réplication (5 % sur les
effectifs, 95 % des identifiants SN 1987A), pas de gabarit en forme de supernova, seuil
apparié de 0,01.
