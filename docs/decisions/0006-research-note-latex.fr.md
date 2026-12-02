# ADR 0006 : note de recherche en LaTeX avec AASTeX 7

- **Contexte** : le plan de recherche prévoit une note de recherche, puis un article
  complet. Les Research Notes of the AAS (RNAAS) publient des notes courtes et citables (au
  plus 1 500 mots, une figure ou un tableau) sans relecture par les pairs, ce qui convient à
  un premier résultat pré-enregistré.
- **Décision** : rédiger la note en LaTeX avec AASTeX 7.0.2, la classe actuelle de l'AAS,
  dans `paper/`, avec un fichier BibTeX dont chaque entrée a été vérifiée dans l'article. La
  classe et le style sont téléchargés chez l'AAS, pas versionnés ; la compilation se fait en
  local.
- **Conséquences** : la source est celle que demande l'AAS ; les résultats ne sont ajoutés
  qu'après la notation en aveugle ; pas de LaTeX dans la CI pour l'instant (la note change
  rarement).
- **Rejeté** : du Markdown converti plus tard (la conversion perd le balisage AAS comme
  deluxetable) ; AASTeX 6.3.1 (encore dans TeX Live,
  mais remplacé) ; un article complet d'abord (plus long à publier).
