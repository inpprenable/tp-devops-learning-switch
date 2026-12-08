"""Tests de la simulation du fake : acheminement des trames selon les tables."""

import json
from pathlib import Path
from typing import Any

import pytest

from sdn_tp.simulation import Reseau, correspond

pytestmark = pytest.mark.unit

TOPO = json.loads((Path(__file__).parents[2] / "topologie.json").read_text())
S1 = "00-00-00-00-00-01"
H1, H2, H3, BC = "00:00:00:00:00:01", "00:00:00:00:00:02", "00:00:00:00:00:03", "ff:ff:ff:ff:ff:ff"


def flux(match: dict[str, Any], port: int | str, prio: int = 100) -> dict[str, Any]:
    return {"match": match, "actions": [{"type": "OUTPUT", "port": port}], "priority": prio}


def test_champ_absent_est_un_joker() -> None:
    trame = {"dl_src": H1, "dl_dst": H2, "dl_type": "IP", "in_port": 1}
    assert correspond({"dl_dst": H2}, trame)
    assert correspond({"dl_type": "0x0800"}, trame)
    assert not correspond({"dl_type": "ARP"}, trame)


def test_ping_ok_avec_les_flux_proactifs() -> None:
    tables = {
        S1: [flux({"dl_dst": BC}, "OFPP_FLOOD"), flux({"dl_dst": H1}, 1), flux({"dl_dst": H2}, 2)]
    }
    ok, lignes = Reseau(TOPO, tables).ping("h1", "h2")
    assert ok, lignes


def test_ping_echoue_sans_flux_retour() -> None:
    tables = {S1: [flux({"dl_dst": BC}, "OFPP_FLOOD"), flux({"dl_dst": H2}, 2)]}
    ok, lignes = Reseau(TOPO, tables).ping("h1", "h2")
    assert not ok
    assert "réponse ARP h2 -> h1 : PERDUE" in "\n".join(lignes)


def test_le_flux_le_plus_prioritaire_l_emporte() -> None:
    tables = {
        S1: [
            flux({"dl_dst": BC}, "OFPP_FLOOD"),
            flux({"dl_dst": H1}, 1),
            flux({"dl_dst": H3}, 3),
            flux({"dl_src": H1}, 2, prio=500),
        ]
    }
    ok, lignes = Reseau(TOPO, tables).ping("h1", "h3")
    assert not ok  # tout ce qui vient de h1 part vers h2
