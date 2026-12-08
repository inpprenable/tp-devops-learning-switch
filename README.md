# TP 3 : projet de départ

Suite du projet du TP 2 (learning switch POX). Fourni pour le TP 3 :

| Fichier | Rôle |
|---|---|
| `src/sdn_tp/limiteur.py` | limite le nombre de requêtes par minute vers le LLM |
| `.env.example` | réglages du LLM (Groq par défaut) ; à copier en `.env`, jamais commité |
| `tests/eval/` | harnais d'eval : un scénario (`ping_h1_h2`), le décompte des requêtes |
| `topologie.json` | hôtes (MAC, IP, port) et switch du réseau de test |
| `src/sdn_tp/fake_controleur.py`, `simulation.py` | fake de l'API northbound de POX, avec `trace` |

```bash
uv sync
make check                     # format, lint, types, tests unitaires
uv run fake-controleur 8000    # le fake, sur http://127.0.0.1:8000/OF/
curl -s -X POST localhost:8000/OF/ -d '{"method":"get_switches","id":1}'
```
