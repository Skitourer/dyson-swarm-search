# ADR 0005 : pente de couleur de Mie des grains de silicate, calculée par le projet

- **Contexte** : le test de gris pré-enregistré compare la pente de couleur des creux à
  deux bornes de la littérature (1 et 1,7). L'article complet a besoin de la pente en
  fonction de la taille des grains, pour dire quels grains les couleurs de Gaia ne
  distinguent pas d'éléments opaques.
- **Décision** : une série de Mie en numpy pur (Bohren & Huffman 1983, BHMIE) donne le
  Q_ext de sphères de silicate astronomique de Draine 2003 ; Q_ext est moyenné sur les
  bandes passantes BP et RP officielles de Gaia DR4 (Evans et al. 2026, A&A ; Montegriffo
  et al. 2026, A&A), pondéré par le flux de photons d'un corps noir. Les deux fichiers de
  référence sont téléchargés une fois chez leurs éditeurs, dans le cache.
- **Amendement (3 décembre 2026)** : les bandes passantes d'EDR3 (Riello et al. 2021)
  ont d'abord été utilisées ; celles de DR4 les remplacent, car l'analyse utilise la
  photométrie DR4 et des bandes de versions différentes ne sont pas comparables (page
  des bandes passantes de Gaia DR4). Les rapports changent d'au plus 0,04 (issue #34).
- **Conséquences** : aucune nouvelle dépendance ; le code concorde avec les formules des
  petites particules de Wiscombe (1980) et la moyenne asymptotique de Nussenzveig &
  Wiscombe (1980) ; les données de tiers restent hors du dépôt. Une taille unique fait
  apparaître des résonances ; la distribution de tailles en loi de puissance MRN (option
  `--size-distribution`) les lisse.
- **Rejeté** : miepython ou PyMieScatt (une dépendance pour une quarantaine de lignes) ;
  une longueur d'onde effective par bande (pas de valeur citable, et elle ignore la forme
  des bandes) ; versionner les tables de bandes passantes et de fonction diélectrique
  (licences des données de tiers).
