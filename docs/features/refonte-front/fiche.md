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

- Photos, catégories, thème sombre, JavaScript, changement de l'API.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données, API, autorisation | Aucun changement |
| Backend | Une commande à part, `python -m app.demo` |
| Frontend | Feuille de style et gabarits réécrits ; formats de date et de prix ; calendrier calculé côté serveur |
| Prérequis absents de l'existant | Le frontend n'a aucun test automatique |

### 6.2. Risques

- Régression : la refonte touche toutes les pages. Les trois recettes existantes doivent être rejouées.
- Sécurité : la commande de démonstration crée des comptes. Elle ne tourne jamais seule, et son mot de passe est
  tiré au hasard, donc absent du dépôt.
- Cohérence : le calendrier compte les jours comme la réservation (jour de fin libre).

### 6.3. Taille estimée

M : aucun changement d'API, mais toutes les pages.

## 7. Options et compromis

Choix de l'agent, à valider par Yoan à la lecture de la pull request.

| Question | Option A | Option B | Choix et raison |
|---|---|---|---|
| 1. Framework CSS ? | CSS écrit à la main | Tailwind ou Bootstrap | **A** : aucune étape de build, une seule feuille à lire |
| 2. Données de démonstration ? | Commande explicite | Au démarrage | **A** : une vraie base ne doit jamais recevoir de faux comptes |
| 3. Police ? | Fichier servi par l'application | Google Fonts | **A** : marche hors ligne, ne transmet rien à un tiers |

## 8. MVP et itérations suivantes

- **MVP** : US-01 à US-04. **V2** : photos, choix des dates en cliquant dans le calendrier.

## 9. Questions ouvertes

- Aucune bloquante.
