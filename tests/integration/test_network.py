"""Tests d'intégration : le learning switch dans un réseau éclaté en conteneurs.

pytest-docker démarre la pile de compose.yaml avant les tests et l'arrête
après : POX (le code du projet), un switch Open vSwitch, et trois clients
h1, h2, h3 reliés chacun à un port du switch. Les tests tournent sur la VM
et pilotent les conteneurs avec « docker compose exec ».
"""

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from pytest_docker.plugin import Services

pytestmark = pytest.mark.integration

IP = {"h1": "10.0.0.1", "h2": "10.0.0.2", "h3": "10.0.0.3"}
MAC = {"h1": "00:00:00:00:00:01", "h2": "00:00:00:00:00:02"}

Exec = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture(scope="session")
def docker_compose_file(pytestconfig: pytest.Config) -> list[str]:
    """Fichiers compose à utiliser (remplace la fixture de pytest-docker).

    Comme docker compose, on ajoute compose.override.yaml s'il existe.
    """
    root = Path(pytestconfig.rootpath)
    files = [root / "compose.yaml", root / "compose.override.yaml"]
    return [str(f) for f in files if f.exists()]


@pytest.fixture(scope="session")
def compose(docker_compose_file: list[str], docker_compose_project_name: str) -> list[str]:
    """Début de la commande docker compose qui vise la pile des tests."""
    command = ["docker", "compose", "-p", docker_compose_project_name]
    for f in docker_compose_file:
        command += ["-f", f]
    return command


@pytest.fixture(scope="session")
def run(compose: list[str], docker_services: Services) -> Exec:
    """Lance une commande dans un conteneur, une fois le réseau prêt."""

    def run_in(service: str, *command: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [*compose, "exec", "-T", service, *command],
            capture_output=True,
            text=True,
            timeout=60,
        )

    # switch.sh crée /tmp/pret quand le switch est connecté à POX
    docker_services.wait_until_responsive(
        check=lambda: run_in("switch", "test", "-f", "/tmp/pret").returncode == 0,
        timeout=120.0,
        pause=0.5,
    )
    return run_in


def ping(run: Exec, src: str, dst: str, count: int = 1) -> bool:
    """Vrai si toutes les requêtes ping de src vers dst ont une réponse."""
    result = run(src, "ping", "-c", str(count), "-i", "0.2", "-W", "2", IP[dst])
    return result.returncode == 0


def test_hosts_reach_each_other(run: Exec) -> None:
    assert ping(run, "h1", "h2")
    assert ping(run, "h1", "h3")
    assert ping(run, "h2", "h3")


def test_switch_installs_a_flow_towards_a_learned_host(run: Exec) -> None:
    assert ping(run, "h1", "h2")  # h2 répond : le switch a appris h1 -> port 1

    flows = run("switch", "ovs-ofctl", "dump-flows", "br0").stdout

    assert any(
        f"dl_dst={MAC['h1']}" in flow and "actions=output:1" in flow for flow in flows.splitlines()
    )


def test_third_host_does_not_see_traffic_between_two_others(compose: list[str], run: Exec) -> None:
    assert ping(run, "h1", "h2")  # apprentissage : les flux sont installés

    # h3 capture l'ICMP pendant que h1 envoie 10 pings à h2
    capture = subprocess.Popen(
        [
            *compose,
            "exec",
            "-T",
            "h3",
            "timeout",
            "5",
            "tcpdump",
            "-n",
            "-l",
            "-i",
            "eth0",
            "icmp",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert capture.stderr is not None
    capture.stderr.readline()  # « listening on eth0 » : la capture a commencé
    assert ping(run, "h1", "h2", count=10)
    seen_by_h3, _ = capture.communicate(timeout=30)

    assert "ICMP" not in seen_by_h3  # tcpdump affiche une ligne « ... ICMP echo ... »
