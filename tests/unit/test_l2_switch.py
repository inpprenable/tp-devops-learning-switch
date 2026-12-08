"""Tests du composant : l'événement PacketIn et la connexion sont des mocks."""

from unittest.mock import Mock

import pox.openflow.libopenflow_01 as of
import pytest
from pox.lib.addresses import EthAddr
from pox.lib.packet.ethernet import ethernet
from pytest_mock import MockerFixture

from sdn_tp.l2_switch import LearningSwitch

pytestmark = pytest.mark.unit

H1 = "00:00:00:00:00:01"
H2 = "00:00:00:00:00:02"


def packet_in(mocker: MockerFixture, src: str, dst: str, port: int) -> Mock:
    """Faux événement PacketIn portant une vraie trame Ethernet."""
    frame = ethernet(src=EthAddr(src), dst=EthAddr(dst))
    return mocker.Mock(parsed=frame, port=port, ofp=b"trame")


@pytest.fixture
def connection(mocker: MockerFixture) -> Mock:
    return mocker.Mock()


def sent(connection: Mock) -> list[object]:
    """Messages OpenFlow envoyés au switch, dans l'ordre."""
    return [call.args[0] for call in connection.send.call_args_list]


def test_switch_listens_to_its_connection(connection: Mock) -> None:
    switch = LearningSwitch(connection)

    connection.addListeners.assert_called_once_with(switch)


def test_unknown_destination_is_flooded(mocker: MockerFixture, connection: Mock) -> None:
    switch = LearningSwitch(connection)

    switch._handle_PacketIn(packet_in(mocker, H1, H2, port=1))

    [msg] = sent(connection)
    assert isinstance(msg, of.ofp_packet_out)
    assert msg.in_port == 1
    assert [action.port for action in msg.actions] == [of.OFPP_FLOOD]


def test_known_destination_installs_a_flow(mocker: MockerFixture, connection: Mock) -> None:
    switch = LearningSwitch(connection)
    switch._handle_PacketIn(packet_in(mocker, H1, H2, port=1))  # apprend H1 -> 1

    switch._handle_PacketIn(packet_in(mocker, H2, H1, port=2))

    msg = sent(connection)[-1]
    assert isinstance(msg, of.ofp_flow_mod)
    assert msg.match.in_port == 2
    assert msg.match.dl_dst == EthAddr(H1)
    assert [action.port for action in msg.actions] == [1]


def test_frame_for_its_own_port_is_dropped(mocker: MockerFixture, connection: Mock) -> None:
    switch = LearningSwitch(connection)
    switch._handle_PacketIn(packet_in(mocker, H1, H2, port=1))  # apprend H1 -> 1
    connection.send.reset_mock()

    switch._handle_PacketIn(packet_in(mocker, H2, H1, port=1))

    connection.send.assert_not_called()
