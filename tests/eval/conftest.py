"""Eval : annonce le nombre de requêtes, refuse au-delà du plafond, respecte le RPM."""

import os
import time

import pytest

from sdn_tp.limiteur import Limiteur

from .scenarios import nb_requetes

RPM = int(os.environ.get("LLM_RPM", "15"))
PLAFOND = int(os.environ.get("LLM_MAX_REQUETES_EVAL", "30"))


def pytest_collection_finish(session: pytest.Session) -> None:
    params = [getattr(getattr(i, "callspec", None), "params", {}) for i in session.items]
    noms = [p["nom"] for p in params if "nom" in p]
    total = sum(nb_requetes(n) for n in noms)
    if not total:
        return
    minutes = (total - 1) // RPM
    session.config.get_terminal_writer().line(
        f"Eval : {len(noms)} scénario(s), {total} requête(s) au LLM "
        f"(limite {RPM}/min, plafond {PLAFOND}) ; attente imposée : ~{minutes} min"
    )
    if total > PLAFOND:
        pytest.exit(f"{total} requêtes > plafond LLM_MAX_REQUETES_EVAL={PLAFOND}", returncode=2)


@pytest.fixture(scope="session")
def limiteur() -> Limiteur:
    return Limiteur(RPM)


@pytest.fixture
def attendre(limiteur: Limiteur):  # noqa: ANN201
    """Avant chaque requête : attendre qu'une place se libère dans la minute."""

    def _attendre() -> None:
        while not limiteur.prendre():
            time.sleep(limiteur.attente())

    return _attendre
