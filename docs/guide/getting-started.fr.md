# Prise en main

## Installer

Nécessite [uv](https://docs.astral.sh/uv/) ; il installe lui-même la version de Python
épinglée.

```bash
git clone https://github.com/Skitourer/dyson-swarm-search.git
cd dyson-swarm-search
uv sync --all-groups
```

## Configurer

Copier `.env.example` en `.env` ou définir les variables dans le shell :

| Variable | Défaut | Signification |
|---|---|---|
| `DSS_DATA_DIR` | `data` | Dossier de cache des résultats de requêtes et des courbes de lumière |
| `DSS_GAIA_SCHEMA` | `gaiadr3` | Schéma de l'archive Gaia ; passer à `gaiadr4` dès que DR4 est public |

## Lancer

```bash
uv run dyson-swarm-search candidates            # candidats publiés A à J
uv run dyson-swarm-search query D I             # photométrie Gaia + AllWISE
uv run dyson-swarm-search fetch-light-curves D I
uv run dyson-swarm-search score D I             # statistiques de variabilité
uv run dyson-swarm-search control D I           # percentiles face aux étoiles appariées
```

Sans étiquettes, `query`, `fetch-light-curves`, `score` et `control` utilisent les candidats dont
l'excès infrarouge n'est pas encore expliqué par une source d'arrière-plan. Les
téléchargements sont mis en cache : une seconde exécution lit les fichiers Parquet de
`DSS_DATA_DIR` au lieu de l'archive.

!!! note "Gaia DR3"
    Dans DR3, la photométrie par époque n'existe que pour les sources classées variables :
    la plupart des candidats n'en ont donc pas. C'est normal : DR4 la publie pour toutes
    les sources.
