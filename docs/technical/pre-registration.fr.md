# Pré-enregistrement

!!! note "Version 1, figée le 2 décembre 2026"
    Figée avec le code par la release 0.4.0 (tag `dyson-swarm-search-v0.4.0`) et archivée
    sur Zenodo (plan de recherche, étape de validation 2), avant le téléchargement de toute
    courbe de lumière DR4 d'un candidat et avant le lancement des témoins positifs. Seule
    une nouvelle version datée peut la modifier, et l'analyse indique quelle version elle a
    suivie.

**Version** : 1 · **Code** : release 0.4.0 · **Données** : photométrie par époque de Gaia
DR4, AllWISE.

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
d'arrière-plan (B, C, G) sont notés mais tenus hors des conclusions statistiques : ils
servent de références de variabilité à l'explication infrarouge connue.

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
- **Entre candidats** : sept candidats viables sont testés, donc la probabilité qu'un seul
  passe par hasard vaut au plus 7 × 0,01 = 0,07 ; l'article cite ce chiffre.
- **Classement** pour le suivi : assombrissements gris d'abord, puis variables, chacun par
  plus petite p-valeur.
- **Robustesse** : l'échantillon témoin est retiré avec toutes les tolérances divisées et
  multipliées par deux (`--tolerance-scale 0.5` et `2`). Un verdict qui change à l'une de
  ces échelles est déclaré non robuste.

## Critères de réussite des étapes de validation

Ils sont fixés avant de regarder les données correspondantes (plan de recherche).

- **Témoins positifs** (variables DR3, jusqu'à 100 par classe) : chacun des cinq ordres de
  médianes prédits par `positive_controls.py` tient dans au moins 95 % de 1 000
  rééchantillonnages bootstrap de chaque classe. L'étoile de Boyajian, si Gaia a publié sa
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
