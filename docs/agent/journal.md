# Journal de l'usage de l'agent

Outil : Claude Code (modèle Opus 5.5). Projet réalisé seul : la relecture de chaque PR est faite par un agent
au contexte neuf ; je valide les fiches, les plans et chaque fusion. Ce journal est tenu par l'agent au fil du travail, à partir de ce qui s'est
réellement passé. Les séances 1 à 5 ont leurs propres documents de review (voir le [README](../../README.md)).

## 20 décembre 2026 — Mise à niveau (PR 1)

**Prompt**

> normalement, il ne reste que le tp6 a faire, et de rajouter des features et ameliorer le front-end, c'est
> ça? et aussi je vise 20/20 a mon rendu de travail, comment on s'organise?

**Ce que l'agent a fait** : comparer le dépôt aux consignes, démarrer un clone neuf, puis proposer un ordre.

| Constat | D'où il vient | Correction |
|---|---|---|
| `GET /reservations` montrait toutes les réservations à tout compte connecté | Code de la séance 5, écrit avec un agent ; la matrice d'autorisation et ses tests validaient ce comportement | Réservations limitées à l'emprunteur et au prêteur, créneaux publics sans identité |
| Deux demandes simultanées pouvaient réserver le même créneau | Vérification faite seulement en Python | Contrainte d'exclusion PostgreSQL, testée avec 8 demandes simultanées |
| PostgreSQL 16 au lieu de 17, README du TP1 | Restes des premières séances | Corrigés |

**Erreur de l'agent** : il a annoncé que passer à PostgreSQL 17 effacerait ma base locale. C'était faux, ce
dossier n'en avait pas ; il l'a vu en listant les volumes, ce qu'il aurait dû faire avant de l'affirmer.

## 20 décembre 2026 — Avis sur les prêts terminés

**Décisions** : l'agent a proposé trois choix (clôture par le prêteur, avis non modifiable, moyenne calculée à
la lecture), chacun avec une recommandation et sa raison. Réponse :

> oui tu peux et je suis tes conseils

**Prompt du planificateur** (contexte séparé, lecture seule)

> Lis `.claude/agents/planificateur.md` et endosse ce rôle à la lettre : lecture seule, uniquement Read, Grep et
> Glob, aucun fichier créé ou modifié, aucune commande lancée, aucun sous-agent. La fiche est
> `docs/features/avis/fiche.md` ; ses décisions (section 7) sont tranchées. Rends le plan d'implémentation
> complet en Markdown […]. Termine par la section « Questions » si nécessaire.

Ce qu'il a trouvé et que la fiche ne disait pas :

- trois tests existants allaient échouer, dont un qui interdisait explicitement la clôture ;
- sans cascade dans SQLAlchemy, supprimer une annonce notée aurait échoué ;
- le frontend affichait « déjà annulée » pour tout conflit, y compris sur un prêt clôturé.

**Écart avec le flow** : l'agent a commencé à coder avant que j'aie relu la fiche et le plan, faute de temps. Les
décisions structurantes étaient prises, mais la porte « plan validé » a été franchie après coup.

**Le bug le plus instructif** : un test a échoué dans la suite complète, puis réussi seul. Relancer aurait suffi à
le masquer. En répétant la suite, l'échec est revenu sur un autre test, toujours avec un `401`. Cause mesurée :
l'horloge du conteneur recule parfois d'une seconde, et le jeton tout juste émis semblait venir du futur. Le
défaut datait de la séance 5. Détail dans [securite.md](../securite.md).

La relecture et les règles cassées volontairement sont dans [la review de la feature](../features/avis/review.md).

## 20 décembre 2026 — Mon espace

**Décisions** : trois choix proposés par l'agent avec sa recommandation. Réponse : « a partout ».

**Ce que le planificateur a trouvé** : la décision « refuser de supprimer une annonce déjà réservée » inverse un
test écrit deux heures plus tôt pour les avis, et lève une limite que la fiche « avis » acceptait.

**Ce que la relecture a trouvé** : la mention « À clôturer », pensée pour le prêteur, s'affichait aussi chez
l'emprunteur, juste à côté du bouton « Annuler ». En cliquant dessus, il aurait perdu son droit de noter. Les
tests étaient verts et la recette aussi : elle vérifiait que le prêteur voyait la mention, pas que
l'emprunteur ne la voyait pas. Détail dans [la review](../features/mon-espace/review.md).

## 20 décembre 2026 — Recherche par dates

**Décisions** : trois choix proposés par l'agent avec sa recommandation. Réponse : « a partout ».

**Ce que le planificateur a trouvé** : refuser de réserver à une date passée, décision anodine dans la fiche,
cassait une dizaine de tests existants, dont certains auraient pu rester verts pour une mauvaise raison. Il les a
listés un par un avec leur adaptation.

**Ce que la relecture a trouvé** : un visiteur non connecté voyait le formulaire de réservation rempli avec ses
dates, cliquait sur « Réserver », et perdait tout à la connexion. Le critère et la recette passaient, parce qu'ils
suivaient le lien « Connectez-vous » et non le geste naturel. Détail dans
[la review](../features/recherche/review.md).

## 20 décembre 2026 — Nouvelle interface

**Décisions** : direction visuelle, CSS écrit à la main et commande de démonstration choisis par l'agent, à valider
dans la pull request.

**Ce que les captures ont montré** : les tests et les recettes étaient verts, mais la première série de captures
révélait six défauts, dont un onglet coupé et des champs qui dépassaient sur téléphone. Aucun test ne les voyait.

**Ce que la relecture a trouvé** : les données de démonstration étaient trop sages. Avec un nom de 80 lettres
sans espace, accepté par l'API, tout le catalogue débordait pour tous les visiteurs. Détail dans
[la review](../features/refonte-front/review.md).

**Ce que l'agent a ajouté sans qu'on le demande** : les données de démonstration et les tests du frontend, qui
n'en avait aucun.

### La critique, après les tests verts

**Prompt**

> /impeccable critique le catalogue et la page d'annonce

Résultat : 23 sur 40, avec cinq problèmes importants qu'aucun test ne voyait. L'agent a posé quatre questions ;
j'ai choisi de tout corriger, de ne pas faire payer le jour de retour, et d'exiger une confirmation avant
d'annuler ou de clôturer.

**L'erreur de l'agent la plus instructive** : en corrigeant ces problèmes, il a supprimé la légende « sur les
trois prochains mois », ajoutée deux heures plus tôt à la demande de la première relecture. La seconde relecture
l'a retrouvé en relisant l'ancienne review. Aucun test ne protégeait cette phrase.

**Ce que j'ai vu moi-même** : des annonces « WWWW » et « XXXX » dans le catalogue. C'étaient les données d'essai
de l'agent relecteur, restées dans ma base. Il a maintenant interdiction d'en créer.
