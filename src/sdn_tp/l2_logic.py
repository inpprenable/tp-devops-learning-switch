"""Logique d'un learning switch, sans aucune dépendance à POX.

Le switch tient une table MAC : pour chaque adresse MAC source déjà vue,
le port par lequel elle est joignable, par exemple
{"00:00:00:00:00:01": 1, "00:00:00:00:00:02": 2}.
"""

from enum import Enum


class Action(Enum):
    """Ce que le switch fait d'une trame."""

    FLOOD = "flood"  # renvoyer sur tous les ports, sauf le port d'arrivée
    DROP = "drop"  # ne rien renvoyer
    FORWARD = "forward"  # renvoyer sur un seul port


def learn(mac_table: dict[str, int], src: str, in_port: int) -> None:
    """Retient que l'adresse src est joignable par le port in_port.

    La table est modifiée sur place. Si src est déjà connue, son port est
    remplacé par in_port : la machine a pu être déplacée sur un autre port.

    Args:
        mac_table: table MAC du switch, modifiée par la fonction.
        src: adresse MAC source de la trame, par exemple '00:00:00:00:00:01'.
        in_port: numéro du port d'arrivée de la trame, par exemple 1.

    Example:
        Avec une table vide, learn(table, '00:00:00:00:00:01', 1) donne
        la table {'00:00:00:00:00:01': 1}.
    """
    mac_table[src] = in_port


def decide(
    mac_table: dict[str, int], dst: str, in_port: int, multicast: bool
) -> tuple[Action, int | None]:
    """Choisit quoi faire d'une trame à destination de dst.

    Les cas sont examinés dans cet ordre :

    1. dst est multicast (broadcast compris) : FLOOD ;
    2. dst n'est pas dans la table : FLOOD ;
    3. dst est joignable par le port d'arrivée in_port : DROP (la trame
       est déjà arrivée de ce côté, inutile de la renvoyer) ;
    4. sinon : FORWARD vers le port associé à dst dans la table.

    La table n'est pas modifiée.

    Args:
        mac_table: table MAC du switch.
        dst: adresse MAC destination, par exemple '00:00:00:00:00:02'.
        in_port: numéro du port d'arrivée de la trame.
        multicast: True si dst est une adresse multicast.

    Returns:
        Le couple (action, port de sortie). Le port de sortie n'a de sens
        que pour FORWARD ; il vaut None pour FLOOD et DROP.

    Example:
        Avec la table {'00:00:00:00:00:02': 2} et une trame arrivée par le
        port 1 : decide(table, '00:00:00:00:00:02', 1, False) renvoie
        (Action.FORWARD, 2), et decide(table, '00:00:00:00:00:03', 1, False)
        renvoie (Action.FLOOD, None).
    """
    if multicast or dst not in mac_table:
        return Action.FLOOD, None
    out_port = mac_table[dst]
    if out_port == in_port:
        return Action.DROP, None
    return Action.FORWARD, out_port
