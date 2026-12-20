# Plan d'implémentation — Avis sur les prêts terminés

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé par Yoan le 20 décembre 2026, après le début du code (voir le journal)
**Rédigé par** : l'agent `planificateur`, dans un contexte séparé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (clôturer), US-02 (noter), US-03 (voir la réputation).
- Hors plan : modifier ou supprimer un avis, noter l'emprunteur, modération, tri par note, note globale
  du prêteur, clôture automatique ou relance.

## 2. Décisions retenues

Reprises de la fiche (section 7) : le prêteur clôture lui-même ; un seul avis par prêt, non modifiable ;
moyenne calculée à la lecture ; seul l'emprunteur note ; moyenne par annonce.

Décisions techniques :

- **Clôture** : route existante `PATCH /reservations/{id}`, avec `{"statut": "terminee"}`. Pas de nouvelle route.
- **Avis** : `POST /reservations/{id}/avis` (`201`) et `GET /items/{id}/avis` (public, `skip`/`limit` comme
  ailleurs : 20 par défaut, 100 au plus), dans les routers existants, comme `/items/{id}/creneaux`.
- **Ordre des contrôles** : existence (`404`), droit (`403`), état (`409`). Un tiers n'apprend rien de l'état.
- **Table `avis`** : ni auteur ni item, qui se déduisent de la réservation. Contraintes nommées :
  `avis_reservation_fk` (`ON DELETE CASCADE`), `avis_reservation_unique`, `avis_note_valide` et
  `avis_commentaire_longueur`.
- **Un seul avis** : vérifié par le service, garanti par `UNIQUE` si deux requêtes arrivent ensemble
  (même patron que `ReservationRepository.add`).
- **Note** : entier strict. Sans `strict=True`, Pydantic accepterait `4.0`, `"4"` ou `true`.
- **Moyenne et nombre** : deux `column_property` sur `Item` (sous-requêtes corrélées), donc une seule
  requête pour tout le catalogue. Moyenne arrondie à une décimale, `null` sans avis.
- **`AvisRead`** : `id`, `note`, `commentaire`, `created_at`, `auteur.display_name`. Ni email, ni
  identifiant d'emprunteur ou de réservation.
- **`avis_depose`** : booléen ajouté à `ReservationRead` (déjà privé), pour que la page n'affiche pas un
  formulaire voué au refus. Question posée par le planificateur : accepté, et ajouté à la fiche (6.1).

Limite acceptée : une clôture et une annulation simultanées ne sont pas sérialisées, la dernière écriture
l'emporte. `annuler` a déjà ce comportement face à une double demande.

## 3. Étapes

Tests existants que la feature casse :

| Test | Pourquoi | Étape |
|---|---|---|
| `test_reservations.py::test_patch_reservation_n_accepte_que_l_annulation` | `terminee` devient un statut accepté (US-01) : Bob reçoit `403`, plus `422` | 1 |
| `test_reservations.py::test_creer_reservation_renvoie_201_au_statut_active` | compare le corps entier, qui gagne `avis_depose` | 4 |
| `test_items.py::test_remplacer_item_remplace_tous_les_champs` | compare le corps entier, qui gagne la moyenne et le nombre (fiche 6.1) | 5 |

Appel existant à corriger : `changer_statut` du frontend affiche « déjà annulée » pour tout `409` (étape 6).

### Étape 1 — Clôturer une réservation (prérequis)

- **Objectif** : le prêteur peut faire passer une réservation active à `terminee`.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py`, `backend/app/services/reservation.py`, `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`, `backend/tests/test_autorisation.py`
  - `docs/securite.md`
- **Changements** :
  - `ReservationUpdate.statut` : `Literal["annulee", "terminee"]`.
  - Service : `cloturer(reservation_id, *, current_user_id)` ; `AccesRefuse` si l'utilisateur n'est pas
    `reservation.item.owner_id`, `ConflitReservation` si la réservation n'est pas active.
  - Service : `changer_statut(reservation_id, statut, *, current_user_id)` appelle `annuler` ou `cloturer` ;
    la route l'utilise. Résumé, description et réponses (`403`, `409`) de la route mis à jour.
  - Test cassé : retirer le cas `terminee`, garder `active` et `{}`, renommer en
    `test_patch_reservation_refuse_un_statut_non_modifiable`.
  - Matrice et `docs/securite.md` : ligne « Clôturer : le propriétaire de l'item ».
- **Tests à écrire** :
  - `test_ac_01_1_le_preteur_cloture_et_la_reservation_est_terminee` : `200`, puis relecture par Alice et Bob
  - `test_ac_01_2_anonyme_ne_peut_pas_cloturer` : `401`, statut toujours `active` (matrice)
  - `test_ac_01_3_seul_le_preteur_peut_cloturer` : Bob et Carol, `403`, statut toujours `active` (matrice)
  - `test_ac_01_4_cloturer_une_reservation_non_active_est_refuse` : `annulee` et `terminee`, `409`, statut inchangé
  - `test_ac_01_5_cloturer_une_reservation_inexistante_renvoie_404`
  - `test_annuler_une_reservation_terminee_renvoie_409` : le cas devient atteignable
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.5
- **Vérification** :

  ```bash
  docker compose exec backend pytest -q -k "test_ac_01 or reservation"
  ```

### Étape 2 — Table `avis`

- **Objectif** : la base stocke les avis et garantit ce qu'elle peut garantir.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` (nouveau), `backend/app/models/reservation.py`, `backend/app/models/__init__.py`
  - `backend/alembic/env.py` (import), `backend/alembic/versions/<rev>_avis.py` (nouveau)
  - `backend/tests/conftest.py`, `backend/tests/test_avis.py` (nouveau)
- **Changements** :
  - `Avis` : `id`, `reservation_id`, `note` (`SmallInteger`), `commentaire` (`Text`, nullable), `created_at`
    (avec fuseau, `server_default=now()`), et les quatre contraintes nommées.
  - `Reservation.avis` : relation un-à-un avec `cascade="all, delete-orphan"`. Sans elle, supprimer un item
    échouerait : SQLAlchemy chargerait les réservations et mettrait `avis.reservation_id` à `NULL`.
  - Migration après `a1f4c7d20b35`, `downgrade` = `drop_table`. Relire les deux `CHECK` à la main :
    `alembic check` ne les compare pas.
  - Fixture `pret_termine` : vélo d'Alice, emprunté par Bob, statut `terminee`.
- **Tests à écrire** :
  - `test_la_base_refuse_un_second_avis_sur_la_meme_reservation`
  - `test_la_base_refuse_une_note_hors_de_1_a_5` (0 et 6)
  - `test_la_base_refuse_un_commentaire_de_plus_de_1000_caracteres`
  - `test_supprimer_un_item_supprime_ses_avis` : `DELETE /items/{id}` répond `204`, la table est vide
- **Critères d'acceptation couverts** : aucun seul ; socle de AC-02.6 et AC-02.7
- **Vérification** :

  ```bash
  docker compose exec backend alembic upgrade head
  docker compose exec backend alembic downgrade -1 && docker compose exec backend alembic upgrade head
  docker compose exec backend alembic check
  docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\d avis"'
  docker compose exec backend pytest -q -k avis
  ```

### Étape 3 — Règles métier des avis

- **Objectif** : le service crée et liste les avis en appliquant droits et états.
- **Fichiers touchés** :
  - `backend/app/core/exceptions.py`, `backend/app/repositories/avis.py` (nouveau), `backend/app/services/avis.py` (nouveau)
  - `backend/app/models/avis.py`, `backend/tests/test_avis.py`
- **Changements** :
  - Exception `ConflitAvis`.
  - `AvisRepository` : `existe_pour(reservation_id)`, `add` (`begin_nested`, `UNIQUE` violé → `ConflitAvis`),
    `list_par_item(item_id, skip, limit)` trié par `created_at` puis `id` décroissants, auteur préchargé.
  - `AvisService(avis, reservations, items)` : `noter(...)` et `list_avis(item_id, ...)`.
  - Créer avec `Avis(reservation_id=...)`, **jamais** `Avis(reservation=...)` : avec `delete-orphan`,
    affecter la relation remplacerait le premier avis au lieu de refuser le second.
  - Propriété `Avis.auteur` : `reservation.borrower`.
- **Tests à écrire** (service, sans HTTP) :
  - `test_noter_le_pret_d_un_autre_leve_acces_refuse` : même si le prêt est encore actif
  - `test_noter_un_pret_actif_leve_conflit_avis`
  - `test_avis_depose_entre_la_verification_et_l_insertion_leve_conflit_avis` : `existe_pour` neutralisé par
    `monkeypatch`, le premier avis est intact
- **Critères d'acceptation couverts** : règles de AC-02.4 à AC-02.6, prouvées par l'API à l'étape 4
- **Vérification** :

  ```bash
  docker compose exec backend pytest -q -k avis
  ```

### Étape 4 — API des avis

- **Objectif** : déposer un avis et lire ceux d'une annonce.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` (nouveau), `backend/app/schemas/reservation.py`
  - `backend/app/models/reservation.py`, `backend/app/repositories/reservation.py`
  - `backend/app/api/deps.py`, `backend/app/main.py`, `backend/app/routers/reservations.py`, `backend/app/routers/items.py`
  - `backend/tests/test_avis.py`, `backend/tests/test_autorisation.py`, `backend/tests/test_reservations.py`
  - `docs/securite.md`
- **Changements** :
  - `AvisCreate` : `extra="forbid"`, `note` strict de 1 à 5, `commentaire` facultatif de 1000 caractères au plus.
  - `AvisRead` et `AuteurRead` (`display_name` seul). `ConflitAvis` → `409` dans `main.py`.
  - Les deux routes ; `CurrentUser` sur le `POST`.
  - `Reservation.avis_depose` (propriété) et champ dans `ReservationRead` ; `selectinload(Reservation.avis)`
    dans `list_visibles`, pour éviter une requête par ligne.
  - Test cassé : ajouter `"avis_depose": False` au corps attendu ; l'égalité stricte est conservée.
  - Matrice et `docs/securite.md` : « Noter : l'emprunteur », « Lire les avis : tout le monde ».
- **Tests à écrire** :
  - `test_ac_02_1_avis_enregistre_et_visible_sur_l_annonce` : `201`, puis lecture par un anonyme
  - `test_ac_02_2_avis_sans_commentaire_est_enregistre`
  - `test_ac_02_3_anonyme_ne_peut_pas_noter` : `401` (matrice)
  - `test_ac_02_4_seul_l_emprunteur_peut_noter` : Alice et Carol, `403`, aucun avis créé (matrice)
  - `test_ac_02_5_noter_un_pret_non_termine_est_refuse` : `active` et `annulee`, `409`, message « pas terminé »
  - `test_ac_02_6_second_avis_refuse_et_premier_inchange` : `409`, une seule ligne, note d'origine
  - `test_ac_02_7_avis_invalide_refuse_et_rien_enregistre` : 0, 6, 4.5, `"4"`, note absente, 1001 caractères
  - `test_ac_02_8_noter_une_reservation_inexistante_renvoie_404`
  - `test_avis_aux_limites_est_accepte` : notes 1 et 5, 1000 caractères
  - `test_auteur_dans_le_corps_est_refuse` : `borrower_id` envoyé, `422` (matrice)
  - `test_lecture_des_avis_est_publique` (matrice)
  - `test_avis_depose_passe_a_vrai_apres_l_avis`
  - `test_ac_03_3_avis_du_plus_recent_au_plus_ancien_sans_email` : clés exactes, aucun `@` dans le corps.
    Fixer `created_at` : `now()` est identique dans toute la transaction d'un test.
  - `test_ac_03_4_avis_d_un_item_inexistant_renvoie_404`
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.8, AC-03.3, AC-03.4
- **Vérification** :

  ```bash
  docker compose exec backend pytest -q -k "test_ac_02 or test_ac_03 or avis or autorisation or reservation"
  ```

### Étape 5 — Moyenne et nombre d'avis sur les annonces

- **Objectif** : toute lecture d'un item donne sa moyenne et son nombre d'avis.
- **Fichiers touchés** :
  - `backend/app/models/avis.py`, `backend/app/schemas/item.py`
  - `backend/tests/test_avis.py`, `backend/tests/test_items.py`
- **Changements** :
  - En fin de `models/avis.py` (évite un import circulaire) : `Item.nombre_avis` et `Item.note_moyenne`
    en `column_property`, avec `round(avg(note), 1)`.
  - `ItemRead` : `note_moyenne: float | None`, `nombre_avis: int`.
  - Test cassé : ajouter `"note_moyenne": None, "nombre_avis": 0` au corps attendu.
  - Les tests partagent une session entre requêtes : appeler `db.expire_all()` après l'insertion d'un avis,
    sinon l'item garde l'ancienne moyenne. En production, chaque requête a sa session.
- **Tests à écrire** :
  - `test_ac_03_1_moyenne_et_nombre_dans_le_catalogue_et_l_annonce` : notes 5 et 4, anonyme, `4.5` et `2`
  - `test_ac_03_2_item_sans_avis_n_a_pas_de_moyenne` : `null` et `0`, catalogue et annonce
  - `test_la_moyenne_ne_compte_que_les_avis_de_l_item` : deux items notés différemment
  - `test_le_catalogue_ne_fait_pas_une_requete_par_annonce` : même nombre de requêtes SQL pour 1 et 5 items
- **Critères d'acceptation couverts** : AC-03.1, AC-03.2
- **Vérification** :

  ```bash
  docker compose exec backend pytest -q
  curl -s http://localhost:8000/items      # note_moyenne et nombre_avis présents
  ```

### Étape 6 — Frontend : clôturer et noter

- **Objectif** : le prêteur clôture et l'emprunteur note depuis l'annonce.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`, `frontend/app/routers/items.py`, `frontend/app/routers/reservations.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - Client : `get_me(token)`, `create_avis(token, reservation_id, note, commentaire)` ; `limit=100` dans
    `list_reservations`, sinon les vieux prêts terminés masquent les prêts à clôturer après le vingtième.
  - `contexte_detail` : `est_preteur`, en comparant `/auth/me` à `item.owner.id`.
  - Bouton « Clôturer » si `est_preteur` et réservation active ; statuts affichés « Active », « Annulée », « Terminée ».
  - Formulaire (note de 1 à 5, commentaire `maxlength="1000"`) si emprunteur, prêt terminé et non
    `avis_depose` ; identifiants HTML suffixés par la réservation, car il peut y en avoir plusieurs.
  - Route `POST /reservations/{id}/avis` : commentaire vide → `None`, `\r\n` → `\n` (le navigateur compte un
    caractère mais en envoie deux). `409` : message du backend ; `422` : message en français, saisie
    conservée ; succès : redirection `303` vers `/items/{item_id}?avis=ok`.
  - `changer_statut` : afficher `exc.detail` au lieu de « Cette réservation est déjà annulée. ».
- **Tests à écrire** : aucun automatisé, le frontend n'a pas de suite de tests ; recette, points 1 à 5.
- **Critères d'acceptation couverts** : affichage de AC-01.1 ; parcours de AC-02.1 et AC-02.2
- **Vérification** (`JETON` : `access_token` du prêteur obtenu par `POST /auth/login`, `ID` : son item, avec
  une réservation active) :

  ```bash
  docker compose run --rm lint
  curl -s -b "access_token=$JETON" http://localhost:8080/items/$ID | grep "Clôturer"
  curl -s http://localhost:8080/items/$ID | grep -c "Clôturer"      # anonyme : 0
  ```

### Étape 7 — Frontend : afficher la réputation

- **Objectif** : un visiteur voit moyenne, nombre et avis sans se connecter.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`, `frontend/app/routers/items.py`
  - `frontend/app/templates/items/_note.html` (nouveau), `frontend/app/templates/items/list.html`, `frontend/app/templates/items/detail.html`
  - `README.md` (présentation, lien vers `docs/features/avis/`)
- **Changements** :
  - Macro commune : « 4,5 / 5 (2 avis) » ou « Pas encore d'avis », selon `nombre_avis`.
  - Colonne « Avis » dans le catalogue ; moyenne et liste des avis (note, commentaire, date, auteur) sur l'annonce.
  - `list_avis(item_id)` avec `limit=100`. Échappement automatique de Jinja2 : jamais de filtre `safe`.
- **Tests à écrire** : aucun automatisé ; recette, points 5 à 7.
- **Critères d'acceptation couverts** : affichage de AC-02.1, AC-03.1, AC-03.2 et AC-03.3
- **Vérification** (avec au moins un item sans avis) :

  ```bash
  docker compose run --rm lint
  curl -s http://localhost:8080/items | grep "Pas encore d'avis"
  docker compose exec backend pytest -q --cov=app --cov-fail-under=90
  ```

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_le_preteur_cloture_et_la_reservation_est_terminee` | 1 |
| AC-01.2 | `test_ac_01_2_anonyme_ne_peut_pas_cloturer` | 1 |
| AC-01.3 | `test_ac_01_3_seul_le_preteur_peut_cloturer` | 1 |
| AC-01.4 | `test_ac_01_4_cloturer_une_reservation_non_active_est_refuse` | 1 |
| AC-01.5 | `test_ac_01_5_cloturer_une_reservation_inexistante_renvoie_404` | 1 |
| AC-02.1 | `test_ac_02_1_avis_enregistre_et_visible_sur_l_annonce` | 4 |
| AC-02.2 | `test_ac_02_2_avis_sans_commentaire_est_enregistre` | 4 |
| AC-02.3 | `test_ac_02_3_anonyme_ne_peut_pas_noter` | 4 |
| AC-02.4 | `test_ac_02_4_seul_l_emprunteur_peut_noter` | 4 |
| AC-02.5 | `test_ac_02_5_noter_un_pret_non_termine_est_refuse` | 4 |
| AC-02.6 | `test_ac_02_6_second_avis_refuse_et_premier_inchange` | 4 |
| AC-02.7 | `test_ac_02_7_avis_invalide_refuse_et_rien_enregistre` | 4 |
| AC-02.8 | `test_ac_02_8_noter_une_reservation_inexistante_renvoie_404` | 4 |
| AC-03.1 | `test_ac_03_1_moyenne_et_nombre_dans_le_catalogue_et_l_annonce` | 5 |
| AC-03.2 | `test_ac_03_2_item_sans_avis_n_a_pas_de_moyenne` | 5 |
| AC-03.3 | `test_ac_03_3_avis_du_plus_recent_au_plus_ancien_sans_email` | 4 |
| AC-03.4 | `test_ac_03_4_avis_d_un_item_inexistant_renvoie_404` | 4 |

Ces tests portent sur l'API ; l'affichage correspondant est vérifié par la recette.

## 5. Migration et retour arrière

- Migration additive et réversible : `downgrade` supprime la table, **donc tous les avis**. Aucune donnée
  existante n'est modifiée.
- Pour annuler la feature : `alembic downgrade -1` avec le code actuel, puis `git revert` des étapes. Dans
  l'ordre inverse, Alembic ne trouverait plus la migration. Sauvegarder `avis` avant si on veut la garder.
- Les réservations déjà `terminee` le restent : la base et `ReservationRead` acceptaient déjà ce statut.

## 6. Recette manuelle

1. Alice publie un vélo ; Bob le réserve. Bob voit « Annuler », pas « Clôturer ».
2. Alice ouvre l'annonce et clôture : la réservation s'affiche « Terminée », sans bouton.
3. Avec deux onglets, Alice clôture un autre prêt puis l'annule dans l'onglet resté ouvert : message
   d'erreur juste, état inchangé.
4. Bob voit le formulaire ; Alice et Carol ne le voient pas.
5. Bob note 4 avec le commentaire `<script>alert(1)</script>` : le texte s'affiche tel quel, rien ne
   s'exécute, le formulaire disparaît.
6. Carol emprunte, Alice clôture, Carol note 5 sans commentaire. Déconnecté : « 4,5 / 5 (2 avis) » dans le
   catalogue et sur l'annonce, l'avis de Carol en premier, aucun email.
7. Une annonce sans avis affiche « Pas encore d'avis ».
