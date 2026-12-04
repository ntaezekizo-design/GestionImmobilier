"""
Singleton du graphe RDF partagé par toutes les routes Flask.
Le graphe est chargé une seule fois au démarrage.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from gestion_immobiliere.donnees.graphe     import GrapheCadastral
from gestion_immobiliere.donnees.population import peupler_graphe
from gestion_immobiliere.donnees.geonames   import enrichir_geonames

CHEMIN_TTL = "data/cadastre.ttl"
_gc: GrapheCadastral | None = None


def get_graphe() -> GrapheCadastral:
    """Retourne le graphe RDF (chargé ou initialisé si absent)."""
    global _gc
    if _gc is not None:
        return _gc
    _gc = GrapheCadastral(chemin_ttl=CHEMIN_TTL)
    if Path(CHEMIN_TTL).exists():
        _gc.charger()
    else:
        peupler_graphe(_gc)
        enrichir_geonames(_gc)
        _gc.sauvegarder()
    return _gc


def recharger_graphe() -> GrapheCadastral:
    """Force le rechargement du graphe depuis le fichier TTL."""
    global _gc
    _gc = None
    return get_graphe()
