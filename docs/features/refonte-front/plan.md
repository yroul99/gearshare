# Plan d'implémentation — Une interface qu'on a envie d'utiliser

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé par Yoan le 20 décembre 2026, une fois le code écrit

## 1. Direction visuelle

L'idée est celle d'un **local de prêt de matériel** : chaque objet porte son étiquette. Le prix est une
étiquette jaune, seul élément décoratif ; le reste est sobre.

- Vert profond pour la recherche et les actions, jaune pour les étiquettes et l'onglet actif, fond clair.
- Une seule police, Bricolage Grotesque (licence OFL), servie par l'application.
- Trois boutons : principal, secondaire, dangereux. Une seule action principale par bloc.
- Les tableaux deviennent des blocs sur téléphone ; aucun JavaScript.

## 2. Étapes

| Étape | Fichiers | Critères | Vérification |
|---|---|---|---|
| 1. Commande de démonstration | `backend/app/demo.py`, `backend/tests/test_demo.py` | AC-04.1, AC-04.2 | `pytest -k demo` |
| 2. Formats et calendrier | `frontend/app/{affichage,calendrier,templating}.py`, `docker-compose.yml` (heure de Paris) | AC-01.1 à AC-01.3 | tests de l'étape 4 |
| 3. Style et pages | `frontend/app/static/`, `frontend/app/templates/`, `frontend/app/routers/{items,reservations}.py` | AC-01.1, AC-02.1, AC-02.2, AC-03.1 | navigateur, 375 et 1280 pixels |
| 4. Tests du frontend | `frontend/tests/`, `frontend/{Dockerfile,requirements.txt,pytest.ini}`, `docker-compose.yml`, CI, `README.md`, `AGENTS.md` | tous sauf AC-02 | `docker compose exec frontend pytest -q` |

## 3. Points d'attention

- `reserver` et la page de l'annonce partagent `contexte_detail` : le calendrier y est ajouté une seule fois.
- Les tests du frontend remplacent l'API par une fausse : ils vérifient l'affichage, pas les règles métier.
- Étapes 1 à 4 : les adresses, les noms de champs et les textes des boutons ne changent pas, les recettes
  existantes servent de filet.

## 4. Recette

1. Rejouer les recettes des avis, de « Mon espace » et de la recherche.
2. Dans un navigateur, à 375 et 1280 pixels : catalogue, annonce, connexion, formulaire, trois onglets.
3. Au clavier : lien « Aller au contenu », puis réservation complète.
4. Base vide : commande de démonstration, deux fois.

## 5. Retour arrière

Aucune migration : `git revert` des étapes.

## 6. Étape 5, ajoutée après la critique des pages

Une critique du catalogue et de l'annonce, demandée par Yoan une fois les étapes 1 à 4 finies, a relevé cinq
problèmes importants. Yoan a choisi de tout corriger.

| Problème | Correction | Fichiers |
|---|---|---|
| Un matériel indisponible invitait à se connecter | L'indisponibilité passe d'abord | `items/detail.html` |
| Le refus s'affichait loin du formulaire, et les jours pris étaient verts | Message dans la carte, calendrier remonté, jours pris ambre et barrés | `items/detail.html`, `calendrier.py`, `style.css` |
| Le total n'était écrit nulle part | Filtre `duree_et_total`, bouton « Voir le total » (formulaire en lecture), confirmation détaillée | `affichage.py`, `routers/{items,reservations}.py` |
| Annuler et clôturer partaient au premier clic | Confirmation et message, dans un gabarit commun ; refus de l'API avant le début | `_actions.html`, `backend/app/services/reservation.py` |
| Sur téléphone, la recherche occupait tout l'écran | Champs resserrés, annonces plus compactes | `items/list.html`, `style.css` |

Autres fichiers touchés : `base.html` (onglet actif sur une annonce), `espace/annonces.html` (couleur de
« Indisponible »), `espace/prets.html` (gabarit commun), `templating.py` (le nouveau filtre),
`backend/app/schemas/identifiant.py` et les routeurs (borne haute des identifiants), les tests des deux côtés.

La confirmation de réservation lit l'identifiant dans l'adresse et le cherche parmi les réservations de
l'utilisateur : une adresse tapée à la main n'affiche rien.
