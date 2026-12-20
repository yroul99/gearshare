# Fiche feature — Une interface qu'on a envie d'utiliser

**Statut** : validée par Yoan le 20 décembre 2026, une fois le code écrit
**Auteur** : Yoan Roul, avec Claude Code (skill `fiche-feature`)
**Date** : 20 décembre 2026

## 1. Le problème

Les écrans fonctionnent, mais ils n'ont jamais été pensés ensemble : tableaux bruts, dates au format
`2027-01-12`, prix à l'anglaise, tous les boutons identiques. Les jours déjà pris se lisent dans une liste de
dates, et un catalogue vide accueille quiconque démarre le projet.

## 2. L'hypothèse et la métrique

> *Si l'emprunteur voit d'un coup d'œil le prix, la note et les jours libres, alors il réservera sans
> tâtonner.*

- **Métrique** : part des demandes de réservation refusées parce que le créneau est déjà pris.
- **Garde-fou** : aucune action existante ne devient plus longue à atteindre.

## 3. Les utilisateurs concernés

- **Emprunteur**, souvent sur téléphone ; **prêteur**, qui gère plusieurs demandes ; **visiteur**.

## 4. User stories et critères d'acceptation

### US-01 — Lire une annonce et voir les jours libres

```text
AC-01.1  Given un matériel réservé du 10 au 15
         When  j'ouvre son annonce
         Then  un calendrier montre les jours 10 à 14 pris et le 15 libre

AC-01.2  Given une date ou un prix affiché
         When  je le lis
         Then  il est écrit à la française : « 12 janv. 2027 », « 8,50 € »

AC-01.3  Given un avis publié à 23 h 30 UTC
         When  je lis sa date
         Then  c'est celle de Paris, donc le lendemain

AC-01.4  Given des dates choisies et un jour déjà pris
         When  je regarde le calendrier
         Then  aujourd'hui, mes dates et les jours pris se distinguent, et pas seulement par la couleur

AC-01.5  Given un emprunteur connecté, un matériel à 8,50 € par jour et des dates du 24 au 28
         When  je demande le total
         Then  je lis « 4 jours, 34 € » avant de réserver : le jour de retour n'est pas payé

AC-01.6  Given un matériel indisponible
         When  j'ouvre son annonce, connecté ou non
         Then  elle le dit, sans m'inviter à me connecter ni à choisir des dates
```

### US-02 — Utiliser l'application sur téléphone et au clavier

```text
AC-02.1  Given un écran de 375 pixels de large
         When  j'ouvre n'importe quelle page
         Then  rien ne déborde et chaque action reste atteignable

AC-02.2  Given une navigation au clavier
         When  je parcours une page
         Then  l'élément actif est toujours visible et un lien mène droit au contenu
```

### US-03 — Ne pas perdre sa saisie faute de compte

```text
AC-03.1  Given un visiteur non connecté
         When  il veut proposer un objet
         Then  il se connecte d'abord, puis arrive sur le formulaire

AC-03.2  Given une réservation en cours
         When  je clique sur « Annuler » ou « Clôturer »
         Then  je lis les conséquences et je dois confirmer ; un message dit ensuite ce qui a été fait

AC-03.3  Given un prêt à venir, en cours ou fini
         When  je le consulte comme prêteur
         Then  je ne vois que les actions possibles : pas de clôture avant le début, ni d'annulation après la fin
```

### US-04 — Découvrir l'application avec des données

```text
AC-04.1  Given une base vide
         When  je lance la commande de démonstration
         Then  trois comptes, des annonces, des prêts dans chaque état et des avis existent

AC-04.2  Given une base déjà remplie par cette commande
         When  je la relance
         Then  rien n'est créé en double et un nouveau mot de passe m'est donné
```

## 5. Hors périmètre

- Photos, catégories, thème sombre, JavaScript. Seul changement de l'API : les deux règles de 6.1.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données, autorisation | Aucun changement |
| API | Clôturer un prêt pas encore commencé, ou annuler un prêt fini, est refusé (fiche « avis », AC-01.6 et AC-01.7) |
| Backend | Une commande à part, `python -m app.demo` |
| Frontend | Feuille de style et gabarits réécrits ; formats de date et de prix ; calendrier calculé côté serveur |
| Prérequis absents de l'existant | Le frontend n'a aucun test automatique |

### 6.2. Risques

- Régression : la refonte touche toutes les pages. Les trois recettes existantes doivent être rejouées.
- Sécurité : la commande de démonstration crée des comptes. Elle ne tourne jamais seule, et son mot de passe est
  tiré au hasard, donc absent du dépôt.
- Cohérence : le calendrier compte les jours comme la réservation (jour de fin libre).

### 6.3. Taille estimée

M : deux règles d'API, mais toutes les pages.

## 7. Options et compromis

Choix de l'agent, à valider par Yoan à la lecture de la pull request.

| Question | Option A | Option B | Choix et raison |
|---|---|---|---|
| 1. Framework CSS ? | CSS écrit à la main | Tailwind ou Bootstrap | **A** : aucune étape de build, une seule feuille à lire |
| 2. Données de démonstration ? | Commande explicite | Au démarrage | **A** : une vraie base ne doit jamais recevoir de faux comptes |
| 3. Police ? | Fichier servi par l'application | Google Fonts | **A** : marche hors ligne, ne transmet rien à un tiers |

Choix de Yoan, après la critique des pages (section 6 du plan) :

| Question | Choix et raison |
|---|---|
| 4. Le jour de retour est-il payé ? | Non : il est déjà libre pour quelqu'un d'autre |
| 5. Clôturer ou annuler par erreur ? | Confirmer chaque fois ; refuser la clôture avant le début du prêt et l'annulation après la fin |

## 8. MVP et itérations suivantes

- **MVP** : US-01 à US-04. **V2** : photos, choix des dates en cliquant dans le calendrier, total affiché dans
  « Mon espace » (il faudrait garder le tarif avec la réservation : s'il change, le total d'un ancien prêt serait
  faux).

## 9. Questions ouvertes

- Aucune bloquante.
