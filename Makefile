# Cibles qui ne produisent pas de fichier du même nom
.PHONY: format format-check lint types test-unit test-integration check ci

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
