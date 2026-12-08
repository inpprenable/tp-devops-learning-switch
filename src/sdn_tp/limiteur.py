"""Limiteur de requêtes par minute (fenêtre glissante), sans dépendance."""

import time
from collections import deque
from collections.abc import Callable


class Limiteur:
    """Autorise au plus `rpm` requêtes sur toute fenêtre de 60 secondes."""

    def __init__(self, rpm: int, horloge: Callable[[], float] = time.monotonic) -> None:
        """Crée un limiteur ; l'horloge est remplaçable pour les tests."""
        self.rpm = rpm
        self.horloge = horloge
        self.instants: deque[float] = deque()

    def _purge(self) -> float:
        maintenant = self.horloge()
        while self.instants and maintenant - self.instants[0] >= 60:
            self.instants.popleft()
        return maintenant

    def prendre(self) -> bool:
        """Réserve une requête si la limite le permet ; renvoie False sinon."""
        maintenant = self._purge()
        if len(self.instants) >= self.rpm:
            return False
        self.instants.append(maintenant)
        return True

    def attente(self) -> float:
        """Secondes à attendre avant qu'une requête soit de nouveau possible."""
        maintenant = self._purge()
        if len(self.instants) < self.rpm:
            return 0.0
        return 60 - (maintenant - self.instants[0])
