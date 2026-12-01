# ADR 0001 : Python avec uv, astropy et numpy

- **Contexte** : le travail relève de l'astronomie numérique sur des tables et des séries
  temporelles de l'archive Gaia ; l'outillage de la communauté est en Python.
- **Décision** : Python 3.13 géré par uv ; numpy pour les tableaux, astropy pour les
  tables, les unités et le périodogramme de Lomb-Scargle, ruff, pyright strict et pytest
  pour la qualité.
- **Conséquences** : réutilisation directe du code et des tutoriels de la communauté ;
  astropy n'a que des stubs de types partiels, donc les rapports de types inconnus de
  pyright sont assouplis pour lui dans `pyproject.toml`.
- **Rejeté** : pandas comme type de table principal (les tables astropy gardent les unités
  et les métadonnées des VOTable) ; Julia (écosystème astronomique plus réduit).
