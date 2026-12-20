---
name: fiche-feature
description: Rédige la fiche d'une nouvelle fonctionnalité de GearShare dans
  docs/features/<nom>/fiche.md. À utiliser dès qu'on parle d'ajouter une fonctionnalité, ou qu'on
  demande de la cadrer, spécifier, décrire ou d'en écrire la spec ou la PRD, avant tout plan ou tout code.
---

# Rédiger une fiche feature

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois, sur : le problème,
   les utilisateurs, les cas de refus, ce qui est hors périmètre. Si la demande y répond déjà, ne
   repose pas la question.
2. Lis le code concerné (modèles, services, routers, templates) pour remplir l'évaluation technique.
   Signale explicitement tout prérequis absent de l'existant, par exemple un état qu'aucune route ne
   permet d'atteindre.
3. Remplis `docs/templates/fiche-feature.md` et écris le résultat dans `docs/features/<nom>/fiche.md`.
4. Dans « Options et compromis », propose des options et ta recommandation, mais laisse la colonne
   « Décision » vide : c'est à l'utilisateur de trancher.
5. Chaque user story a au moins un critère de refus. Passe en revue : non connecté, pas le droit,
   ressource absente, mauvais état, doublon, donnée invalide.
6. Les critères décrivent ce qu'un utilisateur observe : ni route, ni code HTTP, ni nom de table.
7. Formule un problème, pas une solution. Si le besoin arrive sous forme de solution, remonte au
   problème et dis-le.
8. N'invente ni chiffre ni retour utilisateur. Un signal supposé est présenté comme une supposition.
9. Laisse le statut à « brouillon ». Seul l'utilisateur passe une fiche à « validée ».
