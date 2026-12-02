# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>cibles publiées] --> adql[adql.py<br>constructeurs de requêtes]
    adql --> archive[archive.py<br>archive Gaia + cache Parquet]
    archive --> epoch[epoch_photometry.py<br>format long vers courbe de lumière]
    epoch --> variability[variability.py<br>statistiques]
    sed[sed.py<br>modèle SED de l'essaim] -.-> ranking[(classement, étape suivante)]
    variability --> control[control_sample.py<br>étoiles appariées, percentiles]
    adql --> control
    control --> ranking
    cli[cli.py] --> archive
```

| Module | Rôle | Pur |
|---|---|---|
| `candidates` | Candidats publiés et verdicts de contamination | oui |
| `sed` | Distribution spectrale d'énergie étoile plus essaim (Wright et al. 2014) | oui |
| `variability` | Statistiques de courbe de lumière | oui |
| `epoch_photometry` | Pivot des lignes Gaia DataLink en G, BP, RP simultanés | oui |
| `control_sample` | Étoiles de contrôle appariées sans excès infrarouge, rangs percentiles | oui |
| `adql` | Chaînes ADQL validées | oui |
| `config` | Variables d'environnement | lit l'environnement |
| `archive` | Gaia TAP et DataLink via astroquery, cache Parquet | réseau, fichiers |
| `cli` | Ligne de commande | orchestration |

Les modules purs portent la science et concentrent les tests ; `archive` est testé avec des
substituts, jamais avec le réseau.

## Échantillon de contrôle

`control` exprime chaque statistique d'un candidat en percentile de la même statistique
sur des étoiles appariées (plan de recherche, étape 2) :

1. `control_pool_query` récupère jusqu'à 5 000 étoiles autour du candidat, avec les
   coupures de qualité de la recherche de candidats (RUWE ≤ 1,4, parallaxe sur erreur > 10,
   détection en W3 et W4), dans l'ordre de `random_index`.
2. `select_control_sample` garde les étoiles dans toutes les tolérances et sans excès
   infrarouge, les plus proches d'abord, jusqu'à `--size` (100 par défaut).
3. Chaque statistique du candidat devient le pourcentage d'étoiles de contrôle qui lui
   sont inférieures ou égales.

| Grandeur | Tolérance | Pourquoi |
|---|---|---|
| Magnitude G | ± 0,5 mag | bruit de photons à environ 26 % près (Riello et al. 2021) |
| BP − RP | ± 0,2 mag | sous-classes spectrales voisines (Pecaut & Mamajek 2013) |
| Distance | ± 20 % | magnitude absolue et taille du lobe WISE en ua similaires |
| Position | cône de 10° | échantillonnage de la loi de balayage Gaia similaire (Prusti et al. 2016) |
| Excès infrarouge | W1 − W3 ou W1 − W4 au-dessus de la médiane des étoiles appariées de 3 σ robustes | exclues |

Les tolérances sont des choix de conception à figer lors du pré-enregistrement (validation
scientifique, étape 2). Dans DR3, les étoiles de contrôle calmes n'ont pas de photométrie
par époque : la commande devient utile avec DR4.
