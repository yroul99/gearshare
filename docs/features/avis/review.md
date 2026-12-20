# Review — Avis sur les prêts terminés

Relecture faite par l'agent `relecteur` dans un contexte neuf, sur la branche `feature/avis`, avec la fiche et
le plan. Il a reproduit chaque défaut en appelant l'application.

## Défauts remontés

| # | Défaut | Gravité | Décision |
|---|---|---|---|
| 1 | La page d'une annonce ne chargeait que 100 réservations, les plus anciennes d'abord. Un compte qui réserve puis annule 100 fois faisait disparaître le bouton « Clôturer » du prêteur | Moyenne | Corrigé : le frontend lit toutes les pages. Scénario rejoué |
| 2 | Un commentaire contenant un caractère NUL ou un surrogate isolé donnait une erreur 500 | Mineure | Corrigé pour tous les textes saisis, dont le titre d'une annonce, qui avait déjà le défaut |
| 3 | Au-delà de 100 avis, les plus anciens étaient cachés sans le dire | Mineure | Corrigé avec le n° 1 |
| 4 | Une note vide affichait du JSON brut, en anglais | Mineure | Corrigé, ainsi que pour les autres formulaires |
| 5 | Un commentaire fait d'espaces était publié | Mineure | Corrigé dans le schéma |
| 6 | Les retours à la ligne d'un commentaire n'étaient pas affichés | Mineure | Corrigé en CSS |
| 7 | L'arrondi de la moyenne n'était couvert par aucun test : 5 et 4 tombent juste | Test | Test ajouté (5, 4, 4 → 4,3) |
| 8 | Rien ne testait la pagination des avis, ni l'absence d'une requête par ligne sur deux listes | Test | Tests ajoutés |
| 9 | La date d'un avis est en UTC : publié à 0 h 30 à Paris, il est daté de la veille | Remarque | Reporté à la refonte du frontend, qui reprend l'affichage des dates |
| 10 | Un identifiant démesuré dans l'adresse donne une erreur 500, comme avant la feature | Remarque | Écarté : aucun lien n'y mène et rien n'est exposé |

En corrigeant le n° 2, un problème voisin est apparu : les erreurs `422` renvoyaient la valeur refusée, y compris
un mot de passe trop court. L'API ne renvoie plus que le champ et le motif.

## Les tests protègent-ils vraiment les règles ?

Chaque règle a été cassée dans une copie du code, puis toute la suite relancée. Les 11 ont été détectées.

| Règle cassée | Premier test passé au rouge |
|---|---|
| Clôture sans vérifier le prêteur | `test_ac_01_3_seul_le_preteur_peut_cloturer` |
| Avis sans vérifier l'emprunteur | `test_ac_02_4_seul_l_emprunteur_peut_noter` |
| Avis sans vérifier que le prêt est terminé | `test_ac_02_5_noter_un_pret_non_termine_est_refuse` |
| Contrainte `UNIQUE` retirée | `test_la_base_refuse_un_second_avis_sur_la_meme_reservation` |
| Note acceptée en texte | `test_ac_02_7_avis_invalide_refuse_et_rien_enregistre[texte]` |
| Moyenne calculée sur tous les items | `test_la_moyenne_ne_compte_que_les_avis_de_l_item` |
| Email de l'auteur exposé | `test_ac_03_3_avis_du_plus_recent_au_plus_ancien_sans_email` |
| Arrondi retiré | `test_la_moyenne_est_arrondie_a_une_decimale` |
| Préchargement de l'auteur retiré, puis celui des avis (2 cas) | `test_les_listes_d_avis_et_de_reservations_ne_font_pas_une_requete_par_ligne` |
| Pagination retirée | `test_les_avis_sont_pagines` |

Les quatre derniers cas n'étaient pas détectés avant la relecture.

## Recette

Les 7 points du plan ont été joués à travers le frontend par un script qui remplit les formulaires comme un
navigateur, avec quatre visiteurs (Alice, Bob, Carol, anonyme).
