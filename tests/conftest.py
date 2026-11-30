"""Configuration commune des tests.

POX ne crée son objet `core` qu'au démarrage du contrôleur. Hors de POX,
`from pox.core import core` donne None : on l'initialise avant que les tests
n'importent un composant.
"""

import pox.core

if pox.core.core is None:
    pox.core.initialize(threaded_selecthub=False, handle_signals=False)
