# Plan d'implémentation — Trouver du matériel libre aux dates voulues

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé par Yoan le 20 décembre 2026, une fois le code écrit
**Rédigé par** : l'agent `planificateur`, dans un contexte séparé

## 1. Rappel du périmètre

- Couvert : US-01 (dates), US-02 (mot et prix), US-03 (pages).
- Hors plan : catégories, localisation, photos, tri, accents et fautes de frappe, alertes.

## 2. Décisions retenues

- **Fiche, section 7** : total dans un en-tête ; sans dates, tout le catalogue ; date passée refusée partout.
- **« Libre »** : une seule expression, `Reservation.occupe(debut, fin)`, écrite à côté de la contrainte
  d'exclusion : `statut = 'active' AND date_debut < fin AND date_fin > debut`. `find_chevauchements` et la
  recherche l'utilisent ; la recherche exige aussi `disponible`, comme `ReservationService.creer`.
- **Date passée** : `date_debut < date.today()` ; aujourd'hui est accepté. Règle de schéma (`422`). Pas de
  `CHECK` en base : réévalué à chaque `UPDATE`, il empêcherait de clôturer un prêt déjà commencé.
- **Règle partagée** : `verifier_creneau(debut, fin)` lève une `PydanticCustomError` de type
  `creneau_incomplet`, `creneau_inverse` ou `creneau_passe`, dans cet ordre. Le frontend traduit le type.
- **Filtres** : un modèle `ItemRecherche` lu par `Annotated[ItemRecherche, Query()]`, `extra="forbid"`.
- **Texte** : `icontains(mot, autoescape=True)` sur le titre ou la description ; `%`, `_` et le caractère
  d'échappement sont littéraux. `q` est un `Texte` : un caractère NUL donne `422`, pas `500`.
- **Total** : en-tête `X-Total-Count`, compté avec les mêmes conditions que la liste. Tarif maximum inclus.
- **Limites acceptées** : une annonce publiée entre deux pages décale la suite ; « aujourd'hui » est
  celui de Paris.

Questions posées par le planificateur :

- « vélo ville » doit-il trouver « Vélo de ville » ? **Oui** : chaque mot est cherché séparément, et tous
  doivent être présents. Le plan initial cherchait le texte d'un bloc.
- Un prêteur voit-il son propre matériel dans sa recherche ? **Oui** : la recherche est publique et ignore
  qui cherche.

## 3. Étapes

Tests existants touchés, tous à l'étape 1 (décision 3 de la fiche) :

| Test | Pourquoi | Adaptation |
|---|---|---|
| `test_reservations.py` : `_payload`, utilisé par `..._renvoie_201_...`, `..._est_relisible`, `..._item_inexistant_...`, `..._item_indisponible_...`, `test_lister_filtre_par_item_id` | `422` au lieu du code attendu | J+10 → J+14, même durée ; codes attendus inchangés |
| `test_creer_reservation_renvoie_201_au_statut_active` | Compare le corps entier | Dates relatives, `a_cloturer` à `False` ; `True` reste prouvé par `test_me_ac_02_2_...` |
| `..._sur_creneau_deja_pris_...`, `test_creneau_pris_entre_...` | Réservent sur les dates passées de `reservation_active` | Nouvelle fixture `reservation_a_venir` (Bob, J+10 → J+14) ; demandes J+12 → J+17 et J+10 → J+14 ; assertions inchangées |
| `test_lister_filtre_par_item_id`, `test_lister_avec_limit_tronque_la_liste` | Dates écrites en dur | J+40 → J+42 ; J+10n → J+10n+4 pour n = 1, 2, 3 : même ordre |
| `test_autorisation.py` : `RESERVATION` (`409` du propriétaire, `201` d'un autre) | `422` avant la règle testée | J+10 → J+12 |
| `test_schemas.py` (4 tests), `..._dates_incoherentes_renvoie_422` | L'un casse ; les autres pourraient rester verts grâce à la mauvaise règle | Dates futures, et type `creneau_inverse` vérifié pour les dates inversées ou égales |

`reservation_active` et `pret_termine` **restent en 2026** : insérés sans passer par l'API, ils ne cassent pas.
Les déplacer viderait `test_me_ac_02_3_...` de son sens (`a_cloturer` serait faux quel que soit le statut).

### Étape 1 — Refuser de réserver à une date passée

- **Objectif** : la réservation applique la règle avant que la recherche la reprenne.
- **Fichiers** : `backend/app/schemas/creneau.py` (nouveau), `backend/app/schemas/reservation.py`,
  `backend/app/routers/reservations.py`, `backend/tests/dates.py` (nouveau), `backend/tests/conftest.py`,
  `backend/tests/test_{reservations,autorisation,schemas}.py`
- **Changements** : `check_dates` appelle `verifier_creneau` ; `_dans` devient `dans(jours)` dans
  `tests/dates.py` ; tests adaptés selon le tableau.
- **Tests** : `test_reserver_a_une_date_passee_est_refuse` (hier : `422`, type `creneau_passe`, rien
  d'enregistré) ; `test_reserver_a_partir_d_aujourd_hui_est_accepte`.
- **Critères** : décision 3, prérequis d'AC-01.5
- **Vérification** : `docker compose exec backend pytest -q`

### Étape 2 — Filtrer par dates

- **Objectif** : ne renvoyer que le matériel que la réservation accepterait.
- **Fichiers** : `backend/app/models/reservation.py`, `backend/app/repositories/{item,reservation}.py`,
  `backend/app/{services,schemas}/item.py`, `backend/app/routers/items.py`, `backend/tests/test_recherche.py`
  (nouveau), `docs/cas-tests-chevauchement.md`
- **Changements** : `Reservation.occupe` ; `ItemRecherche` reprend les paramètres actuels et ajoute les dates ;
  un dataclass `FiltresItems` va du service au repository ; `NOT EXISTS` sur `occupe`, et `disponible`.
- **Tests** : AC-01.1 à AC-01.5 ; `test_rech_trouve_si_et_seulement_si_reservable` : les cas de
  `cas-tests-chevauchement.md`, résultat attendu écrit, `GET /items` puis `POST /reservations` par Carol ;
  `test_rech_sans_dates_montre_tout_le_catalogue` : réservé et indisponible compris.
- **Critères** : AC-01.1 à AC-01.5
- **Vérification** : `docker compose exec backend pytest -q -k "rech or item"`

### Étape 3 — Filtrer par mot et par tarif

- **Objectif** : chercher dans le titre et la description, sous un tarif maximum.
- **Fichiers** : `backend/app/{repositories,schemas}/item.py`, `backend/app/routers/items.py`,
  `backend/tests/test_recherche.py`
- **Changements** : `icontains` par mot ; `tarif_max` (`gt=0`, 8 chiffres, 2 décimales) ; `/items/search`
  partage la requête : sa description devient « titre ou description ».
- **Tests** : AC-02.1 à AC-02.5 ; `test_rech_filtres_combines` ; `test_rech_caractere_nul_renvoie_422`.
- **Critères** : AC-02.1 à AC-02.5
- **Vérification** : `docker compose exec backend pytest -q -k "rech_ac_02 or item"`

### Étape 4 — Nombre total de résultats

- **Objectif** : permettre la pagination sans changer le corps de la réponse.
- **Fichiers** : `backend/app/{repositories,services,schemas}/item.py`, `backend/app/routers/items.py`,
  `backend/tests/{test_recherche,test_items}.py`
- **Changements** : conditions communes à la liste et au `count` ; en-tête posé par le router et documenté ;
  `skip` borné à 2³¹-1 (PostgreSQL échoue en `500` à partir de 2⁶³), cas ajouté à `..._parametre_invalide_...`.
- **Tests et critères** : AC-03.1 à AC-03.3
- **Vérification** : `curl -si localhost:8000/items | grep -i x-total-count`

### Étape 5 — Frontend : formulaire, résultats et pages

- **Objectif** : chercher et parcourir depuis `/items`, dont l'adresse garde les filtres.
- **Fichiers** : `frontend/app/api_client.py`, `frontend/app/routers/items.py`,
  `frontend/app/templates/items/list.html`, `frontend/app/static/style.css`
- **Changements** : `chercher_items` renvoie la liste et le total, et remplace `list_items` ; champs lus comme
  du texte, vides omis, virgule acceptée ; `422` → même page, saisie et messages français ; 20 par page ; page
  illisible, nulle ou trop grande → `404` avec lien vers la première ; titre « Objets », car tout n'est pas libre.
- **Critères** : affichage d'AC-01.5, AC-02.5, US-03 (recette 1, 2, 5 à 7)
- **Vérification** : lint, puis
  `curl -s "localhost:8080/items?q=velo&date_debut=2020-01-01&date_fin=2020-01-05" | grep -E "passée|velo"`

### Étape 6 — Frontend : dates transmises à l'annonce

- **Objectif** : réserver sans ressaisir les dates.
- **Fichiers** : `frontend/app/routers/{items,reservations}.py`,
  `frontend/app/templates/items/{list,detail}.html`, `README.md`
- **Changements** : liens avec les dates ; `saisie` préremplie ; lien « Connectez-vous » qui les garde dans
  `suivant` ; `reserver` affiche le message propre à `creneau_passe` ou `creneau_inverse`.
- **Critères** : AC-01.6 (recette 3 et 4)
- **Vérification** : lint, `pytest --cov=app --cov-fail-under=90`, puis
  `curl -s "localhost:8080/items/$ID?date_debut=2027-03-01&date_fin=2027-03-05" | grep -c 'value="2027-03-0'` (2)

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_rech_ac_01_1_materiel_reserve_sur_ces_dates_absent` | 2 |
| AC-01.2 | `test_rech_ac_01_2_reservation_jointive_n_empeche_pas` | 2 |
| AC-01.3 | `test_rech_ac_01_3_reservation_annulee_ou_terminee_ignoree` | 2 |
| AC-01.4 | `test_rech_ac_01_4_materiel_indisponible_absent` | 2 |
| AC-01.5 | `test_rech_ac_01_5_creneau_invalide_refuse_avec_son_type` (5 cas) ; saisie : recette 2 | 2, 5 |
| AC-01.6 | Recette 3 | 6 |
| AC-02.1 | `test_rech_ac_02_1_mot_du_titre_sans_tenir_compte_de_la_casse` | 3 |
| AC-02.2 | `test_rech_ac_02_2_mot_present_seulement_dans_la_description` | 3 |
| AC-02.3 | `test_rech_ac_02_3_tarif_maximum_inclus` (10 € : celle à 5 € ; 12 € : les deux) | 3 |
| AC-02.4 | `test_rech_ac_02_4_caracteres_speciaux_cherches_tels_quels` (`%`, `_`, `/`, `\` : seule l'annonce qui les contient) | 3 |
| AC-02.5 | `test_rech_ac_02_5_tarif_maximum_nul_ou_negatif_refuse` ; explication : recette 2 | 3, 5 |
| AC-03.1 | `test_rech_ac_03_1_pages_sans_doublon_avec_filtres_et_total` ; recette 5 | 4, 5 |
| AC-03.2 | `test_rech_ac_03_2_aucun_resultat_total_zero` ; message et lien : recette 6 | 4, 5 |
| AC-03.3 | `test_rech_ac_03_3_page_au_dela_de_la_fin_vide_sans_erreur` ; recette 7 | 4, 5 |

## 5. Migration et retour arrière

- Aucune migration, aucune donnée modifiée. Les réservations passées restent lisibles, clôturables, annulables.
- Pour annuler : `git revert` des étapes, de la dernière à la première.

## 6. Recette manuelle

1. Vélo réservé de J+10 à J+15, tente libre : J+12 → J+14 montre la tente ; J+15 → J+18, les deux.
2. Fin avant début, une seule date, début hier, tarif -3 : chaque fois une explication, et la saisie reste.
3. Ouvrir un résultat : dates remplies. Déconnecté, suivre « Connectez-vous » : toujours remplies ; réserver.
4. Sur l'annonce, réserver à partir d'hier : le message dit que la date est passée, la saisie reste.
5. Plus de 20 résultats avec un filtre : page 2 sans doublon, mêmes filtres, même total.
6. Recherche sans résultat : le message le dit, « Effacer les filtres » ramène tout le catalogue.
7. `/items?page=999` et `/items?page=abc` : pas d'erreur technique, lien vers la première page.
