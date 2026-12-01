# Architecture

```mermaid
flowchart LR
    candidates[candidates.py<br>cibles publiées] --> adql[adql.py<br>constructeurs de requêtes]
    adql --> archive[archive.py<br>archive Gaia + cache Parquet]
    archive --> epoch[epoch_photometry.py<br>format long vers courbe de lumière]
    epoch --> variability[variability.py<br>statistiques]
    sed[sed.py<br>modèle SED de l'essaim] -.-> ranking[(classement, étape suivante)]
    variability --> ranking
    cli[cli.py] --> archive
```

| Module | Rôle | Pur |
|---|---|---|
| `candidates` | Candidats publiés et verdicts de contamination | oui |
| `sed` | Distribution spectrale d'énergie étoile plus essaim (Wright et al. 2014) | oui |
| `variability` | Statistiques de courbe de lumière | oui |
| `epoch_photometry` | Pivot des lignes Gaia DataLink en G, BP, RP simultanés | oui |
| `adql` | Chaînes ADQL validées | oui |
| `config` | Variables d'environnement | lit l'environnement |
| `archive` | Gaia TAP et DataLink via astroquery, cache Parquet | réseau, fichiers |
| `cli` | Ligne de commande | orchestration |

Les modules purs portent la science et concentrent les tests ; `archive` est testé avec des
substituts, jamais avec le réseau.
