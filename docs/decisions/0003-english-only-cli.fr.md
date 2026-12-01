# ADR 0003 : sortie en ligne de commande en anglais uniquement

- **Contexte** : AGENTS.md impose de placer les textes destinés aux utilisateurs dans des
  ressources de traduction. Ce projet n'affiche que de courts tableaux et messages
  techniques pour des chercheurs, et ses sorties alimentent des articles rédigés en anglais.
- **Décision** : la sortie en ligne de commande reste en anglais, sans couche i18n ;
  consigné comme exception de projet dans AGENTS.md. La documentation reste bilingue.
- **Conséquences** : aucun catalogue gettext à maintenir ; ajouter plus tard une interface
  graphique ou publique rouvrirait cette décision.
- **Rejeté** : des catalogues gettext pour une poignée d'en-têtes de colonnes.
