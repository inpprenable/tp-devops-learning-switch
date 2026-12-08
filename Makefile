# Cibles qui ne produisent pas de fichier du même nom
.PHONY: eval mininet mininet-stop ping format format-check lint types test-unit test-integration check ci ci-docker

format:
	uv run ruff format

format-check:
	uv run ruff format --check

lint:
	uv run ruff check

types:
	uv run ty check

test-unit:
	uv run pytest -m unit

test-integration:
	uv run pytest -m integration

# Consomme du quota du fournisseur LLM : jamais dans check ni en CI
eval:
	uv run --env-file .env pytest -m eval -v

# check réutilise les cibles précédentes, dans l'ordre :
# make s'arrête à la première erreur
check: format-check lint types test-unit

# La pipeline de .gitlab-ci.yml, exécutée en local dans Docker
ci:
	gitlab-ci-local

# Repli sans gitlab-ci-local : make check dans un conteneur neuf
# (environnement hors du dossier monté, fichiers créés à votre nom)
ci-docker:
	docker run --rm --user "$$(id -u):$$(id -g)" -v "$(CURDIR)":/src -w /src \
	  -e UV_PROJECT_ENVIRONMENT=/tmp/venv -e UV_CACHE_DIR=/tmp/uv-cache \
	  ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie sh -c "uv sync --frozen && make check"

# Réseau Mininet (3 hôtes, 1 switch) relié au POX qui tourne sur la VM.
# Image construite au TP 2 (docker compose build).
mininet:
	docker run -d --rm --name tp3-mn --privileged -v /lib/modules:/lib/modules:ro \
	  tp-devops-mininet sh -c "sleep infinity | mn --topo single,3 --mac \
	  --switch ovsk,protocols=OpenFlow10 --controller remote,ip=172.17.0.1,port=6633"

mininet-stop:
	docker stop tp3-mn

# make ping SRC=h1 DST=10.0.0.2 : ping depuis un hôte Mininet
ping:
	docker exec tp3-mn sh -c 'mnexec -a $$(pgrep -f "mininet:$(SRC)$$") ping -c 4 -W 10 $(DST)'
