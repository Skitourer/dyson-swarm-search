# gaia-technosignatures

Deux recherches de technosignatures dans la photométrie par époque de Gaia DR4 : les
essaims de Dyson partiels, ci-dessous, et les croisements de
[l'ellipsoïde SETI de SN 1987A](technical/seti-ellipsoid-plan.md). Le paquet Python et la
commande gardent le nom `dyson-swarm-search`.

Un essaim de Dyson partiel laisse deux traces. Ses éléments absorbent une partie de la
lumière de l'étoile et la réémettent en chaleur résiduelle dans l'infrarouge moyen, et,
comme ils orbitent autour de l'étoile, ils passent irrégulièrement devant elle et
l'assombrissent.

Les recherches précédentes n'utilisaient que la première trace et **rejetaient même les
étoiles variables en optique** pour limiter la contamination. Gaia Data Release 4
(2 décembre 2026) publie la photométrie par époque de toutes les sources : la seconde trace
devient cherchable directement.

- [Présentation](project/overview.md), [avancement](project/status.md) et
  [courbes de lumière](project/light-curves.md) : le projet expliqué et suivi.
- [Prise en main](guide/getting-started.md) : installer et lancer le pipeline.
- [Plan de recherche](technical/research-plan.md) : hypothèses, signatures, étapes et pièges.
- [Architecture](technical/architecture.md) : modules et flux de données.
- [Plan ellipsoïde SETI](technical/seti-ellipsoid-plan.md) : second volet, signaux
  synchronisés sur SN 1987A cherchés dans la même photométrie par époque.
- [Champs du signal Wow!](technical/wow-signal-plan.md) : troisième volet exploratoire,
  étoiles Gaia et gaz des deux champs du signal Wow! de 1977.

Il n'y a rien à déployer : le projet est une bibliothèque et un outil en ligne de commande
exécutés en local.
