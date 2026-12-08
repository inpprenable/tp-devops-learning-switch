"""Tests de logique : l2_logic est appelé directement, sans aucun mock."""

import pytest

from sdn_tp.l2_logic import Action, decide, learn

pytestmark = pytest.mark.unit

H1 = "00:00:00:00:00:01"
H2 = "00:00:00:00:00:02"


def test_learn_remembers_source_port() -> None:
    mac_table: dict[str, int] = {}

    learn(mac_table, H1, 1)

    assert mac_table == {H1: 1}


def test_learn_updates_moved_host() -> None:
    mac_table = {H1: 1}

    learn(mac_table, H1, 3)

    assert mac_table == {H1: 3}


def test_decide_floods_unknown_destination() -> None:
    assert decide({H1: 1}, H2, 1, multicast=False) == (Action.FLOOD, None)


def test_decide_forwards_to_known_port() -> None:
    assert decide({H2: 2}, H2, 1, multicast=False) == (Action.FORWARD, 2)


def test_decide_drops_frame_for_its_own_port() -> None:
    assert decide({H2: 1}, H2, 1, multicast=False) == (Action.DROP, None)


def test_decide_floods_multicast_even_if_known() -> None:
    broadcast = "ff:ff:ff:ff:ff:ff"

    assert decide({broadcast: 2}, broadcast, 1, multicast=True) == (Action.FLOOD, None)


def test_decide_does_not_modify_table() -> None:
    mac_table = {H2: 2}

    decide(mac_table, H1, 2, multicast=False)

    assert mac_table == {H2: 2}
