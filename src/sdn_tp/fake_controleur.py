"""Fake du contrôleur : imite l'API openflow.webservice de POX, sans switch.

Les switches viennent de la topologie ; les tables de flux sont en mémoire.
Lancement : uv run fake-controleur [port]
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from sdn_tp.simulation import Reseau

ERREUR_SERVEUR = -32000
METHODE_INCONNUE = -32601


def _erreur(code: int, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message}}


def _normalise_action(action: dict[str, Any]) -> dict[str, Any]:
    type_ = action["type"].upper()
    if not type_.startswith("OFPAT_"):
        type_ = "OFPAT_" + type_
    return {**action, "type": type_, "max_len": 0}


def _statistiques(flux: dict[str, Any]) -> dict[str, Any]:
    """Un flux tel que get_flow_stats le renvoie (valeurs par défaut de POX)."""
    return {
        "actions": [_normalise_action(a) for a in flux.get("actions", [])],
        "byte_count": 0,
        "cookie": flux.get("cookie", 0),
        "duration_nsec": 0,
        "duration_sec": 0,
        "hard_timeout": flux.get("hard_timeout", 0),
        "idle_timeout": flux.get("idle_timeout", 0),
        "match": flux.get("match", {}),
        "packet_count": 0,
        "priority": flux.get("priority", 32768),
        "table_id": 0,
    }


class FakeControleur:
    """État du réseau simulé et traitement des requêtes JSON-RPC."""

    def __init__(self, topologie: dict[str, Any]) -> None:
        """Crée un switch, à table vide, par switch de la topologie."""
        self.topologie = topologie
        self.switches = {s["dpid"]: s for s in topologie["switches"]}
        self.tables: dict[str, list[dict[str, Any]]] = {d: [] for d in self.switches}

    def traiter(self, requete: dict[str, Any]) -> dict[str, Any]:
        """Répond à une requête JSON-RPC comme le ferait POX."""
        methode = requete.get("method")
        params = requete.get("params") or {}
        dpid = str(params.get("dpid"))
        if methode == "get_switches":
            reponse: dict[str, Any] = {"result": self._switches()}
        elif methode == "trace":  # n'existe pas dans POX : propre au fake
            reponse = self._trace(str(params.get("src")), str(params.get("dst")))
        elif methode not in ("get_flow_stats", "set_table"):
            reponse = _erreur(METHODE_INCONNUE, "Method not found")
        elif dpid not in self.switches:
            reponse = _erreur(ERREUR_SERVEUR, "No such switch")
        elif methode == "get_flow_stats":
            flux = [_statistiques(f) for f in self.tables[dpid]]
            reponse = {"result": {"flowstats": flux, "dpid": dpid}}
        else:
            self.tables[dpid] = list(params.get("flows", []))
            reponse = {"result": {"flowmod": True, "dpid": dpid}}
        return {**reponse, "id": requete.get("id")}

    def _trace(self, src: str, dst: str) -> dict[str, Any]:
        reseau = Reseau(self.topologie, self.tables)
        for h in (src, dst):
            if h not in reseau.hotes:
                return _erreur(ERREUR_SERVEUR, f"No such host: {h}")
        ok, lignes = reseau.ping(src, dst)
        return {"result": {"ok": ok, "lignes": lignes}}

    def _switches(self) -> list[dict[str, Any]]:
        return [
            {
                "dpid": dpid,
                "n_tables": 254,
                "ports": [
                    {
                        "port_no": p,
                        "hw_addr": f"02:00:00:00:00:{p:02x}",
                        "name": f"{s['nom']}-eth{p}",
                    }
                    for p in s["ports"]
                ],
            }
            for dpid, s in self.switches.items()
        ]


def serveur_http(fake: FakeControleur, port: int) -> ThreadingHTTPServer:
    """Serveur HTTP qui expose le fake sur /OF/, comme POX."""

    class Gestionnaire(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802 (nom imposé par http.server)
            if self.path != "/OF/":
                self.send_error(404)
                return
            longueur = int(self.headers.get("Content-Length", 0))
            reponse = fake.traiter(json.loads(self.rfile.read(longueur)))
            corps = json.dumps(reponse).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002, ANN401
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Gestionnaire)


def main() -> None:
    """Lance le fake sur le port 8000, ou sur celui donné."""
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    topologie = json.loads(Path("topologie.json").read_text())
    print(f"Fake du contrôleur sur http://127.0.0.1:{port}/OF/")
    serveur_http(FakeControleur(topologie), port).serve_forever()
