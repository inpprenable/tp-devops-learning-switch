"""Tests de logique : l2_logic est appelé directement, sans aucun mock."""

import pytest

from sdn_tp.l2_logic import learn

pytestmark = pytest.mark.unit

H1 = "00:00:00:00:00:01"


def test_learn_remembers_source_port() -> None:
    mac_table: dict[str, int] = {}

    learn(mac_table, H1, 1)

    assert mac_table == {H1: 1}
