# Retour d'expérience

## Comment j'ai travaillé

J'ai d'abord demandé à l'agent de m'énoncer ce qu'il y avait à faire. Ensuite, nous avons organisé le dépôt, puis
la façon de travailler : une branche et une pull request par fonctionnalité, avec une fiche, un plan et une
relecture.

Les tâches sans réflexion, il les faisait. Les fonctionnalités et les choix, c'est moi qui les décidais : il me
présentait les options avec sa recommandation, et je tranchais. J'ai souvent suivi ses conseils.

## Où l'agent s'est trompé

Il s'est trompé sur quelques points visuels et quelques incohérences.

- **Des annonces « WWWW » et « XXXX » dans le catalogue.** Je les ai vues en ouvrant le site. C'étaient des
  données d'essai oubliées par l'agent. Elles ont été supprimées, et l'agent relecteur ne crée plus rien dans la
  base.
- **Des pages jolies mais pas finies.** Les tests étaient verts, mais j'ai demandé une critique du catalogue et de
  l'annonce. Elle a montré que le prix total n'était écrit nulle part et qu'on annulait un prêt en un seul clic.
  J'ai demandé de tout corriger, et j'ai choisi les règles : le jour de retour n'est pas payé, et chaque action
  définitive se confirme.
- **Un prêt fini pouvait encore être annulé**, ce qui empêchait l'emprunteur de donner son avis. C'est la
  relecture qui l'a trouvé ; j'ai décidé de l'interdire.

Le détail est dans le [journal](agent/journal.md) et dans la review de chaque fonctionnalité.

## Ce que je ferais autrement

- M'organiser plus tôt : presque toutes les fonctionnalités ont été faites le dernier jour.
- Passer plus de temps sur le front-end et sur l'interface.
- Penser davantage aux différents cas : objet indisponible, dates déjà prises, prêt déjà fini.
