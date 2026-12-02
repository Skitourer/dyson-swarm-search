# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>cibles publiées] --> adql[adql.py<br>constructeurs de requêtes]
    adql --> archive[archive.py<br>archive Gaia + cache Parquet]
    archive --> epoch[epoch_photometry.py<br>format long vers courbe de lumière]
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
| `epoch_photometry` | Pivot des lignes Gaia DataLink en G, BP, RP simultanés | oui |
| `control_sample` | Étoiles témoins appariées sans excès infrarouge, p-valeurs empiriques | oui |
| `adql` | Chaînes ADQL validées | oui |
| `config` | Variables d'environnement | lit l'environnement |
| `archive` | Gaia TAP et DataLink via astroquery, cache Parquet | réseau, fichiers |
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
0,001, assez pour 7 candidats × 5 statistiques après correction de Bonferroni. Dans DR3,
les étoiles témoins calmes n'ont pas de photométrie par époque : la commande devient utile
avec DR4.
