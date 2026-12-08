# AGENTS.md

Learning switch pour le contrôleur SDN POX, testé sans Mininet (tests
unitaires) puis avec Mininet dans Docker (test d'intégration).

## Code réservé à l'humain

`src/sdn_tp/l2_logic.py` est écrit et modifié à la main uniquement. Ne le
modifie jamais : si un changement y semble nécessaire, décris-le dans ta
réponse et attends que l'humain le fasse.

## Commandes

- `uv sync` : installer l'environnement ; `uv add` pour une dépendance.
- `make check` : format, lint, types, tests unitaires ; vert avant tout commit.
- `make test-integration` : `pingall` dans Mininet (Docker privilégié, ~20 s).
- `make ci` : la pipeline de `.gitlab-ci.yml`, en local.

## Architecture

- `src/sdn_tp/l2_logic.py` : logique pure du learning switch, sans aucun
  import de POX.
- Toute autre logique de décision (filtrage, statistiques) va dans son propre
  module pur, sur le même modèle, avec ses tests de logique.
- `src/sdn_tp/l2_switch.py` : composant POX, qui traduit les événements
  OpenFlow en appels à la logique pure et ses décisions en messages OpenFlow.

## Tests

- Tests de logique (`tests/unit/test_l2_logic.py`) : appels directs, sans
  mock.
- Tests du composant (`tests/unit/test_l2_switch.py`) : événement `PacketIn` et
  connexion en mocks, avec de vraies trames `pox.lib.packet` ; on vérifie les
  messages passés à `connection.send`.
- Chaque test porte le marqueur `unit` ou `integration` (`--strict-markers`).

## Pièges de POX

- POX vient du fork `inpprenable/pox` (branche `tp-devops`), installé par uv :
  le paquet `pox` de PyPI est un autre projet. Python 3.13 uniquement.
- `pox.core.core` vaut `None` hors du contrôleur : `tests/conftest.py`
  l'initialise pour les tests.
- POX n'est pas typé : ty le traite comme `Any` (voir `pyproject.toml`).

## Façon de travailler

- TDD : pour chaque changement de comportement, écrire d'abord le test,
  le lancer et montrer qu'il échoue, puis écrire le code qui le fait passer.
- Une fonctionnalité = une suite de petits commits, chacun avec `make check`
  vert.
- Messages de commit en français, à l'impératif : « Ajoute le filtrage IP ».
- En cas de doute sur un choix de conception (format de fichier, nouvelle
  dépendance), proposer les options et attendre la réponse.
