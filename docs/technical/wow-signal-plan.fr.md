# Champs du signal Wow!

Volet exploratoire (ADR 0007) : ce que Gaia dit des étoiles et du gaz des deux champs d'où
le signal Wow! de 1977 a pu venir. Rien ici n'est pré-enregistré.

## Champs

Le signal Wow! est arrivé le 16 août 1977 à 03:16:01 UTC, à 1420,726 MHz, avec un rapport
signal sur bruit de 30 (Méndez et al. 2025, arXiv:2508.10657, « Arecibo Wow! II »). Big
Ear avait deux cornets, et l'archive n'a pas noté lequel l'a capté : il y a donc deux
champs possibles (Méndez et al. 2025, table 4) :

| Champ | AD (J2000) | Déc (J2000) |
|---|---|---|
| east (cornet positif) | 19h25m02s ± 3 s | −26°57′18″ ± 20′ |
| west (cornet négatif) | 19h27m55s ± 3 s | −26°57′13″ ± 20′ |

La boîte retenue pour chaque champ fait ±5′ sur le ciel en ascension droite (3 s de temps
plus la moitié du lobe de 8′) et ±20′ en déclinaison. La vitesse radiale du signal est
V_LSR = −74 ± 2 km/s (même article).

La table 4 de l'article donne b = −17,85° pour le cornet est ; ses propres ascension
droite et déclinaison donnent b = −18,82°, sans doute une coquille. Le cornet ouest est
cohérent (l = 11,87°, b = −19,42°, vérifié dans les tests).

## Analyses

```mermaid
flowchart LR
    A[Deux champs du Wow!] --> B[Étoiles Gaia DR3 + distances Bailer-Jones]
    A --> C[Paramètres XP]
    A --> D[Profil Bayestar19]
    B --> E[Inventaire]
    C --> E
    D --> F[Rougissement le long de la ligne de visée]
    B --> G[Ellipsoïde SETI inverse]
    H[Supernovae et novae historiques] --> G
```

1. **Inventaire** : étoiles de chaque champ avec les distances géométriques de
   Bailer-Jones et al. 2021 et, quand elles existent, la température effective et la
   gravité XP (Zhang, Green & Rix 2023). Une distance précise veut dire parallaxe sur
   erreur ≥ 10 et RUWE ≤ 1,4, les seuils déjà utilisés par les autres volets. Les étoiles
   de type solaire sont des naines G : 5300 à 6000 K, log g ≥ 4,0 (Pecaut & Mamajek 2013).
2. **Rougissement** : le profil cumulé E(B−V) de Bayestar19 au centre de chaque champ
   (Green et al. 2019) et sa plus forte hausse dans l'intervalle de distances fiable. Il
   teste l'explication naturelle de Méndez et al. 2024 (« Arecibo Wow! I »), un sursaut de
   type maser dans un nuage d'hydrogène froid, dans la mesure où la poussière trace un tel
   nuage.
3. **Ellipsoïde SETI inverse** : un émetteur qui transmet en voyant un événement est
   entendu sur Terre avec un retard k = d + d₁ − D après l'événement (Davenport et al.
   2022). La date d'arrivée et la direction étant fixées, la distance de l'émetteur est
   d = (k² + 2kD) / (2(k + D(1 − cos θ))), θ étant l'angle entre le champ et l'événement.
   `wow_signal.target_distance_ly` la calcule ; les tests la vérifient contre
   `ellipsoid.crossing_delay_year` et une construction 3D. L'erreur vient de la distance
   et de la date de l'événement (premier ordre). Une étoile du champ correspond quand son
   intervalle de distance 16–84 % rencontre la cible ± 1σ.

Chaque correspondance est donnée avec une **probabilité de hasard** : la fraction des
fenêtres de même largeur, glissées de 0,5 à 1,5 fois la distance cible, qui contiennent au
moins une étoile du champ à distance précise. Une correspondance n'est intéressante que si
cette probabilité est faible.

Événements (`WOW_SOURCE_EVENTS`) : SN 1006, 1054, 1181, 1572, 1604, Cas A, et les novae
T CrB (1866 et 1946), GK Per, V603 Aql, RR Pic, DQ Her, CP Pup, HR Del et V1500 Cyg,
chacun avec sa distance et sa date citées. SN 1987A est exclue : elle a été vue après
1977.

## Exécution

```bash
uv run dyson-swarm-search wow-fields                    # archive ESA pour Gaia
DSS_GAIA_TAP=gavo uv run dyson-swarm-search wow-fields  # quand l'archive ESA est en panne
```

La table est écrite dans `DSS_DATA_DIR/results/wow-fields-<heure>.csv`.

## Résultats (2026-12-18, Gaia DR3 via le GAVO)

- **Inventaire** : 7320 sources dans le champ est et 6376 dans l'ouest, dont 396 et 333
  à distance précise ; 118 et 63 sont de type solaire. Aucune source Gaia n'est à moins
  de 139 pc.
- **L'étoile proposée par Caballero (2022, Int. J. Astrobiol.)**, 2MASS
  19281982−2640123, est à 5,5′ à l'est du centre du champ ouest en ascension droite, hors
  de la boîte révisée.
- **Étoile de type solaire la plus proche** : Gaia DR3 6765790345636231552, G = 10,85,
  BP − RP = 0,93, 164 pc (G absolue ≈ 4,8, une naine G), à 4,3′ du centre ouest. XP ne
  lui donne pas de paramètres, la commande ne la signale donc pas ; sa classe vient de sa
  couleur et de sa luminosité.
- **Rougissement** : E(B−V) ≈ 0,10 dans les deux champs. La plus forte hausse est de
  0,033 mag entre 1,0 et 1,26 kpc dans le champ est, et de seulement 0,005 mag dans
  l'ouest. La V_LSR = −74 km/s du signal ne peut pas venir de la rotation galactique à
  l ≈ 12° : elle indique un nuage à vitesse intermédiaire, souvent pauvre en poussière. La
  poussière seule ne peut ni confirmer ni exclure le nuage ; le spectre HI4PI à −74 km/s
  est le test suivant.
- **Ellipsoïde** : les novae, SN 1572 et Cas A donnent des cibles à moins de 105 pc, où
  les champs n'ont aucune étoile. SN 1054 et SN 1181 correspondent chacune à une étoile
  faible du champ ouest (hasard 0,17 et 0,32). SN 1006 (cible 569 ± 4 pc à l'est,
  561 ± 4 pc à l'ouest) correspond à 9 et 8 étoiles, dont la géante K Gaia DR3
  6765766534336096128 (G = 10,9, 564 pc ; 568 pc d'après sa parallaxe Gaia DR4 sans
  correction du point zéro), mais avec une probabilité de hasard de 1,00, et cette étoile
  est à 19,8′ du centre du champ en déclinaison, au bord de la boîte. SN 1604 correspond à
  37 et 23 étoiles, avec aussi un hasard de 1,00.

**Conclusion** : aucune correspondance n'est significative. Les cibles sont soit vides,
soit plus larges que l'espacement des étoiles du champ.

## Limites

- On suppose que l'émetteur transmet dès qu'il voit l'événement ; tout temps de réaction
  raccourcit le retard et élargit la cible.
- Le point zéro des parallaxes Gaia (quelques centièmes de milliseconde d'arc) décale les
  distances vers 500 pc de plusieurs parsecs, autant que la largeur de la cible de
  SN 1006.
- La réponse du lobe n'est pas modélisée : une étoile au bord d'une boîte compte comme
  une étoile au centre.
- Les distances de Bailer-Jones n'existent que pour Gaia DR3 ; Gaia DR4 a environ 40 % de
  parallaxes au-dessus de 5σ en plus dans ces champs.

## Suite

1. Comparer le spectre HI4PI à −74 km/s avec la hausse de rougissement de 1,0–1,26 kpc
   du champ est.
2. Refaire l'ellipsoïde avec les parallaxes Gaia DR4, en corrigeant le point zéro.
3. Pondérer les étoiles du champ par la réponse du lobe.
