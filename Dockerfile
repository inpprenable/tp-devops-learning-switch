# Image de test d'intégration : Open vSwitch, outils réseau, uv
# (pox, switch et clients de compose.yaml)
FROM ubuntu:24.04

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      mininet openvswitch-switch iproute2 iputils-ping net-tools tcpdump ca-certificates git make \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /uvx /bin/

# Le .venv de l'hôte est monté avec le projet :
# le conteneur utilise son propre environnement
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_INSTALL_DIR=/opt/python

# Interpréteur et dépendances pré-installés (Python 3.13 + pox du fork)
WORKDIR /workspace
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-install-project

# Open vSwitch doit tourner avant de lancer Mininet
ENTRYPOINT ["sh", "-c", "service openvswitch-switch start > /dev/null && exec \"$@\"", "--"]
CMD ["bash"]
