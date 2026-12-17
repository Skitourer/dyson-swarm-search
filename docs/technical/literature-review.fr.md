# Revue de littérature

Étape 1 de la validation du [plan de recherche](research-plan.md) : vérifier qu'aucun
travail publié ne combine déjà excès infrarouge et variabilité par époque, et ajuster la
revendication de nouveauté. Recherches faites le 2 décembre 2026. Chaque référence
ci-dessous a été lue dans son texte original (version arXiv) ; le statut indiqué est la
référence de revue qui y figure.

## Recherches par excès infrarouge

| Référence | Contenu | Statut |
|---|---|---|
| Suazo et al. 2024, Project Hephaistos II (MNRAS 531, 695 ; arXiv:2405.02927) | Gaia DR3, 2MASS et WISE à moins de 300 pc : 7 candidates naines M (A à G) avec un excès en W3/W4 | publié |
| Korn et al. 2026, Project Hephaistos III (arXiv:2607.25701) | Paramètres stellaires et spectres des 7 candidats et de 3 autres (H à J) : naines M normales de la séquence principale, excès toujours inexpliqué | prépublication |
| Zackrisson et al. 2018 (ApJ 862, 21 ; arXiv:1804.08351) | Sphères presque complètes vues comme des étoiles sous-lumineuses en optique : distance spectrophotométrique supérieure à la distance de parallaxe Gaia | publié |

**La variabilité a été filtrée, pas cherchée.** Suazo et al. 2024 (section 2.5.2)
rejettent toute étoile dont l'indicateur de variabilité G_var dépasse 2, pour écarter les
étoiles jeunes, et notent que ce filtre « rejette des essaims de Dyson potentiels avec de
très grands éléments absorbants, puisque ceux-ci pourraient en principe produire des
variations détectables de la photométrie de l'étoile ».

## Contamination des candidats

| Référence | Résultat | Statut |
|---|---|---|
| Ren, Garrett & Siemion 2024 (arXiv:2405.14921) | Sources radio près de A, B et G ; des galaxies chaudes obscurcies par la poussière (hot DOGs) pourraient expliquer les 7 candidats | prépublication |
| Ren et al. 2025 (MNRAS 538, L56 ; arXiv:2501.05152) | La source radio près de G est un AGN radio d'arrière-plan | publié |
| Ren et al. 2026 (MNRAS, doi:10.1093/mnras/stag1558 ; arXiv:2607.03619 v7) | Astrométrie et images d'archive de 9 candidats : contamination nette de B et C, indice pour A, marginale pour H et J ; D, E, F et I sans contamination évidente ; en attente du JWST | publié |
| **Zackrisson et al. 2026, Project Hephaistos IV (arXiv:2607.09460)** | **JWST/MIRI : l'excès de D et E vient de galaxies d'arrière-plan à moins d'environ 1″ (D : un hot DOG à z ≈ 0,9 ; E : une galaxie à flambée d'étoiles poussiéreuse à z ≈ 0,4)** | prépublication |

## Travaux fondés sur la variabilité

| Référence | Lien avec ce projet | Statut |
|---|---|---|
| Wright et al. 2016 (ApJ 816, 17 ; arXiv:1510.04606) | Recense les signatures des mégastructures en transit, dont l'apériodicité des essaims et des transits presque achromatiques pour des absorbeurs géométriques : la base de nos statistiques | publié |
| Tzanidakis et al. 2025 (arXiv:2508.03964) | 81 candidates « dippers » de la séquence principale parmi 63 millions d'étoiles FGK (Gaia eDR3 et ZTF) ; aucun excès infrarouge trouvé. La variabilité d'abord, à l'inverse de notre sélection | prépublication |
| Nilipour et al. 2023 (AJ 166, 79 ; arXiv:2308.00066) | Courbes de lumière Gaia DR3 pour un SETI de signaux synchronisés, pas de mégastructures ; base du [volet ellipsoïde SETI](seti-ellipsoid-literature.md) | publié |
| Barlow et al. 2026, Gaia in Technicolor I (arXiv:2610.22804) | Diagramme couleur-magnitude encodant la variabilité, à partir de la photométrie par époque de Gaia DR3 ; sans objectif SETI | prépublication |
| Baghram 2026 (ApJ 997, 104 ; arXiv:2512.07924) | Théorie : essaims autour de trous noirs primordiaux vus en microlentille, avec un excès infrarouge | publié |

## Lacune et revendication de nouveauté

Aucun travail trouvé ne combine les candidats sphères de Dyson à excès infrarouge et leur
photométrie par époque. Les plus proches sont les articles Hephaistos, qui n'ont utilisé
la variabilité que comme filtre de rejet, et les recherches de « dippers », qui partent de
la variabilité et ignorent les essaims.

Revendication, ajustée : **le premier test des candidats sphères de Dyson à excès
infrarouge à la recherche d'une variabilité uniquement en assombrissement, apériodique et
grise dans la photométrie par époque de Gaia, face à des étoiles témoins appariées, et les
premières limites supérieures fondées sur la variabilité pour la fraction de couverture
d'essaims autour d'eux.** La recherche se limite à ce qu'arXiv et les recherches web ont
renvoyé à la date ci-dessus ; elle n'est pas exhaustive.

## Conséquences pour le projet

- **Candidats D et E.** Leur excès infrarouge est désormais expliqué par des galaxies
  d'arrière-plan (Zackrisson et al. 2026). La règle du projet veut qu'un verdict ne change
  qu'avec une référence citée : en voici une. La version 1 du pré-enregistrement n'écarte
  des conclusions statistiques que B, C et G, et a été figée après la parution de cet
  article : la mettre à jour demande une version 2 datée, possible tant qu'aucune courbe
  de lumière DR4 d'un candidat n'a été récupérée.
- **L'excès est maintenant expliqué pour 5 des 10 candidats** (B, C, D, E, G). Le test de
  variabilité garde sa valeur de vérification indépendante de la contamination : une
  galaxie d'arrière-plan ne peut pas faire baisser l'étoile Gaia.
