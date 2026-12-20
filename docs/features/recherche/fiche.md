# Fiche feature — Trouver du matériel libre aux dates voulues

**Statut** : validée par Yoan le 20 décembre 2026, une fois le code écrit
**Auteur** : Yoan Roul, avec Claude Code (skill `fiche-feature`)
**Date** : 20 décembre 2026

## 1. Le problème

Un étudiant qui a besoin de matériel à des dates précises doit ouvrir les annonces une par une pour savoir
lesquelles sont libres, et n'apprend parfois qu'après avoir demandé que le créneau est déjà pris.

Signal : le cours cite « la moitié des recherches se terminent sans aucune réservation ». Dans
l'application, le catalogue n'a aucun champ de recherche et s'arrête aux 20 annonces les plus récentes.

## 2. L'hypothèse et la métrique

> *Si les emprunteurs ne voient que le matériel libre à leurs dates, alors ils réserveront plus souvent au
> lieu d'abandonner.*

- **Métrique** : part des recherches avec dates suivies d'une réservation dans la même visite.
- **Garde-fou** : part des recherches sans résultat. Si elle est élevée, il manque du matériel, pas un filtre.

## 3. Les utilisateurs concernés

- **Emprunteur** ou **visiteur** : trouver vite un matériel réellement libre.
- **Prêteur** : être trouvé quand son matériel est libre.

## 4. User stories et critères d'acceptation

### US-01 — Chercher à des dates précises

En tant qu'emprunteur, je veux ne voir que le matériel libre à mes dates afin de ne pas perdre de temps.

```text
AC-01.1  Given un matériel réservé du 10 au 15 et un autre libre
         When  je cherche du 12 au 14
         Then  je ne vois que le matériel libre

AC-01.2  Given un matériel réservé du 10 au 15
         When  je cherche du 15 au 18
         Then  je le vois : deux réservations peuvent se suivre le même jour

AC-01.3  Given un matériel dont la seule réservation sur ces dates est annulée ou terminée
         When  je cherche à ces dates
         Then  je le vois

AC-01.4  Given un matériel marqué indisponible par son prêteur
         When  je cherche à des dates où il n'a aucune réservation
         Then  je ne le vois pas

AC-01.5  Given le catalogue
         When  je donne une fin antérieure ou égale au début, une seule des deux dates, ou un début passé
         Then  la recherche est refusée avec une explication et ma saisie est conservée

AC-01.6  Given une recherche à des dates données
         When  j'ouvre une annonce depuis les résultats
         Then  ces dates sont déjà remplies dans le formulaire de réservation
```

### US-02 — Affiner par mot et par prix

En tant qu'emprunteur, je veux chercher par mot et par tarif maximum afin de trouver ce qui me convient.

```text
AC-02.1  Given un « Vélo de ville » et une « Tente »
         When  je cherche « vélo », avec ou sans majuscule
         Then  je ne vois que le vélo

AC-02.2  Given un mot présent seulement dans la description d'une annonce
         When  je cherche ce mot
         Then  je vois cette annonce

AC-02.3  Given des annonces à 5 € et à 12 € par jour
         When  je limite le tarif à 10 €
         Then  je ne vois que celle à 5 €

AC-02.4  Given une recherche contenant % ou _
         When  je la lance
         Then  ces caractères sont cherchés tels quels et ne renvoient pas tout le catalogue

AC-02.5  Given le catalogue
         When  je donne un tarif maximum nul ou négatif
         Then  la recherche est refusée avec une explication
```

### US-03 — Parcourir tous les résultats

En tant que visiteur, je veux passer d'une page à l'autre afin de voir tout le catalogue.

```text
AC-03.1  Given plus d'annonces que n'en contient une page
         When  je passe à la page suivante
         Then  je vois la suite, sans doublon, avec les mêmes filtres et le nombre total de résultats

AC-03.2  Given une recherche sans résultat
         When  je la lance
         Then  on me le dit et on me propose d'effacer les filtres

AC-03.3  Given le catalogue
         When  je demande une page qui n'existe pas
         Then  aucune erreur technique n'apparaît et je peux revenir à la première page
```

## 5. Hors périmètre

- Catégories, localisation, photos.
- Tolérance aux fautes de frappe et aux accents, tri par note ou par prix.
- Alerte quand un matériel se libère.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données | Aucune table. L'index de la contrainte `reservations_sans_chevauchement` peut servir à la recherche par dates |
| Modèle métier | « Libre » doit avoir la même définition qu'à la réservation |
| API | Nouveaux filtres sur la liste des annonces ; nombre total de résultats |
| Autorisation | Aucune : la recherche est publique et ne révèle que la disponibilité, déjà publique |
| Frontend | Formulaire de recherche, pagination, dates transmises à l'annonce |
| Prérequis absents de l'existant | La liste ne renvoie pas le nombre total de résultats |

### 6.2. Risques

- Sécurité : les filtres viennent de l'adresse de la page ; ils restent des paramètres liés, jamais du SQL.
- Cohérence : si la recherche et la réservation ne comptent pas les jours de la même façon, un matériel
  affiché libre serait refusé ensuite.
- Performance : un filtre par texte lit toute la table ; acceptable à l'échelle d'une école.

### 6.3. Taille estimée

M : pas de migration, mais une requête délicate et plusieurs cas limites.

## 7. Options et compromis

Décisions prises par Yoan le 20 décembre 2026, sur les recommandations de l'agent.

| Question | Option A | Option B | Recommandation de l'agent | Décision et raison |
|---|---|---|---|---|
| 1. Comment renvoyer le total ? | Dans un en-tête de la réponse | Changer la réponse en objet « résultats + total » | A : ne casse ni les clients ni les tests existants | **A**, pour cette raison |
| 2. Sans dates, que montrer ? | Tout le catalogue, l'indisponible étant signalé | Seulement le disponible | A : comportement actuel, et le visiteur voit l'offre réelle | **A**, pour cette raison |
| 3. Réserver à une date passée ? | Refusé aussi à la réservation | Refusé seulement dans la recherche | A : la règle manque aujourd'hui à la réservation, et les deux doivent concorder | **A**, pour cette raison |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02, US-03.
- **V2** : catégories, tri.
- **Plus tard** : alertes, localisation.

## 9. Questions ouvertes

- Aucune bloquante.
