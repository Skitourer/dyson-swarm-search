# Plan de recherche

## Question

Existe-t-il des étoiles qui combinent un excès infrarouge moyen compatible avec une chaleur
résiduelle (environ 100 à 1000 K) et une variabilité uniquement en assombrissement,
apériodique et achromatique dans la photométrie par époque de Gaia DR4 ?

## Pourquoi c'est nouveau

- Le projet Hephaistos a exploité la photométrie moyenne de Gaia, 2MASS et WISE et **a
  rejeté les étoiles variables en optique** pour limiter la contamination (Suazo et al.
  2024, MNRAS 531, 695). Un essaim en orbite devrait occulter son étoile irrégulièrement :
  la variabilité est donc une seconde signature, filtrée au lieu d'être cherchée.
- Gaia DR4 (2 décembre 2026, 66 mois de données) est la première publication avec la
  photométrie par époque de toutes les sources, avec des flux G, BP et RP simultanés à
  chaque transit.
- Plusieurs candidats Hephaistos se sont révélés mélangés à des galaxies poussiéreuses ou
  des AGN d'arrière-plan (Ren et al. 2025 ; Ren et al. 2026, arXiv:2607.03619). Une galaxie
  d'arrière-plan peut ajouter du flux infrarouge mais ne peut pas faire baisser l'étoile
  Gaia : un test de variabilité est indépendant de ce problème de contamination.

## Signatures

| Statistique | Attendu pour un essaim | Imposteurs naturels |
|---|---|---|
| Asymétrie d'assombrissement (asymétrie des quartiles) | négative : creux uniquement | taches et pulsations ≈ 0 ; éruptions positives |
| Fraction de creux | quelques pour cent des époques | binaires à éclipses, « dippers » |
| Pente de couleur des creux (ΔBP / ΔRP en mag) | ≈ 1 : éléments gris et opaques | petits grains de poussière ≈ 1,7 |
| Puissance de périodicité | faible : beaucoup d'éléments et d'orbites | rotation, binaires, pulsations élevées |
| Excès de variance normalisé | au-dessus du bruit | toute étoile variable |

Aucune statistique ne suffit seule ; le classement les combine et compare chaque candidat à
un échantillon témoin.

## Étapes

1. **Jour un.** Récupérer la photométrie par époque DR4 des candidats A à J et les noter.
2. **Échantillon témoin.** Pour chaque candidat, environ 1 000 étoiles passant la même
   sélection, appariées en magnitude G, couleur, échantillonnage temporel Gaia et
   encombrement, sans excès infrarouge ; exprimer chaque statistique en p-valeur empirique
   face à cet échantillon. Sans lui, aucun score n'a de sens.
3. **Injection et recouvrement.** Injecter des occultations simulées (fraction de
   couverture, distribution de tailles des éléments, périodes orbitales) dans de vraies
   courbes Gaia et mesurer l'efficacité de détection. Un résultat nul devient ainsi les
   premières limites supérieures sur les essaims fondées sur la variabilité.
4. **Passage à l'échelle.** Toutes les étoiles détectées par WISE à moins de 300 pc (le
   volume d'Hephaistos), puis au-delà.
5. **Liste de suivi.** Les objets les mieux classés pour une photométrie TESS ou au sol.

## Validation scientifique

La méthode n'est retenue que si elle passe toutes les vérifications ci-dessous, dans cet
ordre. Chacune a un critère de réussite écrit, fixé avant de regarder les données
correspondantes.

1. **Revue de littérature.** Confirmer qu'aucun travail publié ne combine déjà excès
   infrarouge et variabilité par époque ; partir des signatures de mégastructures en
   transit (Wright et al. 2016, ApJ 816, 17) et des recherches Gaia d'étoiles obscurcies
   (Zackrisson et al. 2018, ApJ 862, 21). Ajuster la revendication de nouveauté à ce qui
   est trouvé.
   Faite le 2 décembre 2026 : [Revue de littérature](literature-review.md).
2. **Pré-enregistrement.** Figer les statistiques, seuils, définition de l'échantillon
   témoin et règle de classement dans une version datée et étiquetée de ce document
   (archivée sur Zenodo) avant de noter la moindre courbe de lumière DR4 d'un candidat.
   Les tolérances de l'échantillon témoin sont figées avec un test de sensibilité : relancer
   avec toutes les tolérances divisées et multipliées par deux ; un candidat dont les
   p-valeurs changent nettement n'est pas robuste.
   Version 1 : [Pré-enregistrement](pre-registration.md).
3. **Témoins positifs.** Les statistiques doivent classer comme prévu des objets de nature
   connue : binaires à éclipses (périodiques), « dippers » d'étoiles jeunes et étoile de
   Boyajian (creux apériodiques mais chromatiques dus à la poussière, Boyajian et al. 2018,
   ApJL 853, L8), étoiles tachées en rotation (symétriques). Réussite : chaque classe tombe
   dans sa région prévue pour une large majorité d'un échantillon publié.
4. **Témoins négatifs.** Sur l'échantillon témoin apparié, mesurer la fréquence à laquelle
   une étoile calme atteint chaque seuil ; ce taux de faux positifs, corrigé du nombre
   d'étoiles examinées, fixe la significativité de tout candidat.
5. **Injection et recouvrement.** Injecter des occultations d'essaim simulées dans de
   vraies courbes de lumière et publier l'efficacité de détection en fonction de la
   fraction de couverture et de la taille des éléments. Réussite : courbes d'efficacité
   régulières et stables quand la graine change.
6. **Analyse en aveugle.** Tout régler uniquement sur des étoiles variables DR3 et des
   injections ; exécuter une seule fois le code figé sur les candidats et publier le
   résultat quel qu'il soit.
7. **Confirmation indépendante.** Tout objet intéressant doit montrer le même comportement
   avec un autre instrument (TESS ou photométrie au sol) avant toute annonce.
8. **Relecture externe.** Soumettre le plan pré-enregistré à des chercheurs SETI qui
   travaillent sur les sphères de Dyson avant soumission, puis passer par la relecture
   d'une revue. Code, requêtes en cache et versions étiquetées restent publics pour la
   reproductibilité.

## Pièges

- Gaia échantillonne irrégulièrement, selon sa loi de balayage ; la précession de son axe
  de rotation en 63 jours peut créer de fausses périodicités.
- À G = 16 à 18, l'erreur par transit est d'environ un pour cent : seuls des creux de
  plusieurs pour cent sont détectables.
- Les flux BP et RP sont collectés sur une fenêtre plus grande que G, donc contaminés par
  les voisines ; vérifier le facteur d'excès de flux BP/RP (Riello et al. 2021, A&A 649, A3).
- DR4 pèse environ 400 To : interroger des sous-ensembles, ne jamais télécharger toutes les
  données par époque.

## Résultat attendu

Soit des candidats méritant un suivi, soit des limites supérieures sur les occultations
d'essaims au voisinage solaire. Les deux sont publiables : d'abord une note de recherche,
puis un article complet.

Pour l'article complet, calculer par la théorie de Mie le rapport d'assombrissement BP sur
RP en fonction de la taille des grains, pour chiffrer la plus petite taille de grain que les
couleurs Gaia distinguent d'éléments opaques ; le test de gris pré-enregistré n'utilise que
les deux bornes de la littérature (1 et 1,7).
