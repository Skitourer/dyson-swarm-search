# Plan de recherche sur l'ellipsoïde SETI

Second volet du projet ([ADR 0006](../decisions/0006-seti-ellipsoid-strand.md)),
indépendant de la recherche d'essaims. Travaux antérieurs : [revue de littérature sur
l'ellipsoïde SETI](seti-ellipsoid-literature.md).

## Question

Les étoiles dont la date de croisement de l'ellipsoïde SETI de SN 1987A tombe dans la
fenêtre temporelle de Gaia DR4 montrent-elles, à cette date, un changement de leur
photométrie par époque que les dates placebo, les étoiles appariées et les effets
systématiques de Gaia n'expliquent pas ?

## Pourquoi c'est nouveau

- L'ellipsoïde SETI suppose qu'une civilisation ayant vu un événement remarquable émet
  aussitôt un signal ; les signaux de tous ces émetteurs arrivent sur Terre depuis des
  étoiles situées sur un ellipsoïde dont les foyers sont l'événement et la Terre
  (Makovetskii 1977, Soviet Ast. 21, 251 ; Lemarchand 1994, Ap&SS 214, 209).
- Nilipour et al. (2023, AJ 166, 79) ont coupé les courbes de lumière Gaia DR3 à la date
  de croisement pour 465 cibles d'ellipsoïde de quatre supernovae. La photométrie par
  époque de DR3 couvrait 34 mois et seulement environ 10,5 millions d'étoiles variables :
  ils n'ont analysé que des binaires à éclipses.
- Gaia DR4 couvre 66 mois, du 25 juillet 2014 au 20 janvier 2020, et publie la
  photométrie par époque de chaque source (page Gaia DR4). Les étoiles non variables,
  hôtes naturels d'une marche ou d'un transitoire, peuvent être explorées pour la première
  fois, et la fenêtre plus longue contient davantage de dates de croisement.

## Géométrie

Pour une étoile à la distance d de la Terre, à l'angle θ de l'événement source situé à la
distance D, la distance de l'événement à l'étoile vaut d₁ = √(D² + d² − 2Dd cos θ). Un
signal émis à la réception de l'événement atteint la Terre un temps t_x après que la Terre
a vu l'événement (Davenport et al. 2022, AJ 164, 117 ; Nilipour et al. 2023, section 3) :

  t_x = (d₁ + d − D) / c

La date de croisement est la date terrestre de l'événement plus t_x. Le module
`ellipsoid` utilise cette formule exacte, sans approximation des petits angles, et propage
au premier ordre l'incertitude de d et de D :

  ∂t_x/∂d = ((d − D cos θ)/d₁ + 1)/c,  ∂t_x/∂D = ((D − d cos θ)/d₁ − 1)/c

Pour une étoile proche (d ≪ D), ∂t_x/∂D est de l'ordre de (d/D)² : l'incertitude sur la
distance de SN 1987A compte à peine et celle de la date de croisement vient de la distance
de l'étoile (Nilipour et al. 2023, section 3). C'est pourquoi SN 1987A est l'événement
pré-enregistré ; pour les supernovae galactiques, D est incertaine de 6 à 16 % (Nilipour
et al. 2023, table 1) et domine.

## Événements

| Événement | Distance | Statut |
|---|---|---|
| SN 1987A | 51,4 ± 1,2 kpc (Panagia 1999, IAU Symp. 190, 549) | pré-enregistré |
| SN 1054, SN 1572, SN 1604 | Nilipour et al. 2023, table 1 | exploratoire |
| Schéma de Seto (SN 1054, 1572, 1604) | Seto 2021, ApJ 917, 96 | exploratoire |

Nilipour et al. (2023, table 1) donnent 51,5 kpc pour SN 1987A en citant Panagia (1999) ;
Davenport et al. (2022) et Cabrales et al. (2024) utilisent 51,4 ± 1,2 kpc de la même
source, tout comme le code de Nilipour et al. (version Zenodo v1) : 51,5 est donc une
coquille de leur table. Ce plan retient 51,4 ± 1,2 kpc.

Les résultats exploratoires sont publiés comme tels : aucune conclusion n'en dépend, et
ils n'entrent pas dans les statistiques pré-enregistrées.

## Sélection des cibles

- **Distance** : 1/parallaxe, uniquement pour les étoiles dont la parallaxe dépasse 10 fois
  son incertitude. Au-delà d'une erreur relative d'environ 20 %, inverser la parallaxe
  n'est pas trivial (Bailer-Jones 2015, PASP 127, 994) ; 10 % garde le biais faible sans
  loi a priori.
- **Fenêtre** : la date de croisement ± 2σ est entièrement dans la fenêtre DR4. Avec la
  seule règle de parallaxe, σ peut atteindre 10 % de t_x, soit environ 3 ans pour les
  cibles de SN 1987A : c'est donc cette seconde règle qui limite l'échantillon.
- **Requête** : une requête ADQL limitée à la région où t_x tombe dans la fenêtre, exécutée
  sur l'archive Gaia et mise en cache ([ADR 0002](../decisions/0002-gaia-archive-access-and-cache.md)) ;
  jamais de téléchargement massif.

## Signature et contrôles

Le module `change_point` compare la courbe de lumière avant et après la date de
croisement : flux moyen, dispersion robuste, fraction de creux, couleur moyenne et
puissance du pic du périodogramme, ce dernier comme Nilipour et al. (2023, section 6). Les
niveaux utilisent des moyennes : un découpage éloigné d'une marche mélange les deux
niveaux, si bien que le changement culmine à la vraie date, alors que la médiane d'une
moitié majoritairement décalée saute à la marche entière. La date de croisement étant
incertaine, la statistique d'une fenêtre est le plus grand changement sur tous les
découpages à ± 2σ ; les fenêtres placebo de même largeur sont traitées de même et ne
partagent aucun découpage avec la fenêtre de croisement. Les statistiques, les seuils et
la règle de classement sont figés dans le pré-enregistrement du volet, pas ici.

- **Dates placebo** : la même statistique à des dates de la même étoile hors de la
  fenêtre de croisement ; la valeur de la cible est classée parmi elles.
- **Étoiles appariées** : des étoiles appariées en magnitude, couleur, distance et
  position, dont la date de croisement est hors de la fenêtre DR4, coupées à la date de
  croisement de la cible. Cela élimine les changements d'étalonnage de Gaia et les effets
  de la loi de balayage liés à une date calendaire.
- **Injection et recouvrement** : marches et impulsions rectangulaires injectées à la date
  de croisement dans de vraies courbes de lumière (une forme de courbe de lumière de
  SN 1987A mise à l'échelle est laissée à une version ultérieure), pour mesurer l'efficacité de détection et transformer un résultat
  nul en limite supérieure.

## Étapes

Une pull request par étape :

1. Documentation : ce plan, la revue de littérature, l'ADR 0006 et le glossaire.
2. Module pur `ellipsoid` : date de croisement exacte et son incertitude.
3. Requête ADQL et commande `ellipsoid-targets` : cibles dont la date de croisement ± 2σ
   est dans la fenêtre DR4.
4. Module pur `change_point` : statistiques avant/après, dates placebo, étoiles appariées,
   injection.
5. Réplication des 465 cibles d'ellipsoïde DR3 de Nilipour et al. 2023 (VizieR
   J/AJ/166/79), commande `replicate-nilipour` : leur échantillon, leurs constantes et leur
   règle tels que lus dans leur code (distances photogéométriques de Bailer-Jones et al.
   2021, demi-intervalle de distance utilisé comme erreur en temps, tolérance de 0,1 an,
   noms résolus par CDS Sesame), puis comparaison des identifiants avec la table publiée.
   **Réussie le 18 décembre 2026** (code au commit `b0630dc`) : 217 cibles SN 1987A sur
   217, 119 sur 119 pour SN 1572 et 8 sur 8 pour SN 1054, toutes avec les identifiants
   publiés ; SN 1604 donne 119 cibles pour 121 publiées (−1,7 %), 116 en commun, 5
   seulement publiées et 3 trouvées seulement ici. La commande sort avec le code 4 car
   les ensembles ne sont pas identiques ; les critères de réussite du pré-enregistrement
   (5 % sur les effectifs, 95 % des identifiants SN 1987A) sont remplis. Le serveur
   VizieR du CDS répondait 404 ce jour-là, la table publiée a donc été lue sur le miroir
   VizieR vizier.cfa.harvard.edu.
6. [Pré-enregistrement](seti-ellipsoid-pre-registration.md) version 1 de ce volet,
   archivé avant de récupérer la moindre courbe de lumière DR4 d'une cible. Figé le
   18 décembre 2026 avec la version 0.12.0. La version 2, figée le même jour avec la
   version 0.13.1 avant toute courbe de lumière DR4, tire 500 cibles au hasard et partage
   un seul réservoir d'environ 2 000 étoiles appariées : les 72 308 cibles DR4 avec
   jusqu'à 200 étoiles appariées chacune dépassaient ce que l'archive peut servir.
7. Analyse DR4 de SN 1987A pré-enregistrée (version 2 : aucun événement exploratoire).
   Dans l'ordre : le module pur `ellipsoid_decision` (règle de signalement, taux nul, test de
   population, efficacité d'injection et limites supérieures du pré-enregistrement) ; la
   sélection des étoiles appariées et la commande d'analyse ; un passage sur les étoiles
   appariées seules, puis une version ; les cibles, analysées une seule fois avec cette
   version.

   Deux choix d'implémentation sur des points que le pré-enregistrement laisse ouverts,
   approuvés par l'auteur le 18 décembre 2026 avant de récupérer la moindre courbe de
   lumière DR4 d'une étoile appariée ou d'une cible : une courbe injectée compte comme
   retrouvée quand elle est signalée pour au moins une statistique ; et le signal injecté
   commence à une date tirée d'une loi normale de σ égal à la moitié de la demi-largeur de
   la fenêtre (le σ propre de la date de croisement), tronquée à la fenêtre de croisement,
   pour que le contrôle de stabilité à deux graines teste la dépendance à la vraie date,
   inconnue.

   Réservoir apparié de la version 2 (`seti-pool`) : il est tiré pour les 500 premières
   cibles de l'ordre pré-enregistré, avant toute courbe de lumière de cible ; une cible
   écartée ensuite par les règles de qualité est remplacée par la suivante, dont les 4
   étoiles appariées sont tirées à ce moment-là, avec le même générateur. Les candidates
   d'une cible sont les 200 premières étoiles compatibles dans l'ordre `random_index` de
   l'archive, puis mélangées par le générateur ; au plus 12 sont récupérées par cible, si
   bien qu'une cible dont les candidates échouent presque toutes aux règles de qualité
   reçoit moins d'étoiles, ce qui est signalé. Les pseudo-cibles sans aucune fenêtre
   placebo ne peuvent pas être signalées et sont laissées hors du critère du taux nul.

## Pièges

- Gaia échantillonne irrégulièrement selon sa loi de balayage : une date de croisement
  proche d'un trou ou d'un bord de fenêtre laisse trop peu d'époques d'un côté (Nilipour et
  al. 2023, section 6). Le pré-enregistrement fixe un nombre minimal d'époques par côté.
- Beaucoup de cibles et plusieurs statistiques : la significativité de toute cible est
  corrigée du nombre de cibles et de statistiques explorées.
- Les changements d'étalonnage de Gaia au cours de la mission pourraient imiter une marche
  à une date ; les étoiles appariées coupées à la même date les contrôlent.
- Une date de croisement suppose une réponse immédiate. Une réponse différée place
  l'étoile à l'intérieur de l'ellipsoïde, hors de notre fenêtre (Nilipour et al. 2023,
  section 3) ; un résultat nul ne dit rien des émetteurs différés.
- DR4 pèse environ 400 To : interroger des sous-ensembles et les mettre en cache.

## Résultat attendu

Soit des cibles méritant un suivi avec un autre instrument, soit une limite supérieure sur
la fraction d'étoiles émettant un signal optique détectable synchronisé avec SN 1987A.
Nilipour et al. (2023) ont obtenu 0,47 % sur 779 systèmes DR3 avec un intervalle de
Poisson unilatéral à 95 % (Gehrels 1986, ApJ 303, 336) et une probabilité de détection
supposée de 50 % ; DR4 remplace cette probabilité supposée par une efficacité d'injection
mesurée.
