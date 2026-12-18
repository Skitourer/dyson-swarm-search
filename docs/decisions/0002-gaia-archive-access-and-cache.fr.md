# ADR 0002 : archive Gaia via astroquery, cache en Parquet

- **Contexte** : Gaia DR4 pèse environ 400 To ; seuls de petits sous-ensembles sont
  nécessaires, et l'archive est lente et parfois saturée.
- **Décision** : interroger l'archive Gaia de l'ESA avec astroquery (TAP pour les
  catalogues, DataLink pour la photométrie par époque) et mettre en cache chaque résultat
  dans un fichier Parquet nommé d'après le hachage de la requête ou l'identifiant de la
  source ; le schéma (`gaiadr3`, `gaiadr4`) vient de `DSS_GAIA_SCHEMA`.
- **Conséquences** : les réexécutions sont hors ligne et reproductibles ; la requête ADQL
  est stockée dans les métadonnées du fichier ; le cache n'est pas versionné (`data/` est
  ignoré par git).
- **Rejeté** : téléchargement en masse des fichiers par époque (bien trop volumineux) ;
  FITS ou VOTable sur disque (plus gros et plus lents que le Parquet colonnaire) ; une base
  de données (pas encore utile).
- **Amendement (2026-12-18, ADR 0007)** : la commande `wow-fields` peut interroger le
  service TAP du GAVO de Heidelberg, en synchrone et sans astroquery. Ses tables Gaia DR3
  et Bailer-Jones sont des copies de celles de l'ESA ; `DSS_GAIA_TAP=gavo` bascule dessus
  quand l'archive de l'ESA est en panne (`esa` reste la valeur par défaut). Les paramètres
  XP (Zhang, Green & Rix 2023) et la carte Bayestar19 (Green et al. 2019) ne sont servis
  que par le GAVO, ils en viennent donc toujours. Les résultats vont dans le même cache
  Parquet.
