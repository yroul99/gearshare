# Fiche feature — Avis sur les prêts terminés

**Statut** : validée par Yoan le 20 décembre 2026, après le début du code (voir le journal)
**Auteur** : Yoan Roul, avec Claude Code (skill `fiche-feature`)
**Date** : 20 décembre 2026

## 1. Le problème

Les emprunteurs ne savent rien de la fiabilité d'un prêt avant de s'engager, et un prêteur sérieux n'a
aucun moyen de le montrer.

Signal (enquête fournie par le sujet) : six utilisateurs sur dix hésitent à emprunter à quelqu'un qu'ils
ne connaissent pas ; plusieurs prêteurs regrettent de ne pas pouvoir « se faire une réputation ».

## 2. L'hypothèse et la métrique

> *Si les emprunteurs voient comment se sont passés les prêts précédents, alors ils réserveront plus
> souvent le matériel qu'ils consultent.*

- **Métrique** : part des annonces consultées qui donnent lieu à une réservation, avant et après.
- **Garde-fou** : part des prêts terminés qui reçoivent un avis. Trop faible, la métrique ne dit rien.

## 3. Les utilisateurs concernés

- **Emprunteur** : se rassurer avant de réserver, puis partager son expérience.
- **Prêteur** : clôturer ses prêts et faire valoir son sérieux.
- **Visiteur** : juger la plateforme avant de créer un compte.

## 4. User stories et critères d'acceptation

### US-01 — Clôturer un prêt

En tant que prêteur, je veux déclarer un prêt terminé afin que l'emprunteur puisse donner son avis.

```text
AC-01.1  Given une réservation active sur mon matériel
         When  je la clôture
         Then  elle est affichée comme terminée

AC-01.2  Given une réservation active
         When  une personne non connectée tente de la clôturer
         Then  la demande est refusée et la réservation reste active

AC-01.3  Given une réservation active dont je suis l'emprunteur, ou qui ne me concerne pas
         When  je tente de la clôturer
         Then  la demande est refusée et la réservation reste active

AC-01.4  Given une réservation déjà annulée ou déjà terminée sur mon matériel
         When  je tente de la clôturer
         Then  la demande est refusée et son état ne change pas

AC-01.5  Given une réservation qui n'existe pas
         When  je tente de la clôturer
         Then  la demande est refusée

AC-01.6  Given une réservation active dont le premier jour n'est pas arrivé
         When  je tente de la clôturer
         Then  la demande est refusée : je peux seulement l'annuler

AC-01.7  Given une réservation active dont la date de fin est passée
         When  le prêteur ou l'emprunteur tente de l'annuler
         Then  la demande est refusée : le prêteur peut seulement la clôturer
```

### US-02 — Laisser un avis

En tant qu'emprunteur, je veux noter un prêt terminé afin d'informer les futurs emprunteurs.

```text
AC-02.1  Given un prêt terminé dont je suis l'emprunteur
         When  je laisse une note de 4 et un commentaire
         Then  l'avis est enregistré et visible sur l'annonce

AC-02.2  Given un prêt terminé dont je suis l'emprunteur
         When  je laisse une note sans commentaire
         Then  l'avis est enregistré

AC-02.3  Given un prêt terminé
         When  une personne non connectée tente de laisser un avis
         Then  la demande est refusée

AC-02.4  Given un prêt terminé dont je ne suis pas l'emprunteur, même si j'en suis le prêteur
         When  je tente de laisser un avis
         Then  la demande est refusée

AC-02.5  Given un prêt encore actif, ou annulé, dont je suis l'emprunteur
         When  je tente de laisser un avis
         Then  la demande est refusée car le prêt n'est pas terminé

AC-02.6  Given un prêt que j'ai déjà noté
         When  je tente de laisser un second avis
         Then  la demande est refusée et le premier avis reste inchangé

AC-02.7  Given un prêt terminé dont je suis l'emprunteur
         When  je donne une note hors de 1 à 5, une note non entière ou un commentaire de plus de
               1000 caractères
         Then  la demande est refusée et rien n'est enregistré

AC-02.8  Given une réservation qui n'existe pas
         When  je tente de laisser un avis
         Then  la demande est refusée
```

### US-03 — Voir la réputation d'une annonce

En tant que visiteur, je veux voir les avis d'une annonce afin de décider si je peux réserver sereinement.

```text
AC-03.1  Given un matériel qui a reçu les notes 5 et 4
         When  je consulte le catalogue ou l'annonce, même sans être connecté
         Then  je vois une moyenne de 4,5 et 2 avis

AC-03.2  Given un matériel sans avis
         When  je consulte le catalogue ou l'annonce
         Then  je vois qu'il n'y a pas encore d'avis, et non une moyenne de 0

AC-03.3  Given un matériel qui a reçu des avis
         When  je consulte l'annonce
         Then  je vois, du plus récent au plus ancien, la note, le commentaire, la date et le nom affiché
               de l'auteur, mais jamais son email

AC-03.4  Given un matériel qui n'existe pas
         When  je demande ses avis
         Then  la demande est refusée
```

## 5. Hors périmètre

- Modifier ou supprimer un avis.
- Noter l'emprunteur.
- Signaler ou modérer un avis, y répondre.
- Trier ou filtrer les annonces par note.
- Une note globale par prêteur, toutes annonces confondues.
- Clôturer automatiquement, ou relancer le prêteur qui oublie de le faire.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données | Table `avis` : `UNIQUE` sur la réservation, `CHECK` sur la note, clé étrangère. Migration additive |
| Modèle métier | Clôture (prêteur, réservation active) ; avis (emprunteur, prêt terminé, un seul) : dans les services |
| API | Clôture : le changement de statut existant n'accepte que l'annulation, à étendre. Création et lecture des avis ; moyenne et nombre ajoutés à la lecture d'un item ; une réservation lue indique si l'avis est déjà déposé |
| Autorisation | Clôturer : propriétaire du matériel. Noter : emprunteur. Lire : public |
| Frontend | Annonce : bouton « Clôturer », formulaire d'avis, liste des avis. Catalogue : moyenne et nombre |
| Prérequis absents de l'existant | **Aucune route ne fait passer une réservation à `terminee`** : le statut existe en base mais reste inatteignable. C'est l'objet de l'US-01 |

### 6.2. Risques

- Sécurité : un commentaire est un texte libre affiché à tous ; il doit être échappé. L'auteur vient du
  jeton. La lecture publique ne doit pas exposer d'email.
- Données existantes : aucune n'est modifiée. Supprimer un matériel supprime ses réservations, donc ses
  avis : un prêteur peut effacer une mauvaise réputation en republiant son annonce. Accepté pour le MVP ;
  **levé depuis** par la feature [mon espace](../mon-espace/fiche.md), qui interdit cette suppression.
- Performance : la moyenne ne doit pas coûter une requête par annonce dans le catalogue.

### 6.3. Taille estimée

M : une table et trois écrans modifiés, mais une seule règle d'état nouvelle et aucune donnée à reprendre.

## 7. Options et compromis

Décisions prises par Yoan le 20 décembre 2026, sur les recommandations de l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment un prêt devient-il terminé ? | Le prêteur le clôture | Automatique à la date de fin | **A.** Explicite et testable. B supposerait que le matériel est rendu à l'heure, et changerait un état sans écriture en base |
| Un avis est-il modifiable ? | Non, un seul par prêt | Oui | **A.** Modifier impose un historique et des règles anti-abus, inutiles pour tester l'hypothèse |
| Où vit la moyenne ? | Calculée à la lecture | Stockée sur l'annonce | **A.** Toujours juste. B oblige à la garder cohérente, pour un gain nul à ce volume |

Deux choix repris du sujet du TP : seul l'emprunteur note, et la moyenne est affichée par annonce.

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02, US-03.
- **V2** : note globale du prêteur ; notation de l'emprunteur par le prêteur.
- **Plus tard** : modification pendant 48 h, modération, tri par note, relance de clôture.

## 9. Questions ouvertes

- Aucune. Clôturer un prêt qui n'a pas encore commencé, d'abord permis, est interdit depuis la refonte des pages
  (AC-01.6) : sinon un avis pouvait être donné sur un prêt qui n'a pas eu lieu. De même, annuler un prêt fini est
  interdit (AC-01.7) : sinon le prêteur pouvait empêcher un mauvais avis.
