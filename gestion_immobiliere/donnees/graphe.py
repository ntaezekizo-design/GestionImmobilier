"""
Gestionnaire central du graphe RDF cadastral.

Fournit une interface unifiée pour :
  - créer / charger / sauvegarder le graphe
  - binder les préfixes
  - exporter en Turtle ou JSON-LD
"""

import os
from pathlib import Path
from rdflib import ConjunctiveGraph, Graph, URIRef, Literal, BNode
from rdflib.namespace import RDF, RDFS, OWL, XSD

from ..ontologie.namespaces import NAMESPACES
from ..ontologie.schema import construire_ontologie


class GrapheCadastral:
    """
    Encapsule le graphe RDF principal du cadastre.

    Attributs
    ---------
    g : rdflib.Graph
        Graphe RDF contenant TBox (ontologie) + ABox (données).
    chemin_ttl : str
        Chemin par défaut pour la sérialisation Turtle.
    """

    def __init__(self, chemin_ttl: str = "data/cadastre.ttl"):
        self.chemin_ttl = chemin_ttl
        self.g = Graph()
        self._binder_prefixes()

    # ── Préfixes ─────────────────────────────────────────────────────────────
    def _binder_prefixes(self) -> None:
        for prefix, ns in NAMESPACES.items():
            self.g.bind(prefix, ns)

    # ── Chargement / Sauvegarde ───────────────────────────────────────────────
    def charger(self, chemin: str | None = None, format: str = "turtle") -> "GrapheCadastral":
        """Charge un fichier RDF existant dans le graphe."""
        src = chemin or self.chemin_ttl
        if not os.path.exists(src):
            raise FileNotFoundError(f"Fichier RDF introuvable : {src}")
        self.g.parse(src, format=format)
        print(f"[graphe] Chargé {len(self.g)} triplets depuis {src}")
        return self

    def sauvegarder(self, chemin: str | None = None, format: str = "turtle") -> None:
        """Sérialise le graphe vers un fichier."""
        dest = chemin or self.chemin_ttl
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        self.g.serialize(destination=dest, format=format)
        print(f"[graphe] Sauvegardé {len(self.g)} triplets -> {dest}")

    def exporter_jsonld(self, chemin: str = "data/cadastre.jsonld") -> None:
        """Exporte le graphe en JSON-LD."""
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        self.g.serialize(destination=chemin, format="json-ld", indent=2)
        print(f"[graphe] Exporté JSON-LD → {chemin}")

    # ── Statistiques ─────────────────────────────────────────────────────────
    def stats(self) -> dict:
        """Retourne des statistiques de base sur le contenu du graphe."""
        from ..ontologie.namespaces import CADASTRE
        from rdflib.namespace import RDF

        def count_class(cls):
            return sum(1 for _ in self.g.subjects(RDF.type, cls))

        # Propriétaires : instances de PersonnePhysique + PersonneMorale
        nb_proprio = (count_class(CADASTRE["PersonnePhysique"])
                      + count_class(CADASTRE["PersonneMorale"]))

        return {
            "total_triplets"   : len(self.g),
            "parcelles"        : count_class(CADASTRE["Parcelle"]),
            "titres"           : count_class(CADASTRE["TitreFoncier"]),
            "proprietaires"    : nb_proprio,
            "droits"           : count_class(CADASTRE["Droit"]),
            "actes"            : count_class(CADASTRE["ActeNotarie"]),
            "communes"         : count_class(CADASTRE["Commune"]),
            "mutations"        : count_class(CADASTRE["MutationFonciere"]),
        }

    def afficher_stats(self) -> None:
        s = self.stats()
        print("\n╔══════════════════════════════════════╗")
        print("║      STATISTIQUES DU GRAPHE RDF      ║")
        print("╠══════════════════════════════════════╣")
        for k, v in s.items():
            print(f"║  {k:<25} : {v:>7}  ║")
        print("╚══════════════════════════════════════╝\n")
