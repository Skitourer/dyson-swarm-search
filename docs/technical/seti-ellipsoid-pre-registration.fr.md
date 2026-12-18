# Pré-enregistrement de l'ellipsoïde SETI

!!! note "Version 1, figée le 18 décembre 2026"
    Figée avec la version 0.12.0 (étiquette `dyson-swarm-search-v0.12.0`), après la
    réussite de la réplication DR3 (étape 5 du plan) le 18 décembre 2026 et avant de
    récupérer la moindre courbe de lumière DR4 d'une cible d'ellipsoïde ; archivée sur
    Zenodo ([10.5281/zenodo.25373846](https://doi.org/10.5281/zenodo.25373846)). Ses points ouverts ont été tranchés le même jour, avant de lancer la
    réplication. Seule une nouvelle version datée peut modifier ce document, et l'analyse
    indique quelle version elle a suivie. Il ne modifie pas le pré-enregistrement des
    essaims ([ADR 0006](../decisions/0006-seti-ellipsoid-strand.md)).

**Version** : 1 · **Code** : la première version qui l'implémente ·
**Données** : photométrie par époque et astrométrie de Gaia DR4.

## Aveugle

1. Aucune courbe de lumière DR4 d'une cible d'ellipsoïde n'est récupérée avant le gel de
   ce document.
2. Les adaptations propres à DR4 sont faites et testées uniquement sur les étoiles
   appariées (elles ne sont pas sur l'ellipsoïde pendant la fenêtre), puis le code est de
   nouveau étiqueté.
3. Les cibles sont analysées une seule fois, avec le code figé, et le résultat est publié
   quel qu'il soit.

## Événements

- **Pré-enregistré** : SN 1987A, 51,4 ± 1,2 kpc (Panagia 1999, IAU Symp. 190, 549), date
  terrestre la bouffée de neutrinos du 23 février 1987 à 07:35:35 TU (Hirata et al. 1987,
  PRL 58, 1490).
- **Exploratoires** : SN 1054, SN 1572, SN 1604 et le schéma de Seto (Seto 2021, ApJ 917,
  96). Analysés avec le même code et publiés à part, de façon purement descriptive : leurs
  statistiques de changement et p-valeurs sont publiées sans la règle de signalement, le
  test de population ni les limites supérieures ci-dessous, et ne sont jamais comptées dans
  les statistiques pré-enregistrées.

## Cibles

- Étoiles listées par `ellipsoid-targets` sur Gaia DR4 : parallaxe sur erreur ≥ 10
  (1/parallaxe comme distance, Bailer-Jones 2015, PASP 127, 994) et date de croisement
  ± 2σ entièrement dans la fenêtre DR4 (25 juillet 2014 au 20 janvier 2020).
- RUWE ≤ 1,4, pour une solution astrométrique fiable d'étoile simple, la coupure des
  candidats essaims (Suazo et al. 2024, MNRAS 531, 695).
- Règles de qualité des courbes de lumière du pré-enregistrement des essaims (transits
  écartés, flux positifs et finis en G, BP et RP), et au moins 10 transits de chaque côté
  de chaque découpage utilisé (`change_point.MINIMUM_EPOCHS_PER_SIDE`).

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
- **Étoiles appariées** : jusqu'à 200 étoiles par cible avec les tolérances de
  l'échantillon témoin des essaims (±0,5 mag en G, ±0,2 mag en BP − RP, ±20 % en nombre de
  transits G, ±5° en latitude écliptique, ±1σ en facteur d'excès BP/RP corrigé),
  parallaxe sur erreur ≥ 10, RUWE ≤ 1,4, et une date de croisement ± 2σ entièrement hors
  de la fenêtre DR4. Chacune est coupée dans la fenêtre de croisement de la cible ; même
  formule de p-valeur.

## Règle de décision

- **Signalement** : une cible est signalée pour une statistique quand sa fenêtre de
  croisement montre le plus grand changement de sa propre courbe de lumière (p-valeur
  placebo à son minimum, 1/(N + 1)) et que sa p-valeur face aux étoiles appariées vaut au
  plus 0,01.
- **Taux nul** : la même règle appliquée à chaque étoile appariée comme pseudo-cible (ses
  propres fenêtres placebo, les autres étoiles appariées comme références) donne le taux
  de signalement sans signal, par statistique.
- **Test de population** : pour chaque statistique, le nombre de cibles signalées est
  comparé à une loi binomiale au taux nul ; une p-valeur unilatérale d'au plus 0,01 / 5
  (Bonferroni sur les cinq statistiques) est un excès significatif.
- **Liste de suivi** : les cibles signalées, classées par p-valeur face aux étoiles
  appariées, quel que soit le test de population ; une étoile listée est une cible pour
  une photométrie indépendante, jamais une détection.

## Injection et limites supérieures

- Signaux gris injectés à la date de croisement dans les courbes de lumière des cibles :
  marches de ±0,5, 1, 2, 5 et 10 % ; impulsions de 1, 10 et 100 jours de mêmes
  amplitudes. Pas de gabarit en forme de supernova : il demanderait de retenir une courbe
  de lumière publiée ; une version ultérieure pourra en ajouter un.
- Efficacité ε : fraction des courbes injectées signalées par la règle ci-dessus.
- Sans excès significatif, la fraction d'étoiles cibles émettant un tel signal est
  inférieure à 3,0 / (ε K) à 95 % de confiance, K le nombre de cibles (limite de Poisson
  unilatérale pour zéro événement, Gehrels 1986, ApJ 303, 336), pour chaque signal et
  amplitude.

## Critères de réussite des étapes de validation

- **Réplication** (étape 5 du plan) : pour chaque supernova, le nombre de cibles DR3 est à
  moins de 5 % de l'effectif publié, et au moins 95 % des cibles d'ellipsoïde publiées de
  SN 1987A sont retrouvées.
- **Stabilité de l'injection** : les efficacités obtenues avec deux graines diffèrent d'au
  plus 0,05 en chaque point de la grille.
- **Taux nul** : sur les pseudo-cibles, le taux de signalement de chaque statistique ne
  dépasse pas 0,01 fois la moyenne de 1/(N + 1) sur leurs fenêtres placebo de plus de
  trois écarts-types binomiaux : la règle n'est pas plus permissive que ses seuils.

Un critère non rempli arrête l'analyse jusqu'à la révision de la méthode, dans une
nouvelle version datée de ce document.

## Points tranchés

Points ouverts du premier brouillon, tranchés le 18 décembre 2026, avant de lancer la
réplication DR3 :

1. Tolérances de la réplication : 5 % sur les effectifs et 95 % sur les identifiants
   SN 1987A, comme dans les critères de réussite ci-dessus, fixées avant de voir le
   résultat de la réplication.
2. Gabarit en forme de supernova : non injecté dans cette version (voir Injection).
3. Étoiles appariées : jusqu'à 200 par cible et un seuil apparié de 0,01 sont conservés ;
   la plus petite p-valeur appariée vaut 1/201, donc 0,01 garde deux rangs de marge.
4. Événements exploratoires : purement descriptifs, sans règle figée propre (voir
   Événements).
