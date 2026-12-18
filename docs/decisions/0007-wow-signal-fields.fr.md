# ADR 0007 : champs du signal Wow!, troisième volet exploratoire

- **Contexte** : Méndez et al. 2025 (arXiv:2508.10657) ont restreint l'origine du signal
  Wow! de 1977 à deux champs d'environ 10' × 40', un par cornet de Big Ear. Les distances
  Gaia DR3, les paramètres stellaires XP et les cartes 3D de rougissement permettent trois
  analyses peu coûteuses : un inventaire des étoiles des champs, le rougissement le long
  de la ligne de visée (pour tester l'hypothèse du nuage d'hydrogène de Méndez et al.
  2024) et le problème inverse de l'ellipsoïde SETI (date d'arrivée et direction connues,
  distance de l'étoile inconnue). Les données ont été regardées pour la première fois le
  2026-12-18, avant tout code.
- **Décision** : un troisième volet avec son propre module pur (`wow_signal`), une commande
  (`wow-fields`) et un [plan](../technical/wow-signal-plan.md). Il est **exploratoire** :
  non pré-enregistré, puisque les données ont été vues d'abord ; ses étoiles sont des
  « field stars », jamais des « candidates » ni des « ellipsoid targets » (le glossaire
  donne d'autres sens à ces deux mots). Il réutilise `ellipsoid` pour la géométrie. Chaque
  correspondance est donnée avec sa probabilité de hasard.
- **Conséquences** : aucun résultat, candidat ou verdict Dyson ou SN 1987A ne change. Les
  requêtes utilisent Gaia DR3 (la version qui a les distances de Bailer-Jones) quel que
  soit `DSS_GAIA_SCHEMA`. Les paramètres XP et la carte Bayestar n'existent qu'au GAVO
  (amendement de l'ADR 0002).
- **Rejeté** : pré-enregistrer le volet maintenant (les données ont déjà été vues, ce ne
  serait pas un vrai pré-enregistrement) ; un dépôt séparé (même code d'archive, de cache
  et de géométrie, comme pour l'ADR 0006) ; appeler « candidates » les étoiles
  correspondantes (le glossaire réserve ce mot aux sources publiées à excès infrarouge).
