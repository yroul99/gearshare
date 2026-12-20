# Review — Nouvelle interface

Relecture faite par l'agent `relecteur` dans un contexte neuf, sur la branche `feature/refonte-front`, avec la
fiche et le plan. Il a ouvert 18 pages dans Chrome, à quatre largeurs.

## Défauts remontés

| # | Défaut | Gravité | Décision |
|---|---|---|---|
| 1 | Un nom affiché de 80 lettres sans espace élargissait tout le catalogue à 1204 pixels sur téléphone | Moyenne | Corrigé : le nom se coupe |
| 2 | Une date limite (`9999-12-31T00:00:00-23:59`), acceptée par l'API, donnait une erreur 500 | Moyenne | Corrigé, avec un test |
| 3 | Si une seule des trois adresses de démonstration existait déjà, la commande changeait le mot de passe de ce compte et annonçait un succès | Moyenne | Corrigé : elle refuse et ne touche à rien, avec un test |
| 4 | « Proposer un objet », puis « Créer un compte » : on arrivait au catalogue, pas au formulaire | Moyenne | Corrigé, avec un test |
| 5 | Une réservation au-delà de trois mois laissait croire le calendrier vide | Moyenne | Corrigé : la légende dit « sur les trois prochains mois » ; la liste au-dessus montre tout |
| 6 | Sur téléphone, « Se déconnecter » est affiché en premier mais atteint en dernier au clavier | Mineure | Laissé : l'inverse gênerait le clavier sur ordinateur, où il sert bien plus |
| 7 | Contraste trop faible des jours passés | Mineure | Corrigé |
| 8 | « Aller au contenu » sautait le titre et la recherche du catalogue | Mineure | Corrigé |
| 9 | L'unité du tarif maximum disparaissait à la saisie | Mineure | Corrigé |
| 10 | Boutons « Annuler » et « Clôturer » indistinguables d'une ligne à l'autre pour un lecteur d'écran | Mineure | Corrigé |
| 11 | Deux critères mal couverts par les tests | Mineure | Corrigé ; les tests ont toujours besoin de l'heure de Paris, fournie par Compose |
| 12 | Étapes 2 et 3 dans un seul commit | Mineure | Laissé : les pages n'auraient pas marché sans les formats |
| 13 | Le README ne disait pas d'ouvrir un second terminal | Mineure | Corrigé |

Un quatorzième point vient de la lecture des captures : « Clôturer » était le bouton mis en avant même pour un
prêt qui n'a pas commencé. Il ne l'est plus que pour un prêt à clôturer.

## Les tests protègent-ils vraiment les pages ?

13 règles cassées une par une dans une copie du frontend, 13 détectées : jour de retour compté comme pris,
aujourd'hui grisé, heure UTC, centimes, date inhabituelle, formulaire montré au prêteur ou au visiteur,
proposer sans compte, faux message de succès, « À clôturer » chez l'emprunteur, avis proposé deux fois, virgule
du tarif, dates perdues vers l'annonce.

## Recette

- Les recettes des avis, de « Mon espace » et de la recherche ont été rejouées sur les nouvelles pages.
- Chrome, à 320, 375 et 1280 pixels : aucun débordement.
- Au clavier seul : « Aller au contenu », puis une réservation complète.
- Non vérifié : Safari, Firefox, un vrai lecteur d'écran.

## Après la critique des pages (étape 5)

Les tests étaient verts, mais la critique du catalogue et de l'annonce, demandée par Yoan, a donné 23 sur 40 :
un objet indisponible invitait à se connecter, le total n'était écrit nulle part, annuler partait au premier
clic. Corrections dans la section 6 du [plan](plan.md), puis seconde relecture en contexte neuf.

| # | Défaut | Gravité | Décision |
|---|---|---|---|
| 1 | La légende « sur les trois prochains mois » avait disparu : pour des dates lointaines, la page renvoyait à un calendrier où rien n'était marqué | Moyenne | Corrigé : le calendrier commence aux dates choisies si elles sont loin, et la légende ne montre que ce qui est visible |
| 2 | La confirmation ne disait pas qu'annuler un prêt commencé supprime le droit de donner un avis | Moyenne | Corrigé |
| 3 | « Pas d'annulation après la fin » n'existait que dans les pages : une requête directe du prêteur pouvait empêcher un mauvais avis | Moyenne | Corrigé dans l'API, sur décision de Yoan (fiche « avis », AC-01.7) |
| 4 | Quatre régressions possibles laissaient les tests verts, dont « Voir le total » qui aurait réservé | Moyenne | Tests ajoutés |
| 5 | Aujourd'hui presque invisible parmi les dates choisies | Moyenne | Corrigé : contour jaune, dates choisies soulignées |
| 6 | Une adresse tapée à la main affichait de faux messages de succès | Mineure | Corrigé pour un visiteur ; un utilisateur connecté ne peut tromper que lui-même |
| 7 | La confirmation d'une réservation n'expirait jamais | Mineure | Corrigé : plus rien une fois le prêt commencé |
| 8 | Erreur 500 de l'API sur un identifiant de vingt chiffres, présente depuis le début | Mineure | Corrigé : 422 |
| 9 | Un visiteur n'a le total qu'en passant par la recherche datée | Mineure | Laissé, précisé dans la fiche |
| 10 | Le champ refusé ne prend peut-être pas le focus après « Voir le total » | Mineure | Laissé : la page s'ouvre sur le message |
| 11 | « Retour au catalogue » garde les dates, pas le mot cherché | Mineure | Laissé |
| 12 | Documentation en retard sur le code | Mineure | Corrigé |

20 nouvelles règles cassées une par une dans une copie du frontend : 18 détectées au premier passage. Les deux
autres ont montré des tests trop faibles (total d'un objet indisponible, emplacement du message de refus),
renforcés depuis.
