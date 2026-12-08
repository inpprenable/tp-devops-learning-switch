import pytest

from sdn_tp.limiteur import Limiteur

pytestmark = pytest.mark.unit


class Horloge:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_refuse_au_dela_de_la_limite() -> None:
    lim = Limiteur(2, Horloge())
    assert [lim.prendre() for _ in range(3)] == [True, True, False]


def test_fenetre_glissante() -> None:
    h = Horloge()
    lim = Limiteur(2, h)
    lim.prendre()
    h.t = 30
    lim.prendre()
    assert lim.attente() == 30  # le premier appel sort de la fenêtre à t = 60
    h.t = 60
    assert lim.prendre()
    assert not lim.prendre()
