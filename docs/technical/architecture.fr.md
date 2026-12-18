# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>cibles publiées] --> adql[adql.py<br>constructeurs de requêtes]
    adql --> archive[archive.py<br>archive Gaia + cache Parquet]
    archive --> epoch[epoch_photometry.py<br>transits vers courbe de lumière]
    epoch --> variability[variability.py<br>statistiques]
    sed[sed.py<br>modèle SED de l'essaim] -.-> ranking[(classement, étape suivante)]
    variability --> control[control_sample.py<br>étoiles témoins, p-valeurs]
    adql --> control
    control --> ranking
    cli[cli.py] --> archive
```

| Module | Rôle | Pur |
|---|---|---|
| `candidates` | Candidats publiés et verdicts de contamination | oui |
| `sed` | Distribution spectrale d'énergie étoile plus essaim (Wright et al. 2014) | oui |
| `variability` | Statistiques de courbe de lumière | oui |
| `epoch_photometry` | Transits Gaia DataLink en G, BP, RP simultanés | oui |
| `identifiers` | Correspondance des sources Gaia DR3 et DR4 | oui |
| `mie` | Extinction de Mie des grains et leur rapport d'assombrissement BP/RP | oui |
| `control_sample` | Étoiles témoins appariées sans excès infrarouge, p-valeurs empiriques | oui |
| `positive_controls` | Classes de variables connues et leur ordre attendu | oui |
| `injection` | Occultations d'essaim simulées et efficacité de détection | oui |
| `verdict` | Règle de décision pré-enregistrée et témoin négatif | oui |
| `adql` | Chaînes ADQL validées | oui |
| `ellipsoid` | Dates de croisement de l'ellipsoïde SETI, leur incertitude et la règle de fenêtre ([plan](seti-ellipsoid-plan.md)) ; `adql.ellipsoid_targets_query` présélectionne les étoiles dans l'archive | oui |
| `change_point` | Changement de la courbe de lumière à une date de croisement face aux dates placebo et aux étoiles appariées ; injection de marches, d'impulsions et de gabarits | oui |
| `replication` | Règle et constantes de Nilipour et al. 2023 pour la réplication DR3 | oui |
| `wow_signal` | Champs du signal Wow!, ellipsoïde SETI inverse, probabilité de hasard, profils de rougissement ([plan](wow-signal-plan.md)) | oui |
| `config` | Variables d'environnement | lit l'environnement |
| `archive` | Gaia TAP et DataLink via astroquery, TAP du GAVO (amendement de l'ADR 0002), tables VizieR et résolution de noms CDS, cache Parquet | réseau, fichiers |
| `progress` | Barres d'avancement des longs téléchargements et calculs, avec le temps restant | écrit sur stderr |
| `cli` | Ligne de commande | orchestration |

Les modules purs portent la science et concentrent les tests ; `archive` est testé avec des
substituts, jamais avec le réseau.

## Échantillon témoin

`control` compare chaque statistique d'un candidat à la même statistique sur des étoiles
appariées (plan de recherche, étape 2) :

1. `control_pool_query` récupère jusqu'à 20 000 étoiles proches du candidat en G, couleur,
   nombre d'observations G et latitude écliptique. Elles passent la sélection des
   candidats (≤ 300 pc, parallaxe sur erreur > 10, RUWE ≤ 1,4) et n'exigent qu'une
   détection en W1, dans l'ordre de `random_index`.
2. `select_control_sample` garde les étoiles dans toutes les tolérances, au même
   encombrement et sans excès infrarouge, les plus proches d'abord, jusqu'à `--size`
   (1 000 par défaut).
3. Chaque statistique devient une p-valeur empirique (k + 1)/(N + 1) : la fraction
   d'étoiles témoins au moins aussi « essaim » (assombrissement fort, dominé par les creux,
   fréquent, gris, apériodique).

| Grandeur | Tolérance | Pourquoi |
|---|---|---|
| Magnitude G | ± 0,5 mag | bruit de photons à environ 26 % près (Riello et al. 2021) |
| BP − RP | ± 0,2 mag | sous-classes spectrales voisines (Pecaut & Mamajek 2013) |
| Nombre d'observations G | ± 20 % | même nombre d'époques (loi de balayage Gaia, Prusti et al. 2016) |
| Latitude écliptique | ± 5° | même espacement temporel des époques |
| Facteur d'excès BP/RP corrigé C* | ± 1 σ(G) | même encombrement, donc même contamination BP/RP (Riello et al. 2021) |

**Excès infrarouge.** AllWISE donne une magnitude sans erreur quand une bande n'est pas
détectée : c'est alors une limite supérieure à 95 %. Une bande W3 ou W4 détectée ne doit
pas dépasser la médiane de W1 − W3 ou W1 − W4 des étoiles appariées de plus de 3 σ, en
combinant leur dispersion robuste et les erreurs propres de l'étoile. Une non-détection
garde l'étoile : à magnitude appariée, elle exclut un excès aussi brillant que celui d'un
candidat détecté. Exiger des détections en W3 et W4 garderait surtout des étoiles à excès.
Les sources étendues et les drapeaux d'artefact sur une bande détectée sont exclus.

Les tolérances sont des choix de conception figés au pré-enregistrement et vérifiés avec
`--tolerance-scale 0.5` et `2`. Avec 1 000 étoiles, la plus petite p-valeur vaut environ
0,001, assez pour 5 candidats viables × 5 statistiques après correction de Bonferroni. Dans DR3,
les étoiles témoins calmes n'ont pas de photométrie par époque : la commande devient utile
avec DR4.

## Gaia DR4

Avec `DSS_GAIA_SCHEMA=gaiadr4` :

- **Identifiants.** Les candidats sont publiés avec des identifiants DR3. `identifiers`
  lit `gaiadr4.dr3_neighbourhood` et ne garde un candidat que si sa source DR3 a
  exactement une correspondance DR4 probable, qui ne correspond à aucune autre source DR3
  (`unchanged` ou `renamed`) ; une source `split` (scindée), `merged` (fusionnée) ou
  `missing` (absente) est signalée et n'est pas notée (pré-enregistrement, Cibles). Toutes
  les commandes sur les candidats appliquent cette correspondance.
- **AllWISE.** DR4 n'a pas de correspondance avec AllWISE : une source DR4 passe par sa
  correspondance DR3 probable puis par la correspondance de DR3 ; une source avec deux
  correspondances DR3 probables est écartée. Le facteur d'excès BP/RP est recalculé à
  partir des flux moyens ([ADR 0004](../decisions/0004-dr4-allwise-through-dr3.md)).
- **Photométrie par époque.** DataLink sert la structure `DATAMODEL_STANDARD`, une ligne
  par transit. Un transit est écarté quand tous ses flux AF ont été rejetés (`g_n_obs` = 0)
  ou quand BP ou RP a été exclu de la photométrie moyenne par le préfiltrage (bit 6 de
  `phot_ccd_proc_flags`), l'équivalent DR4 de `rejected_by_photometry` dans DR3. Le rejet
  des valeurs aberrantes (bit 7) est volontairement ignoré : un creux profond en est une.
- **Les témoins positifs** restent les variables de Gaia DR3 du pré-enregistrement.

## Témoins positifs

`positive-controls` note des variables Gaia DR3 de nature connue (validation scientifique,
étape 3) : des sous-ensembles aléatoires (`--per-class`, 100 par défaut) de binaires à
éclipses (`vari_eclipsing_binary`), d'étoiles tachées en rotation
(`vari_rotation_modulation`) et d'objets stellaires jeunes (`vari_classifier_result`,
classe `YSO`), plus l'étoile de Boyajian trouvée par recherche conique. Elle vérifie des
ordres entre médianes de classes (moyennes pour `dip_fraction`) qui découlent de
l'hypothèse de travail et ne demandent aucun seuil :

| Prédiction | Statistique |
|---|---|
| Éclipses plus dominées par les creux que la modulation par taches | `dimming_asymmetry` |
| Éclipses assombrissant plus d'époques que la modulation par taches | `dip_fraction` |
| Objets stellaires jeunes moins périodiques que les binaires à éclipses | `periodicity_power` |
| Assombrissement par la poussière des objets stellaires jeunes plus rouge que les éclipses | `dip_color_slope` |

Une prédiction réussit quand elle tient dans au moins 95 % de 1 000 rééchantillonnages
bootstrap des classes (pré-enregistrement), pour ne pas reposer sur quelques étoiles. La
version 3 du pré-enregistrement compare les fractions de creux par leurs moyennes, car la
plupart des binaires à éclipses ne montrent aucun creux avec l'échantillonnage épars de
Gaia, et a retiré la comparaison de périodicité avec les étoiles tachées, dont les
amplitudes et nombres de transits diffèrent trop.
L'étoile de Boyajian réussit quand ses creux échouent au test de gris de la règle de
décision.

## Règle de décision

`control` affiche, pour chaque candidat, les p-valeurs, l'intervalle bootstrap à 95 % de la
pente de couleur des creux et le verdict du pré-enregistrement (module `verdict`) :

| Verdict | Signification |
|---|---|
| `not_tested` | moins de 500 étoiles témoins : aucune p-valeur ne peut atteindre α/5 |
| `quiet` | aucune statistique de p ≤ α/5 (α = 0,01) |
| `variable` | au moins une statistique de p ≤ α/5 |
| `grey_dimming` | variable, creux dominants et fréquents (p ≤ 0,05), pas plus périodique que 95 % des témoins, et intervalle de pente contenant 1 et sous la valeur interstellaire 1,7 |

Un assombrissement gris est ce que montrerait un essaim, mais aussi une poussière de grains
de plus d'un micron environ (Bredall et al. 2020, MNRAS 496, 3257) : il n'exclut que les
petits grains. Une seconde ligne donne le témoin négatif : la fraction d'étoiles témoins
trouvées variables face aux autres, qui ne doit pas dépasser α plus trois écarts-types
binomiaux. `negative-control` calcule la même ligne à partir du même échantillon témoin
sans charger la courbe de lumière du candidat : ce critère pré-enregistré peut ainsi être
vérifié avant la notation des candidats.

`robustness` refait la même comparaison avec toutes les tolérances divisées et doublées, et
ne déclare un candidat robuste que si son verdict est identique aux trois échelles
(pré-enregistrement). Ces commandes, `positive-controls` et `injection-recovery`
enregistrent leurs résultats dans des fichiers CSV horodatés de `data/results/`, avec la
version du code, le schéma Gaia et l'heure sur chaque ligne.

Les courbes de lumière sont demandées une source à la fois, sans requêtes en parallèle,
comme le conseille l'archive tant que son serveur DataLink est surchargé (Gaia Bulletin
n° 12, décembre 2026). Chaque courbe est mise en cache dès son arrivée : une relance après
un échec reprend là où elle s'était arrêtée, et la commande affiche combien de courbes
ont été téléchargées.

Les longs téléchargements et calculs affichent une barre d'avancement sur stderr avec le
temps restant estimé : redessinée sur place dans un terminal (au plus cinq fois par
seconde), une ligne tous les 5 % du travail (et au moins tous les 25 éléments) dans un
fichier journal. Le scoring compte les courbes de lumière à mesure qu'elles reviennent
des processus de calcul, si bien que la barre ne coûte aucun temps de calcul ;
`injection-recovery` compte les courbes sans injection et chaque swarm de la grille.

Quand l'archive est surchargée (HTTP 429 ou erreur de passerelle 5xx) ou coupe la
connexion, les requêtes et téléchargements sont relancés après 30, 60, 120, 240 et 480 s
avant d'abandonner. Les autres échecs de l'archive, comme une erreur HTTP 500 ou la page
HTML envoyée par le serveur de données pendant une maintenance, ne sont pas relancés. Tout
échec de l'archive termine la commande avec le code de sortie 3 et un message d'une ligne,
sans trace d'appels ; rien n'est mis en cache, la commande peut donc être relancée plus
tard.

## Injection et récupération

`injection-recovery LABEL` injecte des essaims simulés dans les étoiles témoins d'un
candidat et mesure la fraction détectée (plan de recherche, étape 3).

- **Modèle d'essaim.** Des éléments opaques, masquant chacun une fraction *a* du disque
  stellaire, passent indépendamment sur la ligne de visée et y restent le temps d'une
  traversée fixé par la vitesse képlérienne (rayon, masse de l'étoile et orbite en
  options ; 0,3 R☉, 0,3 M☉, 0,1 ua par défaut). Le nombre d'éléments devant l'étoile suit
  une loi de Poisson de moyenne γ / *a* : pour de petits éléments, la fraction masquée
  moyenne vaut la fraction de couverture γ. Des époques proches partagent des éléments,
  donc les paires Gaia à 106 minutes sont corrélées comme il se doit. L'assombrissement est
  gris ; l'assombrissement centre-bord est négligé.
- **Détection.** La même règle que l'échantillon témoin : une statistique de p-valeur
  empirique au plus α / 5 face aux étoiles non injectées (α = 0,01 par défaut), chaque
  étoile n'étant comparée qu'aux autres.
- **Grille.** γ de 0,001 à 0,3 et *a* de 10⁻⁴ à 10. De nombreux petits éléments donnent un
  assombrissement constant que la variabilité ne peut pas détecter ; de rares grands
  éléments donnent des creux profonds.

La notation coûte environ 0,2 s par courbe de lumière, surtout le périodogramme de
Lomb-Scargle exact (somme directe compilée d'astropy). `--workers` (tous les processeurs
par défaut) note les courbes dans un groupe de processus ; les injections sont tirées
avant, donc la grille ne dépend pas du nombre de processus. La grille est tirée deux
fois, avec `--seed` et la graine suivante, pour vérifier les critères pré-enregistrés : les
deux grilles diffèrent d'au plus 0,05, et l'efficacité ne baisse jamais de plus de 0,05
quand la fraction de couverture augmente. Les cases marquées `*` (efficacité ≥ 0,95) sont
les essaims exclus si le candidat est calme. Sur 20 processeurs, les deux grilles sur
1 000 étoiles témoins prennent une vingtaine de minutes.

## Pente de couleur de Mie

`mie-color-slope` calcule la pente de couleur des creux ΔBP/ΔRP de grains sphériques de
silicate astronomique de Draine 2003 en fonction de leur rayon ([ADR 0005](../decisions/0005-mie-colour-slope.md)).
Pour un creux bien moins profond que l'étoile, la baisse en magnitude dans une bande est
proportionnelle à Q_ext moyenné sur la bande, pondéré par la bande passante et le flux de
photons de l'étoile (un corps noir, 3000 et 6000 K par défaut). Les bandes passantes sont
celles, officielles, de Gaia DR4 (Evans et al. 2026, A&A ; Montegriffo et al. 2026, A&A),
car des bandes de versions différentes ne sont pas comparables. Hors de la règle de
décision pré-enregistrée.

| Rayon (µm) | 0,01 | 0,1 | 0,32 | 0,46 | 1 | ≥ 1,2 |
|---|---|---|---|---|---|---|
| ΔBP/ΔRP (3000 K) | 1,40 | 3,03 | 1,04 | 0,64 | 0,87 | 0,96–0,99 |

Les grains à partir d'environ 1,2 µm sont gris à 0,05 près. Une taille unique passe aussi
par 1 vers 0,3 µm et assombrit davantage RP que BP vers 0,4–1 µm ; une distribution de
tailles lisserait ces résonances. Une pente grise exclut donc les petits grains et une
poussière de type interstellaire, pas toutes les populations de grains.

### Distribution de tailles

`mie-color-slope --size-distribution` remplace la taille unique par la loi de puissance de
Mathis, Rumpl & Nordsieck 1977, dn/da ∝ a^-3,5, plus petits grains 0,005 µm (telle que
rappelée par Weingartner & Draine 2001, ApJ 548, 296, éq. 1). Les résultats convergent à
0,003 près avec 48 rayons par décade.

| Plus gros grains a_max (µm), a_min = 0,005 | 0,01 | 0,1 | 0,25 | 1 | 10 |
|---|---|---|---|---|---|
| ΔBP/ΔRP (3000 K) | 1,39 | 2,45 | 2,07 | 1,29 | 1,21 |

| Plus petits grains a_min (µm), a_max = 10 | 0,01 | 0,1 | 0,2 | 0,3 | 1 |
|---|---|---|---|---|---|
| ΔBP/ΔRP (3000 K) | 1,21 | 1,17 | 1,00 | 0,90 | 0,97 |

Avec cette loi, les petits grains dominent l'extinction : le rapport reste au-dessus de 1,15
tant que des grains de 0,1 µm ou moins sont présents, quels que soient les plus gros. Sans
grains de moins de 0,2 µm environ, il reste à 0,1 près de 1. Une pente de couleur grise
exclut donc une poussière contenant de petits grains, pas une poussière faite uniquement de
grains de plus de quelques dixièmes de micron. Il s'agit de grains de silicate pur ; la
poussière interstellaire contient aussi des grains carbonés, donc la valeur pour
a_max = 0,25 µm n'a pas à retrouver le 1,7 interstellaire observé.
