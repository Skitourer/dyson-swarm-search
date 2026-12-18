# Paramètres du dépôt

`scripts/apply_repo_settings.py` applique les paramètres GitHub standard des conventions du
projet. Il est idempotent : on peut le relancer après toute modification manuelle.

## Lancer

Sur un ordinateur où la [CLI GitHub](https://cli.github.com/) est installée et connectée
avec un compte administrateur du dépôt :

```bash
gh auth login
uv run poe repo-settings --dry-run   # liste les étapes
uv run poe repo-settings             # les applique
```

Utiliser `--repo propriétaire/nom` pour un autre dépôt. Les sessions d'agent dans le cloud
ne peuvent pas le lancer : leur proxy GitHub refuse les modifications de paramètres.

## Ce qu'il règle

| Domaine | Paramètre |
|---|---|
| Pull requests | Fusion squash uniquement, titre de la PR comme titre de commit ; branches fusionnées supprimées |
| Fonctionnalités | Wiki, Projects et Discussions désactivés |
| Sécurité | Alertes et mises à jour de sécurité Dependabot ; secret scanning avec push protection ; signalement privé de vulnérabilités |
| Actions | Jeton des workflows en lecture seule ; Actions ne peut ni créer ni approuver de pull requests |
| Pages | Publiées par le workflow Docs |
| Ruleset `Protect main` | Pull request obligatoire, squash uniquement ; checks requis `Lint, type check and test`, `Secret scan`, `analyze` ; historique linéaire ; ni force push ni suppression ; les administrateurs ne peuvent passer outre qu'au travers d'une pull request |

## GitHub App de publication

Actions ne peut pas créer de pull requests : release-please ouvre donc sa PR de version avec
un jeton de la GitHub App dédiée `skitourer-publication` (conventions, section 10). Une PR
ouverte par l'App déclenche aussi la CI, contrairement à une PR ouverte avec le jeton du
workflow. Configuration, une seule fois :

1. Installer l'App sur le dépôt : GitHub → Settings → Applications → l'App →
   *Configure* → *Only select repositories*. Elle doit avoir l'accès en lecture et écriture
   au code, aux issues et aux pull requests.
2. Dans les réglages de l'App (Settings → Developer settings → GitHub Apps → l'App), noter
   l'*App ID* de l'onglet *General* et générer une clé dans *Credentials* → *Key pairs*.
3. Enregistrer les deux dans le dépôt, puis supprimer le fichier de clé téléchargé (une
   nouvelle clé peut être générée à tout moment) :

    ```bash
    gh variable set RELEASE_APP_ID --body <App ID> --repo Skitourer/gaia-technosignatures
    gh secret set RELEASE_APP_PRIVATE_KEY --repo Skitourer/gaia-technosignatures < key.pem
    ```

    Dans PowerShell, passer la clé par un pipe :
    `Get-Content -Raw key.pem | gh secret set RELEASE_APP_PRIVATE_KEY --repo Skitourer/gaia-technosignatures`.

## Archivage Zenodo

Chaque release GitHub est archivée sur Zenodo avec un DOI, ce qui fige le
pré-enregistrement avec le code. Les métadonnées viennent de `.zenodo.json`. Réglage unique,
avec le compte du propriétaire :

1. Se connecter à [zenodo.org](https://zenodo.org) avec GitHub.
2. Ouvrir *Account → GitHub*, cliquer *Sync now* et activer `Skitourer/gaia-technosignatures`.
3. Publier la release suivante : Zenodo l'archive et attribue un DOI en quelques minutes.
   Les releases publiées avant l'activation ne sont pas archivées.
