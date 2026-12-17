# Guide d'exécution de la notation

Les candidats sont notés **une seule fois**, avec le code figé, et le résultat est publié
quel qu'il soit ([pré-enregistrement](../technical/pre-registration.md), Aveugle). Cette page
décrit la procédure de cette exécution. Suivre les étapes dans l'ordre, sans en sauter.

!!! danger "Ne jamais récupérer une courbe de lumière de candidat avant l'étape 7"
    `fetch-light-curves`, `score`, `control` et `robustness` téléchargent les courbes de
    lumière DR4 des candidats. Jusqu'à l'étape 7, seuls `identifiers`, `query`,
    `positive-controls`, `injection-recovery` et `negative-control` peuvent tourner : ils touchent des lignes
    de catalogue, des variables DR3 et des étoiles témoins, jamais une courbe de lumière de
    candidat.

## 1. Préparer

```bash
git fetch --tags
git switch --detach dyson-swarm-search-v0.11.0
uv sync --all-groups
```

La release 0.8.0 ajoute les fichiers de résultats et `negative-control` au code figé avec
la version 2 du pré-enregistrement (release 0.7.1). La release 0.9.0 ne modifie que la
commande `mie-color-slope`, que le scoring n'utilise pas, et la release 0.9.1 relance les
connexions coupées par le serveur de données Gaia, qui ont fait échouer l'étape 4 à
plusieurs reprises la semaine de la sortie de DR4. La release 0.10.0 télécharge les
courbes de lumière une source à la fois et met chacune en cache aussitôt, comme le
conseille l'archive tant que son serveur DataLink est surchargé (Gaia Bulletin n° 12,
décembre 2026) ; une relance reprend là où un échec s'est arrêté. La release 0.10.1
lit les courbes de lumière Gaia DR3 dans la structure que DataLink sert désormais : avec
0.10.0, l'étape 4 écartait tous les contrôles positifs et tous les tests donnaient N/A.
Avec 0.10.1, deux tests des contrôles positifs ont échoué (fichier de résultats
`positive-controls-20261217T063601456817Z.csv`) ; la release 0.11.0 implémente la
version 3 du pré-enregistrement, qui les révise. Statistiques, seuils et règle de décision
des candidats sont inchangés (voir le CHANGELOG), et aucune courbe de lumière de candidat
n'a été téléchargée avant le passage à 0.11.0.

Dans `.env` (ignoré par git) :

```bash
DSS_GAIA_SCHEMA=gaiadr4
DSS_GAIA_USER=...            # votre compte de l'archive Gaia
DSS_GAIA_PASSWORD=...
DSS_DATA_DIR=data            # ou un disque de données
DSS_MAX_EPOCH_DOWNLOADS=4000 # robustness tire trois échantillons témoins par candidat
```

Chaque commande ci-dessous se lance avec `uv run --env-file .env dyson-swarm-search …`.
Les commandes de validation et de notation écrivent des fichiers CSV horodatés dans
`data/results/` ; conserver aussi les sorties console, dans un journal d'exécution. Dans
Git Bash, ajouter
`| tee -a data/logs/run.log` (créer `data/logs` d'abord) ; dans PowerShell,
`| Tee-Object -Append -FilePath data/logs/run.log`.

## 2. Identifiants

```bash
uv run --env-file .env dyson-swarm-search identifiers
```

Réussite : chaque candidat viable (A, F, H, I, J) est `unchanged` ou `renamed`. Un
candidat `split`, `merged` ou `missing` est signalé et non noté (pré-enregistrement,
Cibles) ; continuer avec les autres. Une erreur de requête est un problème de code :
s'arrêter et corriger (étape 8).

## 3. Lignes de catalogue

```bash
uv run --env-file .env dyson-swarm-search query
```

Réussite : `Saved N rows`, N étant le nombre de candidats notables de l'étape 2 ; le
fichier en cache contient leurs magnitudes AllWISE, obtenues via la correspondance de DR3
(ADR 0004). Un autre nombre est un problème de code : s'arrêter (étape 8).

## 4. Témoins positifs (variables Gaia DR3)

```bash
uv run --env-file .env dyson-swarm-search positive-controls --per-class 100
```

Réussite (version 3 du pré-enregistrement, quatre prédictions) : chaque ligne de prédiction indique `PASS` (ou `N/A` quand une classe n'a pas de
photométrie par époque), et la ligne de l'étoile de Boyajian indique `PASS` ou `N/A`. Un
`FAIL` arrête l'analyse jusqu'à une révision de la méthode dans une nouvelle version datée
du pré-enregistrement.

## 5. Injection et récupération (étoiles témoins seulement)

Pour chaque candidat notable, par exemple A :

```bash
uv run --env-file .env dyson-swarm-search injection-recovery A
```

Cette commande télécharge et met en cache les courbes de lumière DR4 des 1 000 étoiles
témoins du candidat, ce qui teste la chaîne de données DR4 sur des étoiles témoins
seulement (Aveugle, point 2). Réussite : les deux critères pré-enregistrés affichent
`PASS` (accord des graines à 0,05 près, efficacité qui ne baisse pas de plus de 0,05 quand
la fraction de couverture augmente). Un `FAIL` arrête l'analyse.

## 6. Témoin négatif (étoiles témoins seulement)

```bash
uv run --env-file .env dyson-swarm-search negative-control
```

Pour chaque candidat notable, la fraction de ses étoiles témoins trouvées variables face
aux autres, sans charger la courbe de lumière du candidat. Réussite : `PASS` pour chaque
candidat (taux au plus égal à α plus trois écarts-types binomiaux). Un `FAIL` signifie que
le verdict de ce candidat ne serait pas interprétable : s'arrêter et le signaler avant la
notation.

## 7. Notation (une seule fois)

Seulement après la réussite des étapes 2 à 6, pour tous les candidats notables à la fois :

```bash
uv run --env-file .env dyson-swarm-search control
uv run --env-file .env dyson-swarm-search robustness
```

`control` affiche, par candidat, les p-valeurs, l'intervalle de pente de couleur, le
verdict et la ligne du **témoin négatif** ; `robustness` affiche les verdicts aux échelles
de tolérance 0,5, 1 et 2. Les deux écrivent un CSV dans `data/results/` avec la version du
code, le schéma Gaia et l'heure.

- La ligne du témoin négatif de `control` doit reproduire l'étape 6 (même échantillon
  témoin à l'échelle 1). Une différence signifie que l'échantillon témoin a changé :
  s'arrêter et le signaler.
- L'exécution **n'est pas** répétée pour obtenir un autre résultat. Si elle plante avant
  d'afficher un verdict, relancer la même commande : les données en cache sont réutilisées
  et rien n'a été vu.

## 8. Si quelque chose échoue avant l'étape 7

- **Problème de code dans la chaîne de données DR4** (étapes 2, 3, 5, 6) : le corriger, le
  tester sur des étoiles témoins seulement, publier une nouvelle version et reprendre à
  l'étape 1 avec ce tag. C'est l'adaptation prévue par le point 2 de la section Aveugle ;
  noter la release dans le journal d'exécution.
- **Critère de réussite non atteint** (étapes 4, 5, 6) : s'arrêter. Changer une statistique,
  un seuil ou un critère demande une nouvelle version datée du pré-enregistrement avant de
  noter le moindre candidat.

## 9. Archiver et publier

Garder `data/results/*.csv`, `data/logs/run.log` et `data/queries/` (résultats ADQL en
cache, avec leur requête dans les métadonnées du fichier). Les publier avec les résultats,
en citant le tag de la release et la version 3 du pré-enregistrement, avec la version 2
qu'elle révise ([10.5281/zenodo.24754339](https://doi.org/10.5281/zenodo.24754339)) et
l'exécution échouée des contrôles positifs avec 0.10.1. Un verdict
d'assombrissement gris n'est annoncé que comme cible de suivi, jamais comme une détection
(pré-enregistrement, Résultats).
