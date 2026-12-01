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

!!! note "release-please"
    Comme Actions ne peut pas créer de pull requests, release-please reste inactif tant
    qu'une GitHub App dédiée n'est pas configurée (conventions, section 10).
