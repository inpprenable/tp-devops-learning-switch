# sdn-tp : projet de départ du TP 2

Learning switch POX. La logique (`src/sdn_tp/l2_logic.py`) est à compléter ;
le composant POX (`src/sdn_tp/l2_switch.py`) est fourni.

```bash
uv sync                 # environnement + dépendances (groupes dev et test)
make check              # format, lint, types, tests unitaires
make ci                 # la pipeline de .gitlab-ci.yml, en local (gitlab-ci-local)
make ci-docker          # repli : make check dans un conteneur neuf
make test-integration   # POX + Mininet dans Docker (pingall)
uv run pox openflow.of_01 sdn_tp.l2_switch   # lancer le contrôleur
```
