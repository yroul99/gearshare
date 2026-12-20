# Plan d'implémentation — Mon espace

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé par Yoan le 20 décembre 2026, une fois le code écrit
**Rédigé par** : l'agent `planificateur`, dans un contexte séparé

## 1. Rappel du périmètre

- Couvert : US-01 (mes emprunts), US-02 (mes prêts), US-03 (mes annonces).
- Hors plan : profil, emails et rappels, modification des dates, export, statistiques.

## 2. Décisions retenues

Reprises de la fiche (section 7) : trois pages reliées par des onglets ; suppression refusée si l'annonce a
déjà été réservée ; le prêteur voit le nom affiché de l'emprunteur, jamais son email.

Décisions techniques :

- **Suppression** : `404`, puis `403`, puis `409`. Toute réservation compte, même annulée. Vérifiée par le
  service, garantie par `reservations_item_fk` en `ON DELETE RESTRICT` (au lieu de `CASCADE`).
- **Mes réservations** : `GET /reservations?role=emprunteur|preteur`. Sans `role`, comportement actuel.
- **Mes annonces** : `GET /items?owner_id=`. Simple filtre public : `owner.id` est déjà dans chaque item lu.
- **`ReservationRead`** gagne `item` (`titre`, `owner`), `borrower` (`display_name` seul) et `a_cloturer`.
- **`a_cloturer`** : réservation active et `date_fin` strictement avant aujourd'hui. Calculé par le backend,
  donc testable.
- **Modifier** : `PUT /items/{id}`, car le formulaire envoie tous les champs ; « Rendre indisponible » :
  `PATCH`. Aucune nouvelle route d'API.
- **« Toutes »** (AC-02.1, AC-03.1) : l'API plafonne à 100 ; le client du frontend enchaîne les pages.
- **Adresses** : `/mon-espace` (emprunts), `/mon-espace/prets`, `/mon-espace/annonces`, `/items/{id}/modifier`.
- **Noter** : un lien vers le formulaire déjà présent sur l'annonce, sans le dupliquer.

Questions posées par le planificateur, hypothèses retenues : une annonce dont toutes les réservations ont été
annulées compte comme déjà réservée ; l'emprunteur annule depuis l'annonce, pas depuis « Mes emprunts ».

Limites acceptées : rendre une annonce indisponible n'annule pas ses réservations ; la page catalogue
n'affiche que les 20 annonces les plus récentes (objet de la feature suivante).

## 3. Étapes

| Test existant touché | Pourquoi | Étape |
|---|---|---|
| `test_avis.py::test_supprimer_un_item_supprime_ses_avis` | La règle s'inverse (décision 2) : `409` au lieu de `204` | 1 |
| `test_reservations.py::test_creer_reservation_renvoie_201_au_statut_active` | Compare le corps entier, qui gagne trois champs (fiche 6.1) | 2 |
| `test_autorisation.py::test_autre_utilisateur_ne_peut_pas_modifier_item` | Prouve déjà AC-03.3 : renommé, assertions inchangées | 3 |

### Étape 1 — Refuser de supprimer une annonce déjà réservée

- **Objectif** : l'historique et les avis survivent. Base et service ensemble : la contrainte seule donnerait un `500`.
- **Fichiers touchés** : `backend/app/models/{item,reservation}.py`,
  `backend/alembic/versions/<rev>_reservations_item_restrict.py` (nouveau), `backend/app/core/exceptions.py`,
  `backend/app/main.py`, `backend/app/{repositories,services}/item.py`, `backend/app/routers/items.py`,
  `backend/tests/{test_items,test_avis,test_autorisation}.py`, `docs/securite.md`, `docs/features/avis/fiche.md`
- **Changements** :
  - `Reservation.item_id` : clé nommée `reservations_item_fk`, `RESTRICT`. `Item.reservations` : remplacer
    `cascade="all, delete-orphan"` par `passive_deletes="all"`, sinon SQLAlchemy supprime les réservations
    (ou vide `item_id`) avant que la base puisse refuser.
  - Migration après `b7e2d91c4f60` : remplacer `reservations_item_id_fkey` (nom donné par PostgreSQL).
  - `ItemRepository.a_ete_reserve(item_id)` ; `delete` sous `begin_nested`, violation de
    `reservations_item_fk` → `ConflitItem` (`409`).
  - Message : « Ce matériel a déjà été réservé : il ne peut pas être supprimé. Rendez-le plutôt indisponible. »
  - Test cassé, renommé `test_supprimer_un_item_note_est_refuse_et_conserve_l_avis`. Dans la fiche « avis »
    (6.2), signaler que la limite « effacer sa réputation » est levée.
- **Tests à écrire** :
  - `test_me_ac_03_5_supprimer_une_annonce_deja_reservee_est_refuse` : trois statuts, `409`, item et réservation conservés
  - `test_la_base_refuse_de_supprimer_un_item_reserve` : `DELETE` SQL direct
  - `test_reservation_creee_entre_la_verification_et_la_suppression_leve_conflit_item` : `a_ete_reserve` neutralisé
  - `test_supprimer_l_item_reserve_d_un_autre_leve_acces_refuse` : le droit passe avant l'état
- **Critères couverts** : AC-03.5 (API)
- **Vérification** :

  ```bash
  docker compose exec backend alembic upgrade head
  docker compose exec backend alembic downgrade -1 && docker compose exec backend alembic upgrade head
  docker compose exec backend alembic check && docker compose exec backend pytest -q
  ```

### Étape 2 — Réservations filtrées par rôle et enrichies

- **Objectif** : une requête suffit pour afficher mes emprunts ou mes prêts.
- **Fichiers touchés** : `backend/app/{schemas,models,repositories,services}/reservation.py`,
  `backend/app/routers/reservations.py`, `backend/tests/{test_reservations,test_autorisation}.py`, `docs/securite.md`
- **Changements** :
  - `role` (`Literal`, facultatif) du router au repository ; propriété `Reservation.a_cloturer` ; nouveaux champs.
  - `list_visibles` précharge item, propriétaire et emprunteur, sans les sous-requêtes de moyenne de l'item.
  - Test cassé : compléter le corps attendu. `a_cloturer` y vaut `True` : ses dates sont passées.
- **Tests à écrire** (dates relatives à `date.today()` dès que `a_cloturer` compte) :
  - `test_me_ac_01_1_mes_emprunts_avec_materiel_preteur_dates_et_etat` : les trois statuts
  - `test_me_ac_01_2_avis_depose_indique_dans_mes_emprunts` : faux, puis vrai après l'avis
  - `test_me_ac_01_3_les_emprunts_des_autres_sont_absents` : ni ceux de Carol, ni les prêts d'Alice à Alice
  - `test_me_ac_01_4_anonyme_ne_lit_ni_emprunts_ni_prets` : `401` pour les deux rôles (matrice)
  - `test_me_ac_02_1_mes_prets_de_toutes_mes_annonces_sans_email` : deux annonces, aucun `@` dans le corps
  - `test_me_ac_02_2_seul_un_pret_actif_en_retard_est_a_cloturer` : fin hier, aujourd'hui, demain ; hier mais terminé
  - `test_me_ac_02_3_nouvel_etat_relu_dans_mes_prets` : `terminee` et `annulee`, `a_cloturer` faux
  - `test_me_ac_02_4_les_prets_des_autres_sont_absents` : Bob emprunteur et Carol prêteuse
  - `test_role_inconnu_renvoie_422`
  - `test_mes_reservations_ne_font_pas_une_requete_par_ligne` : 1 puis 5 lignes, prêteurs et emprunteurs différents
- **Critères couverts** : AC-01.1 à AC-01.4, AC-02.1 à AC-02.4 (API)
- **Vérification** : `docker compose exec backend pytest -q -k "me_ac_01 or me_ac_02 or reservation or autorisation"`

### Étape 3 — Annonces filtrées par propriétaire

- **Objectif** : lister les annonces d'un prêteur ; prouver les règles de modification existantes.
- **Fichiers touchés** : `backend/app/{repositories,services}/item.py`, `backend/app/routers/items.py`,
  `backend/tests/{test_items,test_autorisation}.py`
- **Changements** : paramètre `owner_id` (`ge=1`), du router au repository ; renommer le test d'AC-03.3.
- **Tests à écrire** :
  - `test_me_ac_03_1_filtre_par_proprietaire_indisponibles_comprises`
  - `test_me_ac_03_2_annonce_modifiee_visible_dans_le_catalogue` : `PUT` des quatre champs, relu par un anonyme
  - `test_me_ac_03_3_autre_utilisateur_ne_peut_pas_modifier_item` : renommé (`PUT`, `PATCH`, `DELETE`)
  - `test_me_ac_03_4_modification_invalide_refusee_et_annonce_inchangee` : tarif -3, titre « ab », `422`
- **Critères couverts** : AC-03.1 à AC-03.4 (API)
- **Vérification** : `docker compose exec backend pytest -q -k "me_ac_03 or item or autorisation"`

### Étape 4 — Frontend : mes emprunts et mes prêts

- **Objectif** : retrouver ses réservations, et clôturer ou annuler un prêt sans quitter son espace.
- **Fichiers touchés** : `frontend/app/api_client.py`, `frontend/app/main.py`,
  `frontend/app/routers/espace.py` (nouveau), `frontend/app/routers/{items,reservations}.py`,
  `frontend/app/templates/espace/{_onglets,emprunts,prets}.html` (nouveaux),
  `frontend/app/templates/_statuts.html` (nouveau), `frontend/app/templates/{base,items/detail}.html`,
  `frontend/app/static/style.css`
- **Changements** :
  - Client : `list_reservations(token, *, item_id=None, role=None)`.
  - Emprunts : active → « En cours ou à venir » ; terminée ou annulée → « Passés », du plus récent au plus
    ancien. Lien « Laisser un avis » si terminée et non `avis_depose`, vers `/items/{id}#avis-{reservation}`.
  - Prêts : emprunteur, état, mention « À clôturer », boutons « Clôturer » et « Annuler » si active.
  - `changer_statut` accepte `retour` (`Literal["prets"]`, jamais une adresse libre) : succès → `303` vers
    `/mon-espace/prets` ; `409` → cette même page avec le message.
  - Lien « Mon espace » toujours visible : le gestionnaire de `401` existant gère la connexion et le retour.
- **Tests à écrire** : aucun automatisé ; recette, points 1 à 5.
- **Critères couverts** : affichage de US-01 et US-02
- **Vérification** : `docker compose run --rm lint`, puis
  `curl -s -o /dev/null -w "%{redirect_url}" http://localhost:8080/mon-espace` (attendu : `/connexion?suivant=%2Fmon-espace`)

### Étape 5 — Frontend : mes annonces

- **Objectif** : modifier, rendre indisponible ou supprimer une annonce.
- **Fichiers touchés** : `frontend/app/api_client.py`, `frontend/app/routers/{espace,items}.py`,
  `frontend/app/templates/espace/annonces.html` (nouveau), `frontend/app/templates/espace/_onglets.html`,
  `frontend/app/templates/items/form.html`, `README.md`
- **Changements** :
  - Client : `list_items(limit, owner_id)`, `replace_item`, `update_item`, `delete_item`.
  - `GET` et `POST /items/{id}/modifier` : `form.html` partagé. Non propriétaire : page `403`.
  - Champs lus comme du texte et validés par le backend : sinon un tarif vide donnerait une erreur générique.
    Messages `422` en français par champ, aussi à la création ; `\r\n` → `\n` dans la description.
  - `POST /items/{id}/supprimer` : `409` → la liste, le message et un bouton « Rendre indisponible »
    (`POST /items/{id}/indisponible`).
- **Tests à écrire** : aucun automatisé ; recette, points 6 à 9.
- **Critères couverts** : affichage de US-03
- **Vérification** (`JETON` : `access_token` du prêteur, `ID` : son annonce) :

  ```bash
  curl -s -b "access_token=$JETON" -d "titre=ab" -d "tarif_jour=-3" -d "description=Ma saisie" \
    http://localhost:8080/items/$ID/modifier | grep -E "Le titre doit|Le tarif doit|Ma saisie"
  docker compose run --rm lint && docker compose exec backend pytest -q --cov=app --cov-fail-under=90
  ```

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_me_ac_01_1_mes_emprunts_avec_materiel_preteur_dates_et_etat` ; deux listes : recette 2 | 2, 4 |
| AC-01.2 | `test_me_ac_01_2_avis_depose_indique_dans_mes_emprunts` ; lien : recette 5 | 2, 4 |
| AC-01.3 | `test_me_ac_01_3_les_emprunts_des_autres_sont_absents` | 2 |
| AC-01.4 | `test_me_ac_01_4_anonyme_ne_lit_ni_emprunts_ni_prets` ; retour après connexion : recette 1 | 2, 4 |
| AC-02.1 | `test_me_ac_02_1_mes_prets_de_toutes_mes_annonces_sans_email` ; recette 3 | 2, 4 |
| AC-02.2 | `test_me_ac_02_2_seul_un_pret_actif_en_retard_est_a_cloturer` ; mention : recette 3 | 2, 4 |
| AC-02.3 | `test_me_ac_02_3_nouvel_etat_relu_dans_mes_prets` ; rester dans l'espace : recette 4 | 2, 4 |
| AC-02.4 | `test_me_ac_02_4_les_prets_des_autres_sont_absents` | 2 |
| AC-03.1 | `test_me_ac_03_1_filtre_par_proprietaire_indisponibles_comprises` ; recette 6 | 3, 5 |
| AC-03.2 | `test_me_ac_03_2_annonce_modifiee_visible_dans_le_catalogue` ; recette 6 | 3, 5 |
| AC-03.3 | `test_me_ac_03_3_autre_utilisateur_ne_peut_pas_modifier_item` ; recette 8 | 3, 5 |
| AC-03.4 | `test_me_ac_03_4_modification_invalide_refusee_et_annonce_inchangee` ; saisie conservée : recette 7 | 3, 5 |
| AC-03.5 | `test_me_ac_03_5_supprimer_une_annonce_deja_reservee_est_refuse` ; proposition : recette 9 | 1, 5 |

## 5. Migration et retour arrière

- Aucune donnée modifiée : seule la clé étrangère change. `downgrade` rétablit `reservations_item_id_fkey` en
  `CASCADE` ; supprimer une annonce efface alors de nouveau l'historique.
- Pour annuler : `alembic downgrade -1` avec le code actuel, **puis** `git revert` des étapes.
- Supprimer en SQL le compte d'un prêteur dont le matériel a été réservé sera refusé. Aucune route ne le fait.

## 6. Recette manuelle

1. Déconnecté, cliquer « Mon espace » : connexion demandée, puis arrivée sur « Mes emprunts ».
2. Bob a un emprunt actif, un terminé, un annulé : deux listes, avec matériel, prêteur, dates et état.
3. Alice ouvre « Mes prêts » : réservations de deux annonces, nom de Bob sans email ; seul le prêt actif dont
   la fin est passée porte « À clôturer ».
4. Alice clôture un prêt et en annule un autre : elle reste sur la page, les états changent. Recommencer
   depuis un second onglet resté ouvert : message d'erreur, toujours dans son espace.
5. Bob suit « Laisser un avis », note, revient : le lien a disparu.
6. Alice ne voit que ses annonces, indisponibles comprises. Elle change les quatre champs d'une annonce :
   titre, tarif et disponibilité changent dans le catalogue, la description sur l'annonce.
7. Contraintes HTML retirées dans l'inspecteur, tarif -3 et titre « ab » : erreurs en français, saisie conservée.
8. Bob ouvre `/items/{id}/modifier` de l'annonce d'Alice : accès refusé.
9. Alice supprime une annonce jamais réservée : elle disparaît. Sur une annonce réservée : refus, puis
   « Rendre indisponible » fonctionne.
