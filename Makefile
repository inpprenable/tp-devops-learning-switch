# Cibles qui ne produisent pas de fichier du même nom
.PHONY: format format-check lint types test-unit test-integration check ci ci-docker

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

# check réutilise les cibles précédentes, dans l'ordre :
# make s'arrête à la première erreur
check: format-check lint types test-unit

# La pipeline de .gitlab-ci.yml, exécutée en local dans Docker
ci:
	gitlab-ci-local

# Repli sans gitlab-ci-local : make check dans un conteneur neuf
# (environnement virtuel hors du dossier monté, pour ne pas toucher .venv)
ci-docker:
	docker run --rm -v "$(CURDIR)":/src -w /src -e UV_PROJECT_ENVIRONMENT=/tmp/venv \
	  ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie sh -c "uv sync --frozen && make check"
