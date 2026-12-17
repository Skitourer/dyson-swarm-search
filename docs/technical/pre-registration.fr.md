# Pré-enregistrement

!!! note "Version 3, datée du 17 décembre 2026"
    Révise deux tests des témoins positifs qui ont échoué le 17 décembre 2026 (release
    0.10.1), avant le téléchargement de toute courbe de lumière DR4 d'un candidat. Seuls
    les critères de réussite des témoins positifs changent : statistiques, seuils,
    échantillon témoin et règle de décision pour les candidats sont ceux de la version 2.
    La version 2 a été figée le 2 décembre 2026 avec la release 0.7.1 (tag
    `dyson-swarm-search-v0.7.1`) et archivée sur Zenodo
    ([10.5281/zenodo.24754339](https://doi.org/10.5281/zenodo.24754339)) ; la version 1
    avec la release 0.4.0 le même jour. Les changements sont listés à la fin. Seule une
    nouvelle version datée peut modifier ce document, et l'analyse indique quelle version
    elle a suivie.

**Version** : 3 · **Code** : la première release qui l'implémente · **Données** :
photométrie par époque de Gaia DR4, AllWISE.

## Aveugle

1. Aucune courbe de lumière DR4 d'un candidat (A à J) n'est téléchargée avant que ce
   document soit figé.
2. Les adaptations propres à DR4 (noms de colonnes, indicateurs de qualité du produit de
   photométrie par époque) sont faites et testées sur les étoiles témoins seulement, puis le
   code est tagué à nouveau.
3. Les candidats sont notés une seule fois, avec le code figé, et le résultat est publié
   quel qu'il soit.

## Cibles

Les dix candidats de `candidates.py`, avec les source_id Gaia DR3 de Suazo et al. 2024
(MNRAS 531, 695, table 5) et de Ren et al. 2026 (arXiv:2607.03619). Leurs source_id DR4
sont vérifiés d'abord ; une source fusionnée ou scindée est signalée et non notée. Les
candidats dont l'excès infrarouge est confirmé ou fortement soupçonné de venir d'une source
d'arrière-plan (B, C et G d'après Ren et al. 2026 ; D et E d'après les observations JWST de
Zackrisson et al. 2026, arXiv:2607.09460) sont notés mais tenus hors des conclusions
statistiques : ils servent de références de variabilité à l'explication infrarouge connue.

## Courbes de lumière

- Les transits marqués `rejected_by_photometry`, sans flux fini positif, ou auxquels
  manque l'une des bandes G, BP et RP sont écartés.
- Une courbe de lumière doit compter au moins 10 transits ; les plus courtes sont signalées
  comme non notées.

## Statistiques

Les cinq statistiques de `variability.py`, inchangées :

| Statistique | Définition | Sens « essaim » |
|---|---|---|
| Variance d'excès normalisée | Nandra et al. 1997 (ApJ 476, 70), bande G | élevée |
| Asymétrie d'assombrissement | coefficient d'asymétrie de Bowley du flux G | basse (négative) |
| Fraction de creux | fraction des époques G plus faibles que la médiane de 3 sigmas robustes | élevée |
| Pente de couleur des creux | assombrissement BP sur RP en magnitudes, ajusté par l'origine | proche de 1 |
| Puissance de périodicité | plus haute puissance de Lomb-Scargle jusqu'à 12 par jour | basse |

## Échantillon témoin

Pour chaque candidat, jusqu'à 1 000 étoiles tirées au hasard (`random_index`) parmi celles
qui :

- passent la sélection des candidats : parallaxe ≥ 1000/300 mas, parallaxe sur erreur
  > 10, RUWE ≤ 1,4 (Suazo et al. 2024) ;
- correspondent au candidat à ±0,5 mag en G, ±0,2 mag en BP−RP, ±20 % en nombre de
  transits G, ±5° en latitude écliptique et ±1σ en facteur d'excès de flux BP/RP corrigé
  (Riello et al. 2021, A&A 649, A3, éq. 9 et 21) ;
- n'ont pas d'excès en W3 ou W4 au-delà de 3 sigmas robustes, sont ponctuelles dans
  AllWISE et sans indicateur d'artefact dans une bande détectée.

Un candidat ayant moins de 500 étoiles témoins avec courbe de lumière est signalé mais non
testé : en deçà, la plus petite p-valeur possible, 1/(N + 1), ne peut atteindre
α/5 = 0,002.

## Règle de décision

Implémentée dans `verdict.py` ; la commande `control` affiche le verdict.

- **Par statistique** : p-valeur empirique (k + 1)/(N + 1) face à l'échantillon témoin,
  dans le sens « essaim » (Davison & Hinkley 1997).
- **Variable** : au moins une statistique de p ≤ α/5, α = 0,01 par candidat (Bonferroni
  sur les cinq statistiques). La même règle fixe les efficacités d'injection.
- **Assombrissement gris** : variable et, en même temps, asymétrie d'assombrissement et
  fraction de creux de p ≤ 0,05, puissance de périodicité de p > 0,05 dans le sens
  périodique (pas plus périodique que 95 % des témoins) et pente de couleur des creux
  grise.
- **Pente de couleur grise** : l'intervalle bootstrap percentile à 95 % de la pente
  (1 000 rééchantillonnages des transits, graine fixe) contient 1, la valeur d'éléments
  opaques, et reste sous 1,7, la valeur de la poussière interstellaire
  (A_BP/A_RP = 1,002/0,589, Wang & Chen 2019, ApJ 877, 116). Aucun seuil publié ne définit
  de bande grise ; l'intervalle l'adapte au bruit de chaque courbe de lumière.
- **Interprétation** : un assombrissement gris est ce que causerait un essaim, mais une
  poussière de grains de plus d'un micron environ assombrit aussi de façon presque grise
  (Bredall et al. 2020, MNRAS 496, 3257). Le verdict exclut les petits grains, comme ceux
  qui rougissent les creux de l'étoile de Boyajian (Boyajian et al. 2018, ApJL 853, L8),
  pas la poussière en soi.
- **Entre candidats** : cinq candidats viables (A, F, H, I, J) sont testés, donc la
  probabilité qu'un seul passe par hasard vaut au plus 5 × 0,01 = 0,05 ; l'article cite ce
  chiffre.
- **Classement** pour le suivi : assombrissements gris d'abord, puis variables, chacun par
  plus petite p-valeur.
- **Robustesse** : l'échantillon témoin est retiré avec toutes les tolérances divisées et
  multipliées par deux (`--tolerance-scale 0.5` et `2`). Un verdict qui change à l'une de
  ces échelles est déclaré non robuste.

## Critères de réussite des étapes de validation

Ils sont fixés avant de regarder les données correspondantes (plan de recherche).

- **Témoins positifs** (variables DR3, jusqu'à 100 par classe) : chacun des quatre ordres
  prédits par `positive_controls.py` tient dans au moins 95 % de 1 000 rééchantillonnages
  bootstrap de chaque classe. Les ordres comparent les médianes des classes, sauf la
  fraction de creux, comparée par les moyennes des classes (voir les changements depuis la
  version 2). L'étoile de Boyajian, si Gaia a publié sa
  photométrie par époque, doit échouer au test de gris (creux de poussière chromatiques,
  Boyajian et al. 2018). Son échantillon témoin DR3 n'a pas de photométrie par époque, donc
  seul le test de couleur s'applique.
- **Témoins négatifs** : chaque étoile témoin est testée à son tour face aux autres ; la
  fraction trouvée variable ne doit pas dépasser α plus trois écarts-types binomiaux.
- **Injection et récupération** : en tout point de la grille, les efficacités de deux
  graines diffèrent d'au plus 0,05 et, à taille d'élément fixée, l'efficacité ne baisse pas
  de plus de 0,05 quand la fraction de couverture augmente. `injection-recovery` vérifie
  les deux sur les graines `--seed` et `--seed + 1`.

Un critère non rempli arrête l'analyse jusqu'à la révision de la méthode, dans une nouvelle
version datée de ce document.

## Résultats et limites supérieures

- Pour un candidat non trouvé variable, un essaim (γ, taille d'élément) est exclu quand
  l'efficacité d'injection sur ses étoiles témoins vaut au moins 0,95 : un tel essaim aurait
  été manqué avec une probabilité d'au plus 5 %. Orbite par défaut : 0,1 ua autour d'une
  étoile de 0,3 R☉ et 0,3 M☉ ; l'article donne aussi 1 ua.
- Un candidat à assombrissement gris est annoncé comme « essaim ou gros grains de
  poussière », seulement comme cible de photométrie indépendante (TESS ou au sol) et de
  spectroscopie en infrarouge moyen, jamais comme une détection.

## Changements depuis la version 2

Les deux changements ont été faits après l'exécution des témoins positifs du 17 décembre
2026 avec la release 0.10.1 (95 binaires à éclipses, 100 étoiles à taches en rotation,
99 objets stellaires jeunes) : trois ordres ont réussi et deux ont échoué. Ils sont donc
a posteriori : les deux tests révisés valident moins la méthode que les trois qui ont
réussi tels qu'enregistrés, et l'article rapporte l'exécution échouée, son fichier de
résultats et cette révision.

- **« Les éclipses assombrissent plus d'époques que la modulation par taches »** (échec,
  support bootstrap 0,098) : les médianes de la fraction de creux valaient 0 dans les deux
  classes. Avec une quarantaine de transits épars, la plupart des binaires à éclipses ne
  sont jamais observées en éclipse (57 % n'ont aucun creux), donc la médiane d'une
  fraction presque toujours nulle ne peut pas ordonner les classes. Le test compare
  désormais les moyennes des classes, qui gardent les creux que la médiane écarte (0,057
  pour les binaires à éclipses, 0,010 pour les étoiles à taches dans l'exécution échouée).
  La fraction de creux elle-même ne change pas.
- **« Les objets stellaires jeunes sont moins périodiques que les étoiles à taches »**
  (échec, support bootstrap 0,000) : retiré. La plus haute puissance de Lomb-Scargle
  mesure à quel point une période ressort du bruit avec un échantillonnage donné, pas
  seulement à quel point l'étoile est périodique. Les étoiles à taches de DR3 ont de
  faibles amplitudes et plus de transits (médiane d'environ 65, contre environ 42), et la
  plus haute puissance d'un périodogramme augmente quand il y a moins de points ; comparer
  des classes aux échantillonnages et amplitudes si différents ne teste donc pas la
  périodicité. Le test face aux binaires à éclipses, d'échantillonnage semblable, est
  gardé et a réussi. Ce biais ne touche pas les candidats, dont les étoiles témoins sont
  appariées en magnitude et en nombre de transits.

## Changements depuis la version 1

- **Cibles** : les candidats D et E rejoignent B, C et G hors des conclusions
  statistiques. L'imagerie et la spectroscopie JWST/MIRI attribuent leur excès en
  infrarouge moyen à des galaxies d'arrière-plan à moins d'environ 1″ (Zackrisson et al.
  2026, Project Hephaistos IV, arXiv:2607.09460). Cet article est paru en juillet 2026,
  avant la version 1, mais avait été manqué ; la [revue de littérature](literature-review.md)
  l'a trouvé.
- **Entre candidats** : cinq candidats viables au lieu de sept, d'où 0,05 au lieu de 0,07.
- Rien d'autre ne change : statistiques, seuils, échantillon témoin, règle de décision et
  critères de réussite sont ceux de la version 1. Depuis la version 1, le code suit aussi
  le modèle de données de Gaia DR4 (identifiants, AllWISE via DR3, structure de la
  photométrie par époque), comme le prévoit le point 2 de la section Aveugle.
