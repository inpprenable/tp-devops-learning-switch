"""Test d'intégration : le learning switch dans POX, une vraie topologie Mininet.

pytest-docker démarre la pile Docker (compose.yaml) avant le test et
l'arrête après. Le test tourne sur la VM ; Mininet est lancé dans le
conteneur avec « docker compose exec ».
"""

import socket
import subprocess
from pathlib import Path

import pytest
from pytest_docker.plugin import Services

pytestmark = pytest.mark.integration

POX_PORT = 6633  # port OpenFlow de POX dans le conteneur (voir compose.yaml)


@pytest.fixture(scope="session")
def docker_compose_file(pytestconfig: pytest.Config) -> list[str]:
    """Fichiers compose à utiliser (remplace la fixture de pytest-docker).

    Comme docker compose, on ajoute compose.override.yaml s'il existe.
    """
    root = Path(pytestconfig.rootpath)
    files = [root / "compose.yaml", root / "compose.override.yaml"]
    return [str(f) for f in files if f.exists()]


def pox_is_ready(port: int) -> bool:
    """Vrai si POX répond : il envoie un message OpenFlow HELLO à la connexion."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1) as s:
            return s.recv(8) != b""
    except OSError:
        return False


@pytest.fixture(scope="session")
def pox(docker_services: Services) -> None:
    """Pile démarrée (fixture docker_services) et POX prêt à recevoir les switchs."""
    port = docker_services.port_for("mininet", POX_PORT)
    docker_services.wait_until_responsive(
        check=lambda: pox_is_ready(port), timeout=60.0, pause=0.5
    )


@pytest.mark.usefixtures("pox")
def test_pingall(
    docker_compose_file: list[str], docker_compose_project_name: str
) -> None:
    compose = ["docker", "compose", "-p", docker_compose_project_name]
    for f in docker_compose_file:
        compose += ["-f", f]
    mininet = [
        "mn",
        "--topo=single,3",
        f"--controller=remote,ip=127.0.0.1,port={POX_PORT}",
        "--test=pingall",
    ]
    result = subprocess.run(
        [*compose, "exec", "-T", "mininet", *mininet],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert "Results: 0% dropped" in result.stdout + result.stderr
