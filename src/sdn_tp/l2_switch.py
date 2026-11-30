"""Composant POX : un learning switch, qui relie OpenFlow à l2_logic.

Lancement : uv run pox openflow.of_01 sdn_tp.l2_switch
"""

import pox.openflow.libopenflow_01 as of
from pox.core import core
from pox.openflow import ConnectionUp, PacketIn
from pox.openflow.of_01 import Connection

from sdn_tp.l2_logic import Action, decide, learn

log = core.getLogger()


class LearningSwitch:
    """Learning switch associé à un switch connecté."""

    def __init__(self, connection: Connection) -> None:
        """Abonne le learning switch aux événements de la connexion.

        Args:
            connection: connexion OpenFlow vers le switch.
        """
        self.connection = connection
        self.mac_table: dict[str, int] = {}
        connection.addListeners(self)

    def _handle_PacketIn(self, event: PacketIn) -> None:
        """Apprend la source de la trame, puis l'inonde, la jette ou la transmet.

        Pour FORWARD, un flux est installé dans le switch : les trames
        suivantes de ce flux ne remontent plus au contrôleur.
        """
        packet = event.parsed
        src, dst = str(packet.src), str(packet.dst)

        learn(self.mac_table, src, event.port)
        action, out_port = decide(
            self.mac_table, dst, event.port, packet.dst.is_multicast
        )

        if action is Action.FLOOD:
            msg = of.ofp_packet_out(data=event.ofp, in_port=event.port)
            msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
        elif action is Action.FORWARD:
            msg = of.ofp_flow_mod(data=event.ofp)
            msg.match = of.ofp_match.from_packet(packet, event.port)
            msg.actions.append(of.ofp_action_output(port=out_port))
        else:  # DROP : on ne renvoie rien, le switch jette la trame
            log.warning("%s -> %s : même port %s, drop", src, dst, event.port)
            return

        self.connection.send(msg)


def _handle_ConnectionUp(event: ConnectionUp) -> None:
    log.info("Switch %s connecté", event.dpid)
    LearningSwitch(event.connection)


def launch() -> None:
    """Point d'entrée appelé par POX au chargement du composant."""
    core.openflow.addListenerByName("ConnectionUp", _handle_ConnectionUp)
