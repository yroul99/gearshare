# Fiche feature — Mon espace

**Statut** : validée par Yoan le 20 décembre 2026, une fois le code écrit
**Auteur** : Yoan Roul, avec Claude Code (skill `fiche-feature`)
**Date** : 20 décembre 2026

## 1. Le problème

Un utilisateur ne retrouve pas ce qu'il a réservé, ni ce qu'on lui a réservé : ses réservations ne
s'affichent que sur la page de chaque annonce, à condition de se souvenir laquelle. Un prêteur ne peut pas
non plus corriger une annonce depuis le site.

Signal (constaté dans l'application, pas issu d'une enquête) : aucune page ne liste les réservations d'un
utilisateur, et aucun écran ne permet de modifier une annonce alors que l'API le permet.

## 2. L'hypothèse et la métrique

> *Si prêteurs et emprunteurs voient au même endroit ce qui les concerne, alors ils clôtureront leurs prêts
> et laisseront des avis au lieu de les oublier.*

- **Métrique** : part des réservations dont la date de fin est passée et qui sont clôturées sous 7 jours.

## 3. Les utilisateurs concernés

- **Emprunteur** : savoir ce qu'il a réservé, quand le rendre, et quoi noter.
- **Prêteur** : savoir qui emprunte quoi, clôturer, tenir ses annonces à jour.

## 4. User stories et critères d'acceptation

### US-01 — Suivre mes emprunts

En tant qu'emprunteur, je veux voir tous mes emprunts afin de savoir ce que je dois rendre et noter.

```text
AC-01.1  Given des emprunts en cours ou à venir, et d'autres terminés ou annulés
         When  j'ouvre mon espace
         Then  je les vois dans deux listes séparées, avec le matériel, le prêteur, les dates et l'état

AC-01.2  Given un emprunt terminé que je n'ai pas encore noté
         When  j'ouvre mon espace
         Then  on me propose de laisser un avis ; ce n'est plus proposé une fois l'avis donné

AC-01.3  Given des emprunts faits par d'autres que moi
         When  j'ouvre mon espace
         Then  je ne les vois pas

AC-01.4  Given que je ne suis pas connecté
         When  j'ouvre mon espace
         Then  on me demande de me connecter, puis j'arrive dans mon espace
```

### US-02 — Suivre les prêts de mon matériel

En tant que prêteur, je veux voir qui a réservé mon matériel afin de préparer et de clôturer mes prêts.

```text
AC-02.1  Given des réservations sur plusieurs de mes annonces
         When  j'ouvre mes prêts
         Then  je les vois toutes, avec le nom affiché de l'emprunteur, mais pas son email

AC-02.2  Given un prêt actif dont la date de fin est passée
         When  j'ouvre mes prêts
         Then  il est signalé comme à clôturer

AC-02.3  Given un prêt actif et en cours
         When  je le clôture ou l'annule depuis mon espace
         Then  je reste dans mon espace et son nouvel état est affiché

AC-02.4  Given des réservations sur le matériel d'un autre
         When  j'ouvre mes prêts
         Then  je ne les vois pas
```

### US-03 — Gérer mes annonces

En tant que prêteur, je veux corriger ou retirer une annonce afin qu'elle reste juste.

```text
AC-03.1  Given plusieurs annonces, dont certaines à moi
         When  j'ouvre mes annonces
         Then  je ne vois que les miennes, y compris celles marquées indisponibles

AC-03.2  Given une de mes annonces
         When  je modifie son titre, sa description, son tarif ou sa disponibilité
         Then  les changements sont visibles dans le catalogue

AC-03.3  Given l'annonce d'un autre
         When  je tente de la modifier ou de la supprimer
         Then  la demande est refusée et l'annonce ne change pas

AC-03.4  Given une de mes annonces
         When  je saisis un tarif négatif ou un titre trop court
         Then  la modification est refusée, l'erreur est expliquée et ma saisie est conservée

AC-03.5  Given une de mes annonces qui a déjà été réservée
         When  je tente de la supprimer
         Then  la suppression est refusée et on me propose de la rendre indisponible
```

## 5. Hors périmètre

- Modifier son profil, son email ou son mot de passe.
- Notifications et rappels par email.
- Modifier les dates d'une réservation.
- Export de l'historique, statistiques de revenus.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données | Aucune nouvelle table. Selon la décision 2, la suppression d'un matériel ne doit plus emporter ses réservations |
| Modèle métier | Refus de supprimer un matériel déjà réservé |
| API | Filtrer les réservations par rôle (emprunteur ou prêteur) ; filtrer les annonces par propriétaire ; enrichir une réservation du matériel, du prêteur, de l'emprunteur et de l'existence d'un avis |
| Autorisation | Inchangée : chacun ne voit que ses réservations |
| Frontend | Trois pages, un formulaire de modification, un lien dans l'en-tête |
| Prérequis absents de l'existant | Une réservation lue ne contient que des identifiants : ni titre, ni nom. **Aucun écran n'appelle les routes de modification et de suppression d'une annonce** |

### 6.2. Risques

- Sécurité : ne pas exposer d'email en enrichissant la réservation.
- Données existantes : aujourd'hui, supprimer une annonce efface l'historique et les avis des emprunteurs.
- Performance : titre, noms et avis doivent être chargés sans une requête par ligne.

### 6.3. Taille estimée

M : peu de règles nouvelles, mais plusieurs écrans.

## 7. Options et compromis

Décisions prises par Yoan le 20 décembre 2026, sur les recommandations de l'agent.

| Question | Option A | Option B | Recommandation de l'agent | Décision et raison |
|---|---|---|---|---|
| 1. Une page ou plusieurs ? | Trois pages reliées par des onglets | Une seule longue page | A : chaque page a un seul sujet et une adresse propre | **A**, pour cette raison |
| 2. Supprimer une annonce déjà réservée ? | Refusé, on la rend indisponible | Autorisé, l'historique disparaît | A : l'historique et les avis appartiennent aussi à l'emprunteur | **A**, pour cette raison |
| 3. Le prêteur voit-il l'email de l'emprunteur ? | Non, son nom affiché | Oui, pour organiser la remise | A : donnée personnelle, sans consentement demandé | **A**, pour cette raison |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02, US-03.
- **V2** : rappels de fin de prêt ; mise en contact avec accord des deux parties.
- **Plus tard** : modification du profil, export.

## 9. Questions ouvertes

- Aucune bloquante.
