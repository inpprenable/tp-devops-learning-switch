"""Tests du fake : il répond comme l'API northbound de POX (openflow.webservice)."""

import json
from pathlib import Path

import pytest

from sdn_tp.fake_controleur import FakeControleur

pytestmark = pytest.mark.unit

TOPO = json.loads((Path(__file__).parents[2] / "topologie.json").read_text())
S1 = "00-00-00-00-00-01"
FLOOD_BC = {"match": {"dl_dst": "ff:ff:ff:ff:ff:ff"}, "actions": [{"type": "OFPP_FLOOD"}]}


def test_get_switches_liste_les_ports_de_la_topologie() -> None:
    r = FakeControleur(TOPO).traiter({"method": "get_switches", "id": 1})
    assert r["id"] == 1
    assert [p["port_no"] for p in r["result"][0]["ports"]] == [1, 2, 3]


def test_set_table_remplace_toute_la_table() -> None:
    fake = FakeControleur(TOPO)
    fake.traiter({"method": "set_table", "params": {"dpid": S1, "flows": [FLOOD_BC]}})
    fake.traiter({"method": "set_table", "params": {"dpid": S1, "flows": []}})
    r = fake.traiter({"method": "get_flow_stats", "params": {"dpid": S1}})
    assert r["result"]["flowstats"] == []


def test_erreurs_comme_pox() -> None:
    fake = FakeControleur(TOPO)
    r = fake.traiter({"method": "get_flow_stats", "params": {"dpid": "00-00-00-00-00-09"}})
    assert r["error"]["message"] == "No such switch"
    assert fake.traiter({"method": "add_flow"})["error"]["message"] == "Method not found"


def test_trace_sans_flux_echoue() -> None:
    r = FakeControleur(TOPO).traiter({"method": "trace", "params": {"src": "h1", "dst": "h3"}})
    assert r["result"]["ok"] is False
