# Review — Recherche par dates

Relecture faite par l'agent `relecteur` dans un contexte neuf, sur la branche `feature/recherche`, avec la fiche
et le plan.

## Défauts remontés

| # | Défaut | Gravité | Décision |
|---|---|---|---|
| 1 | Un visiteur non connecté voyait le formulaire prérempli ; « Réserver » l'envoyait se connecter et il perdait l'annonce et ses dates. Le prêteur voyait aussi ce formulaire, toujours refusé | Moyenne | Corrigé : formulaire réservé à qui peut réserver, sinon le lien « Connectez-vous » qui garde les dates |
| 2 | `/items/search?q=%00` et un `owner_id` énorme donnaient une erreur 500 | Moyenne | Corrigé (`422`), avec deux tests |
| 3 | Un tarif maximum trop grand recevait un message faux | Mineure | Corrigé |
| 4 | Après une reconnexion, « Votre réservation est enregistrée » pouvait se réafficher | Mineure | Corrigé |
| 5 | Deux affirmations fausses dans le plan et un commentaire (fuseau, limite de PostgreSQL) | Mineure | Corrigé |
| 6 | Fichiers modifiés hors du plan | Mineure | Voir « Écarts au plan » |
| 7 | Lignes trop longues | Mineure | Corrigé dans le README ; le HTML et les tableaux sont laissés |
| 8 | « Retour à la liste » perd les filtres | Remarque | Laissé : le bouton « Précédent » du navigateur les garde |

## Écarts au plan

- `frontend/app/main.py` : le plan oubliait le cas d'une session expirée, qui perdait aussi les dates.
- `backend/app/routers/items.py` et `test_items.py` à l'étape 5 : lignes trop longues de l'étape 4, coupées après
  coup.

## Les tests protègent-ils vraiment les règles ?

13 règles cassées une par une dans une copie du code, 13 détectées : réservation jointive comptée comme
occupée, statut ignoré, matériel indisponible montré, `%` et `_` actifs, description ignorée, un seul mot
exigé, tarif strict, total sans filtres, total égal à la page, date passée acceptée, aujourd'hui refusé, une
seule date acceptée, ordre non stable.

## Recette

Les 7 points du plan ont été joués à travers le frontend par un script qui remplit les formulaires comme un
navigateur. Les recettes des avis et de « Mon espace » ont été rejouées ensuite.
