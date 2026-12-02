# ADR 0004 : Gaia DR4 rejoint AllWISE par la correspondance de DR3

- **Contexte** : Gaia DR4 ne publie aucune correspondance avec AllWISE ; la seule table
  WISE de l'archive, `external.catwise2020`, n'a ni W3 ni W4, qui portent la chaleur
  rejetée par l'essaim. DR4 supprime aussi `phot_bp_rp_excess_factor`.
- **Décision** : une source DR4 rejoint AllWISE par `gaiadr4.dr3_neighbourhood`
  (correspondances probables seulement), puis `gaiadr3.allwise_best_neighbour` (Marrese et
  al. 2019, A&A 621, A144). Une source avec plusieurs correspondances DR3 probables est
  écartée (photométrie infrarouge ambiguë). Le facteur d'excès est recalculé d'après sa
  définition C = (I_BP + I_RP) / I_G (Riello et al. 2021, A&A 649, A3).
- **Conséquences** : W3 et W4 restent disponibles avec la correspondance officielle ; les
  sources nouvelles dans DR4 n'ont pas de photométrie AllWISE, ce qui ne touche que les
  étoiles témoins (tous les candidats viennent de DR3) ; la tendance en couleur de C* de
  Riello et al. a été ajustée sur DR3, mais candidat et témoins la partagent, donc
  l'appariement reste relatif.
- **Rejeté** : CatWISE2020 (pas de W3 ni W4) ; une correspondance maison par position avec
  AllWISE (plus lourde, et moins fiable que celle de Gaia, qui tient compte du mouvement
  propre).
