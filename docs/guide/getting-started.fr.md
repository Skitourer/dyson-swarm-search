# Prise en main

## Installer

Nécessite [uv](https://docs.astral.sh/uv/) ; il installe lui-même la version de Python
épinglée.

```bash
git clone https://github.com/Skitourer/gaia-technosignatures.git
cd gaia-technosignatures
uv sync --all-groups
```

## Configurer

Définir les variables dans le shell, ou copier `.env.example` en `.env` et le passer à
chaque commande : `uv run --env-file .env dyson-swarm-search …`.

| Variable | Défaut | Signification |
|---|---|---|
| `DSS_DATA_DIR` | `data` | Dossier de cache des résultats de requêtes et des courbes de lumière |
| `DSS_GAIA_SCHEMA` | `gaiadr3` | Schéma de l'archive Gaia, `gaiadr3` ou `gaiadr4` ; avec `gaiadr4`, chaque candidat est d'abord rattaché à sa source DR4 |
| `DSS_MAX_EPOCH_DOWNLOADS` | `2000` | Nombre maximal de courbes de lumière qu'une commande peut télécharger ; au-delà, elle refuse de démarrer |
| `DSS_GAIA_USER`, `DSS_GAIA_PASSWORD` | vide | [Compte de l'archive Gaia](https://www.cosmos.esa.int/web/gaia-users/register) facultatif ; définir les deux ou aucun |

Les utilisateurs anonymes partagent une seule file de travaux, que l'archive ferme quand
elle est chargée (HTTP 429, comme le jour de sortie de DR4) ; avec un compte, les travaux
passent dans votre propre file. Garder le mot de passe dans `.env`, ignoré par git.

## Lancer

```bash
uv run dyson-swarm-search candidates            # candidats publiés A à J
uv run dyson-swarm-search identifiers D I       # identifiants DR3 vers DR4 (gaiadr4)
uv run dyson-swarm-search query D I             # photométrie Gaia + AllWISE
uv run dyson-swarm-search fetch-light-curves D I
uv run dyson-swarm-search score D I             # statistiques de variabilité
uv run dyson-swarm-search control D I           # p-valeurs face aux étoiles témoins
uv run dyson-swarm-search robustness D I        # idem, tolérances divisées et doublées
uv run dyson-swarm-search negative-control A    # faux positifs des étoiles témoins seules
uv run dyson-swarm-search positive-controls     # variables connues, ordre attendu
uv run dyson-swarm-search injection-recovery D  # efficacité de détection d'essaims simulés
uv run dyson-swarm-search mie-color-slope       # rapport BP/RP des grains de silicate
```

Sans étiquettes, `query`, `fetch-light-curves`, `score` et `control` utilisent les candidats dont
l'excès infrarouge n'est pas encore expliqué par une source d'arrière-plan. Les
téléchargements sont mis en cache : une seconde exécution lit les fichiers Parquet de
`DSS_DATA_DIR` au lieu de l'archive.

!!! note "Gaia DR3"
    Dans DR3, la photométrie par époque n'existe que pour les sources classées variables :
    la plupart des candidats n'en ont donc pas. C'est normal : DR4 la publie pour toutes
    les sources.

!!! note "Gaia DR4"
    Avec `DSS_GAIA_SCHEMA=gaiadr4`, un candidat dont la source DR3 est fusionnée,
    scindée ou absente dans DR4 est signalé et n'est pas noté ; `identifiers` donne le
    statut de chacun. `positive-controls` utilise toujours les variables de Gaia DR3
    prévues par le pré-enregistrement.

## Ellipsoïde SETI

Le second volet ([plan](../technical/seti-ellipsoid-plan.md)) commence par lister les
étoiles dont la date de croisement de SN 1987A ± 2σ tombe dans une fenêtre de collecte
de Gaia :

```bash
DSS_GAIA_SCHEMA=gaiadr4 uv run dyson-swarm-search ellipsoid-targets            # fenêtre DR4
DSS_GAIA_SCHEMA=gaiadr3 uv run dyson-swarm-search ellipsoid-targets --window dr3
```

La requête à l'archive garde les parallaxes au-delà de 10σ et les délais dans la
fenêtre ; les dates de croisement et la règle ± 2σ sont calculées en local. La table est
écrite dans `DSS_DATA_DIR/results/ellipsoid-targets-<fenêtre>-<heure>.csv`. La requête
parcourt toute la table `gaia_source` et peut être longue : un compte de l'archive Gaia
(`DSS_GAIA_USER`) évite la file anonyme.

Pour vérifier la géométrie sur les 465 cibles Gaia DR3 de Nilipour et al. 2023 :

```bash
DSS_GAIA_SCHEMA=gaiadr3 uv run dyson-swarm-search replicate-nilipour
```

La commande résout les noms des quatre supernovae avec CDS Sesame, télécharge une fois
leur table publiée depuis VizieR (J/AJ/166/79), affiche l'effectif par supernova à côté de
la valeur publiée et le recouvrement des identifiants, et sort avec le code 4 si les deux
ensembles diffèrent.

Pour tirer le réservoir apparié du pré-enregistrement SETI (version 2) et vérifier son taux
nul, sans jamais récupérer la courbe de lumière d'une cible (environ 2 000 courbes de
lumière, une journée de téléchargements qui reprennent depuis le cache) :

```bash
DSS_GAIA_SCHEMA=gaiadr4 uv run dyson-swarm-search seti-pool --null-rate
```

La commande sort avec le code 4 si le critère du taux nul n'est pas rempli.

## Champs du signal Wow!

Volet exploratoire (ADR 0007) : étoiles Gaia DR3 des deux champs du signal Wow! de 1977,
leur profil de rougissement et leurs distances cibles d'ellipsoïde SETI pour les
supernovae et novae historiques ([plan](../technical/wow-signal-plan.md)) :

```bash
uv run dyson-swarm-search wow-fields
DSS_GAIA_TAP=gavo uv run dyson-swarm-search wow-fields  # quand l'archive ESA est en panne
```

Les paramètres XP et la carte Bayestar viennent toujours du service du GAVO. La table est
écrite dans `DSS_DATA_DIR/results/wow-fields-<heure>.csv`.

## Stockage

Les courbes de lumière sont mises en cache en Parquet compressé, quelques dizaines de kilooctets chacune (estimation) :
les 300 témoins positifs occupent quelques mégaoctets, un échantillon témoin complet
(5 candidats viables × 1 000 étoiles) quelques centaines. Les commandes affichent la taille du cache
et refusent de télécharger plus de courbes que `DSS_MAX_EPOCH_DOWNLOADS`. Pour les gros
calculs, faire pointer `DSS_DATA_DIR` vers un disque de données, par exemple
`DSS_DATA_DIR=D:/dyson-swarm-search-data`. Le cache peut être supprimé à tout moment : tout
son contenu peut être retéléchargé.
