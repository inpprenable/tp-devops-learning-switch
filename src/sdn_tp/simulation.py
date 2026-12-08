"""Simulation d'acheminement : suit des trames à travers les tables de flux.

Sert au fake (méthode trace) : sans switch réel, on vérifie qu'un
ping entre deux hôtes passerait avec les flux installés. Un ping, c'est quatre
trames : requête ARP (broadcast), réponse ARP, requête ICMP, réponse ICMP.

Les flux sont au format de set_table (POX openflow.webservice) :
{"match": {...}, "actions": [{"type": "OUTPUT", "port": 2}], "priority": 100}.
Un champ absent du match est un joker. Sans flux correspondant (table-miss),
la trame part au contrôleur : sans composant pour la traiter, elle est perdue.
"""

from typing import Any

BROADCAST = "ff:ff:ff:ff:ff:ff"
PRIORITE_PAR_DEFAUT = 32768
PORTS_INONDATION = {"OFPP_FLOOD", "OFPP_ALL", "FLOOD", "ALL"}
TYPES = {
    "ip": "IP",
    "ipv4": "IP",
    "0x0800": "IP",
    "2048": "IP",
    "arp": "ARP",
    "0x0806": "ARP",
    "2054": "ARP",
}


def _type(valeur: Any) -> str:  # noqa: ANN401
    return TYPES.get(str(valeur).lower(), str(valeur).upper())


def correspond(match: dict[str, Any], trame: dict[str, Any]) -> bool:
    """Vrai si tous les champs présents dans le match ont la valeur de la trame."""
    for champ, valeur in match.items():
        if champ == "dl_type":
            if _type(valeur) != trame["dl_type"]:
                return False
        elif champ in ("nw_src", "nw_dst"):
            if str(valeur).removesuffix("/32") != trame.get(champ):
                return False
        elif champ in ("dl_src", "dl_dst"):
            if str(valeur).lower() != trame[champ]:
                return False
        elif trame.get(champ) != valeur:
            return False
    return True


def flux_applicable(table: list[dict[str, Any]], trame: dict[str, Any]) -> dict[str, Any] | None:
    """Le flux de plus haute priorité qui correspond à la trame, ou None."""
    candidats = [f for f in table if correspond(f.get("match", {}), trame)]
    if not candidats:
        return None
    return max(candidats, key=lambda f: f.get("priority", PRIORITE_PAR_DEFAUT))


def resume_flux(flux: dict[str, Any]) -> str:
    """Un flux en une ligne : priorité, match, actions."""
    match = ", ".join(f"{k}={v}" for k, v in flux.get("match", {}).items()) or "tout"
    ports = [str(a.get("port")) for a in flux.get("actions", [])]
    priorite = flux.get("priority", PRIORITE_PAR_DEFAUT)
    return f"prio {priorite} | {match} -> {', '.join(ports) or 'drop'}"


class Reseau:
    """Topologie et tables de flux, de quoi suivre une trame."""

    def __init__(self, topologie: dict[str, Any], tables: dict[str, list[dict[str, Any]]]) -> None:
        """Les tables sont indexées par dpid, comme dans la topologie."""
        self.tables = tables
        self.switches = {s["nom"]: s for s in topologie["switches"]}
        self.hotes = {h["nom"]: h for h in topologie["hotes"]}
        # (switch, port) -> ("hote", nom) ou ("switch", nom, port d'arrivée)
        self.bouts: dict[tuple[str, int], tuple[Any, ...]] = {
            (h["switch"], h["port"]): ("hote", h["nom"]) for h in topologie["hotes"]
        }
        for lien in topologie.get("liens", []):
            self.bouts[(lien["a"], lien["port_a"])] = ("switch", lien["b"], lien["port_b"])
            self.bouts[(lien["b"], lien["port_b"])] = ("switch", lien["a"], lien["port_a"])

    def envoyer(self, trame: dict[str, Any], depuis: str) -> tuple[set[str], list[str]]:
        """Émet une trame depuis un hôte ; renvoie les hôtes atteints et le parcours."""
        hote = self.hotes[depuis]
        atteints: set[str] = set()
        parcours: list[str] = []
        self._switch(trame, hote["switch"], hote["port"], atteints, parcours, sauts=0)
        return atteints, parcours

    def _switch(
        self,
        trame: dict[str, Any],
        nom: str,
        port_arrivee: int,
        atteints: set[str],
        parcours: list[str],
        sauts: int,
    ) -> None:
        if sauts > 10:
            parcours.append(f"{nom} : boucle (plus de 10 sauts), trame abandonnée")
            return
        switch = self.switches[nom]
        flux = flux_applicable(self.tables[switch["dpid"]], {**trame, "in_port": port_arrivee})
        if flux is None:
            parcours.append(f"{nom} : aucun flux (table-miss), trame perdue")
            return
        sorties: list[int] = []
        for action in flux.get("actions", []):
            port = action.get("port")
            if str(port).upper() in PORTS_INONDATION:
                sorties += [p for p in switch["ports"] if p != port_arrivee]
            elif str(port).upper() in ("OFPP_IN_PORT", "IN_PORT"):
                sorties.append(port_arrivee)
            elif isinstance(port, int):
                sorties.append(port)
        parcours.append(f"{nom} : {resume_flux(flux)}")
        if not sorties:
            parcours.append(f"{nom} : aucune sortie, trame jetée")
        for port in sorties:
            bout = self.bouts.get((nom, port))
            if bout is None:
                parcours.append(f"{nom} port {port} : rien de branché")
            elif bout[0] == "hote":
                atteints.add(bout[1])
            else:
                self._switch(trame, bout[1], bout[2], atteints, parcours, sauts + 1)

    def ping(self, src: str, dst: str) -> tuple[bool, list[str]]:
        """Simule un ping src -> dst : ARP aller et retour, puis ICMP aller et retour."""
        h_src, h_dst = self.hotes[src], self.hotes[dst]
        etapes = [
            ("requête ARP", src, dst, BROADCAST, "ARP"),
            ("réponse ARP", dst, src, h_src["mac"], "ARP"),
            ("requête ICMP", src, dst, h_dst["mac"], "IP"),
            ("réponse ICMP", dst, src, h_src["mac"], "IP"),
        ]
        lignes: list[str] = []
        for nom, de, vers, dl_dst, dl_type in etapes:
            trame = {
                "dl_src": self.hotes[de]["mac"],
                "dl_dst": dl_dst,
                "dl_type": dl_type,
                "nw_src": self.hotes[de]["ip"],
                "nw_dst": self.hotes[vers]["ip"],
            }
            atteints, parcours = self.envoyer(trame, de)
            ok = vers in atteints
            autres = sorted(atteints - {vers})
            fuite = f" (vue aussi par {', '.join(autres)})" if autres else ""
            lignes.append(f"{nom} {de} -> {vers} : {'livrée' if ok else 'PERDUE'}{fuite}")
            lignes += [f"    {p}" for p in parcours]
            if not ok:
                return False, [f"ping {src} -> {dst} : ÉCHEC", *lignes]
        return True, [f"ping {src} -> {dst} : OK", *lignes]
