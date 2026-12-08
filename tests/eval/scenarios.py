"""Scénarios de l'eval : des données, pour compter les requêtes avant de lancer.

Chaque étape est une trame (1 trame = 1 requête au LLM) et ce qu'on attend :
(src, dst, port d'arrivée, multicast, action, port de sortie, mémoire après).
"""

from sdn_tp.l2_logic import Action

H1, H2 = "00:00:00:00:00:01", "00:00:00:00:00:02"
BC = "ff:ff:ff:ff:ff:ff"
PORTS = {1, 2, 3}

type Etape = tuple[str, str, int, bool, Action, int | None, dict[str, int]]

SCENARIOS: dict[str, tuple[dict[str, int], list[Etape]]] = {
    "ping_h1_h2": (
        {},
        [
            (H1, BC, 1, True, Action.FLOOD, None, {H1: 1}),
            (H2, H1, 2, False, Action.FORWARD, 1, {H1: 1, H2: 2}),
            (H1, H2, 1, False, Action.FORWARD, 2, {H1: 1, H2: 2}),
        ],
    ),
}


def nb_requetes(nom: str) -> int:
    """Nombre de requêtes au LLM que coûte un scénario."""
    return len(SCENARIOS[nom][1])
