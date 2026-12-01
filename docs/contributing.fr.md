# Contribuer

1. Installer [uv](https://docs.astral.sh/uv/), puis `uv sync --all-groups` et
   `uv run pre-commit install`.
2. Créer une branche nommée `<type>/<description-courte>` (par exemple
   `feat/control-sample`).
3. Lancer les mêmes vérifications que la CI : `uv run poe check` et `uv run poe docs-build`.
4. Ouvrir une pull request dont le titre suit les
   [Conventional Commits](https://www.conventionalcommits.org/) ; elle est fusionnée en
   squash.
5. Mettre à jour la documentation anglaise et son miroir français (`page.fr.md`) dans la
   même PR.

Chaque choix structurant fait l'objet d'une courte décision dans `docs/decisions/`.
