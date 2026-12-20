# Review — Mon espace

Relecture faite par l'agent `relecteur` dans un contexte neuf, sur la branche `feature/mon-espace`, avec la
fiche et le plan.

## Défauts remontés

| # | Défaut | Gravité | Décision |
|---|---|---|---|
| 1 | « À clôturer » s'affichait aussi chez l'emprunteur, à côté du seul bouton « Annuler » : il pouvait annuler en croyant clôturer, et perdre son droit de noter | Moyenne | Corrigé : mention réservée au prêteur |
| 2 | Une annonce se supprimait en un clic, juste à côté de « Modifier » | Mineure | Corrigé : confirmation demandée |
| 3 | Réserver une annonce pendant sa suppression donnait une erreur 500 | Mineure | Corrigé (`404`), avec un test |
| 4 | Un tiers qui envoyait des données invalides recevait le formulaire au lieu du refus | Mineure | Corrigé : le droit est vérifié avant de réafficher le formulaire |
| 5 | Lignes trop longues, review annoncée mais absente | Mineure | Corrigé dans le README ; les longues lignes de HTML sont laissées, les couper nuirait à la lecture |
| 6 | « Aujourd'hui » était calculé en UTC : décalage d'une à deux heures après minuit | Mineure | Corrigé : le backend est à l'heure de Paris |
| 7 | Ouvrir l'adresse d'une action (`GET /items/{id}/supprimer`) affichait du JSON brut | Remarque | Corrigé, ainsi que pour toute adresse inconnue |
| 8 | Un prêt qui n'a pas commencé peut être clôturé, donc noté, et cette page rend le geste plus facile | Remarque | Permis par la fiche « avis » (section 9) |

## Les tests protègent-ils vraiment les règles ?

8 règles cassées dans une copie du code : 7 détectées (historique effacé avec l'annonce, rôles mélangés, dernier
jour compté comme un retard, statut ignoré, email exposé, une requête par ligne, filtre par propriétaire ignoré).
La huitième, retirer la vérification du service avant une suppression, ne change rien : la contrainte de la base
refuse aussi, avec le même message. Le relecteur a fait 18 autres essais et abouti au même constat.

## Recette

Les 9 points du plan ont été joués à travers le frontend par un script qui remplit les formulaires comme un
navigateur, puis complétés par les défauts 1, 2, 4 et 7.
