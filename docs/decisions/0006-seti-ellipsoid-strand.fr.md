# ADR 0006 : recherche sur l'ellipsoïde SETI, second volet du même dépôt

- **Contexte** : la photométrie par époque de Gaia DR4 couvre 66 mois pour chaque source
  (page Gaia DR4). Les mêmes données permettent de chercher des signaux synchronisés sur
  SN 1987A le long de son ellipsoïde SETI (Davenport et al. 2022, AJ 164, 117 ; Nilipour
  et al. 2023, AJ 166, 79), une question sans lien avec les essaims mais qui partage
  l'accès à l'archive, le cache et le code des courbes de lumière.
- **Décision** : un dépôt, deux volets. Le volet ellipsoïde a ses propres modules purs
  (`ellipsoid`, `change_point`), ses propres commandes, son plan de recherche, sa revue de
  littérature et son pré-enregistrement. Seule SN 1987A est pré-enregistrée ; SN 1054,
  1572, 1604 et le schéma de Seto sont exploratoires. Le pré-enregistrement Dyson
  (version 3), les candidats et les verdicts restent inchangés.
- **Conséquences** : `archive`, `config` et le cache des courbes de lumière sont réutilisés
  sans duplication ; les statistiques d'essaim ne servent pas à classer les cibles
  d'ellipsoïde, et aucun résultat d'ellipsoïde ne modifie le verdict d'un candidat. Les
  deux volets sont publiés séparément.
- **Rejeté** : un dépôt séparé (code d'archive et de cache dupliqué, deux cycles de
  publication) ; amender le pré-enregistrement Dyson (figé pour une autre question) ;
  pré-enregistrer les quatre supernovae (leurs incertitudes de distance de 6 à 16 %
  élargissent trop les dates de croisement, Nilipour et al. 2023, table 1).
