# ADR 0005 : pente de couleur de Mie des grains de silicate, calculée par le projet

- **Contexte** : le test de gris pré-enregistré compare la pente de couleur des creux à
  deux bornes de la littérature (1 et 1,7). L'article complet a besoin de la pente en
  fonction de la taille des grains, pour dire quels grains les couleurs de Gaia ne
  distinguent pas d'éléments opaques.
- **Décision** : une série de Mie en numpy pur (Bohren & Huffman 1983, BHMIE) donne le
  Q_ext de sphères de silicate astronomique de Draine 2003 ; Q_ext est moyenné sur les
  bandes passantes BP et RP officielles de Gaia EDR3 (Riello et al. 2021), pondéré par le
  flux de photons d'un corps noir. Les deux fichiers de référence sont téléchargés une
  fois chez leurs éditeurs, dans le cache.
- **Conséquences** : aucune nouvelle dépendance ; le code concorde avec les formules des petites particules
  de Wiscombe (1980) et la moyenne asymptotique de Nussenzveig & Wiscombe (1980) ; les données de tiers restent hors du dépôt. Une taille de grain
  unique est supposée, ce qui fait apparaître des résonances qu'une distribution de
  tailles lisserait ; c'est une extension possible.
- **Rejeté** : miepython ou PyMieScatt (une dépendance pour une quarantaine de lignes) ;
  une longueur d'onde effective par bande (pas de valeur citable, et elle ignore la forme
  des bandes) ; versionner les tables de bandes passantes et de fonction diélectrique
  (licences des données de tiers).
