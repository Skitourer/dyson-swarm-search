# Revue de littérature sur l'ellipsoïde SETI

Étape 1 du [plan de recherche sur l'ellipsoïde SETI](seti-ellipsoid-plan.md) : recenser ce
qui a été fait avec les schémas de signaux synchronisés et Gaia, et formuler la
revendication de nouveauté. Les recherches ont été faites le 17 décembre 2026 sur arXiv et GitHub.
Chaque référence ci-dessous a été lue dans son texte original (version arXiv) sauf mention
contraire ; le statut indiqué est la référence de revue qui y figure.

## Schémas de signalisation

| Référence | Ce qu'elle propose | Statut |
|---|---|---|
| Makovetskii 1977 (Soviet Ast. 21, 251) | Signaux synchronisés sur un événement remarquable, reçus depuis des étoiles situées sur un ellipsoïde ; cité via Davenport et al. 2022, non lu | publié |
| Lemarchand 1994 (Ap&SS 214, 209) | Ellipsoïde SETI formel, de foyers l'événement et la Terre ; cité via Davenport et al. 2022, non lu | publié |
| Seto 2019 (ApJL, doi:10.3847/2041-8213/ab133a ; arXiv:1904.00536) | Schéma de signalisation coordonnée fondé sur un événement mesuré précisément | publié |
| Seto 2021 (ApJ 917, 96, cité par Nilipour et al. 2023 ; arXiv:2108.01173) | Schéma de Seto avec les supernovae galactiques historiques : deux anneaux sur le ciel, sans distance de l'étoile, seulement une borne supérieure | publié |
| Seto 2025 (arXiv:2509.20718), Seto 2026 (arXiv:2606.27664) | Variantes hybride et à double sursaut, ancrées sur le centre galactique ou sur des sursauts extragalactiques | prépublications |

## Recherches sur des données de relevés

| Référence | Ce qu'elle fait | Statut |
|---|---|---|
| Davenport et al. 2022 (AJ 164, 117 ; arXiv:2206.04092) | Ellipsoïde de SN 1987A (51,4 ± 1,2 kpc, Panagia 1999) et de 278 novae sur le Gaia Catalogue of Nearby Stars (100 pc) ; dates de croisement confrontées aux Gaia Science Alerts ; aucun signal synchronisé trouvé | publié |
| Nilipour et al. 2023 (AJ 166, 79 ; arXiv:2308.00066 ; VizieR J/AJ/166/79) | Étoiles variables de Gaia DR3 : 465 cibles d'ellipsoïde (SN 1987A 217, SN 1604 121, SN 1572 119, SN 1054 8) et 403 cibles de Seto ; courbes de lumière coupées à la date de croisement ; binaires à éclipses seulement ; aucun changement significatif, limite supérieure 0,47 % | publié |
| Davenport et al. 2023 (arXiv:2306.03118) | SN 2023ixf comme nouvel événement de synchronisation ; plus de 100 étoiles à moins de 100 pc proches de son ellipsoïde ; suivi radio | prépublication |
| Cabrales et al. 2024 (arXiv:2402.11037) | Cibles de l'ellipsoïde de SN 1987A dans la zone de visée continue de TESS : 32 cibles d'incertitude inférieure à 0,5 al ; fenêtres de croisement par Monte-Carlo incluant la distance de la SN ; aucune anomalie | AJ 167, 101 cité par l'utilisateur, non vérifié : arXiv n'indique pas de référence de revue |
| Gallay, Davenport & Croft 2025 (doi:10.3847/1538-3881/ade4bb ; arXiv:2506.14744) | Ellipsoïde et autres méthodes SETI spatio-temporelles sur les courtiers d'alertes ZTF en temps réel | publié |
| Shaad & Khan 2026 (Zenodo, doi:10.5281/zenodo.23301789 ; GitHub zabdax/Research_WoW-open) | Positions et vitesses radiales Gaia DR4 de 38 399 sources dans les faisceaux du signal Wow!, confrontées aux ellipsoïdes de six supernovae et huit novae ; aucun émetteur synchronisé ; pas de photométrie par époque. README lu, pas le manuscrit | non évalué par les pairs |
| jzsalinas/seti-ellipsoid-detector (GitHub) | Logiciel combinant la géométrie de l'ellipsoïde avec des flux d'alertes, l'excès WISE et des archives radio ; aucun résultat publié | logiciel |

## Ce que les travaux antérieurs laissent ouvert

- **Distances** : Davenport et al. 2022, Nilipour et al. 2023 et Cabrales et al. 2024
  utilisent les distances de Bailer-Jones et al. (2021). Nilipour et al. 2023 ignorent
  l'incertitude sur la distance de la supernova ; Cabrales et al. 2024 l'incluent par
  Monte-Carlo.
- **Courbes de lumière** : Gaia DR3 ne publiait la photométrie par époque que pour environ
  10,5 millions d'étoiles variables sur 34 mois, trop clairsemée pour un signal en forme de
  supernova (Nilipour et al. 2023, section 6). Les étoiles non variables n'ont jamais été
  explorées dans Gaia.
- **Contrôles** : les courbes coupées étaient comparées à elles-mêmes ; ni dates placebo,
  ni étoiles appariées, ni injection-recouvrement n'ont été publiées.

## Lacune et revendication de nouveauté

Aucun travail trouvé n'utilise la photométrie par époque de Gaia DR4 pour les cibles
d'ellipsoïde ; le seul test d'ellipsoïde avec Gaia DR4 trouvé (Shaad & Khan 2026) utilise
l'astrométrie et les vitesses radiales pour un signal radio. Revendication : **la première recherche sur l'ellipsoïde SETI de SN 1987A
dans la photométrie par époque de Gaia DR4, pour toutes les étoiles dont la date de
croisement tombe dans la fenêtre de 66 mois, face à des dates placebo et des étoiles
appariées, avec une limite supérieure étalonnée par injection et recouvrement.** La
recherche se limite à ce qu'arXiv et GitHub ont renvoyé à la date ci-dessus ; elle n'est pas
exhaustive.

## Conséquences pour le projet

- SN 1987A est le seul événement pré-enregistré : sa distance ne compte qu'au second ordre
  pour les étoiles proches, et trois recherches antérieures l'ont utilisée, si bien que les
  résultats se comparent directement.
- La réplication DR3 (étape 5 du plan) vérifie la géométrie sur les 465 cibles publiées
  avant tout nouveau résultat.
- Nilipour et al. 2023 donnent 51,5 kpc pour SN 1987A dans leur table 1 en citant Panagia
  (1999), dont la valeur est 51,4 ± 1,2 kpc chez Davenport et al. 2022 et Cabrales et al.
  2024. Leur code (version Zenodo v1) utilise 51,4 kpc : 51,5 est donc une coquille ; leur
  code place aussi SN 1054 à 1,90 kpc (une distance de Bailer-Jones et al. 2021 du pulsar
  du Crabe), et non aux 1,93 kpc de leur table 1. La réplication suit le code.
