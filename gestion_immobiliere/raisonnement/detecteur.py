"""
Détection géométrique de chevauchements entre parcelles cadastrales.

Approche hybride
────────────────
1. SPARQL : récupère toutes les paires de parcelles dans la même commune
   avec leurs géométries WKT (depuis le graphe RDF).

2. Shapely : calcule l'intersection géométrique réelle entre chaque paire.
   Critères de chevauchement :
     - intersection non vide ET surface > seuil (défaut 1 m²)
     - rapport superficie_intersection / min(s1,s2) > tolérance (défaut 0.1 %)

3. Inférence RDF : les chevauchements détectés sont réinjectés dans le graphe
   comme triplets GeoSPARQL (geo:sfOverlaps) + triplets LADM de conflit
   (cadastre:aChevauchementAvec, cadastre:superficieChevauchemenet).

4. Rapport : tableau console + export CSV + carte Folium (si disponible).
"""

from __future__ import annotations

import csv
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Tuple

try:
    from shapely import wkt as shapely_wkt
    from shapely.geometry import Polygon, MultiPolygon
    # Shapely 2.x a renommé WKTReadingError → ShapelyError
    try:
        from shapely.errors import ShapelyError as WKTReadingError
    except ImportError:
        from shapely.errors import WKTReadingError   # fallback Shapely 1.x
    _SHAPELY = True
except ImportError:
    _SHAPELY = False

try:
    import folium
    _FOLIUM = True
except ImportError:
    _FOLIUM = False

try:
    from rich.console import Console
    from rich.table   import Table
    from rich.panel   import Panel
    _RICH = True
except ImportError:
    _RICH = False

from rdflib import Graph, URIRef, Literal
from rdflib.namespace import RDF, XSD

from ..donnees.graphe import GrapheCadastral
from ..ontologie.namespaces import CADASTRE, GEO, PARCELLE, NAMESPACES


@dataclass
class Chevauchement:
    """Représente un chevauchement géométrique entre deux parcelles."""
    uri_p1       : str
    uri_p2       : str
    num_p1       : str
    num_p2       : str
    commune      : str
    nom_commune  : str
    superficie_p1: float
    superficie_p2: float
    superficie_intersection: float          # m²
    pourcentage_p1: float                   # % de P1 recouvert
    pourcentage_p2: float                   # % de P2 recouvert
    wkt_intersection: str = ""
    gravite      : str = "Faible"           # Faible / Modéré / Critique


class DetecteurChevauchements:
    """
    Détecte les chevauchements géométriques entre parcelles cadastrales.

    Usage
    ─────
    >>> det = DetecteurChevauchements(gc)
    >>> chevauchements = det.detecter()
    >>> det.afficher(chevauchements)
    >>> det.injecter_dans_graphe(chevauchements)
    >>> det.exporter_csv(chevauchements, "rapports/chevauchements.csv")
    """

    SEUIL_SURFACE_M2  = 1.0      # intersection < 1 m² ignorée (bruit)
    SEUIL_POURCENTAGE = 0.001    # < 0,1 % de la plus petite parcelle → ignoré
    # Degrés → m² (approximation latitude ~6°N, 1° ≈ 111 km)
    DEG2_TO_M2 = 111_000 ** 2

    def __init__(self, gc: GrapheCadastral):
        self.gc = gc
        self.g  = gc.g
        if _RICH:
            self.console = Console()

    # ── Détection principale ──────────────────────────────────────────────────

    def detecter(
        self,
        seuil_m2: float | None = None,
        seuil_pct: float | None = None,
    ) -> List[Chevauchement]:
        """
        Exécute la détection complète.

        Paramètres
        ----------
        seuil_m2 : float, optional
            Surface minimale d'intersection en m² (défaut : 1.0).
        seuil_pct : float, optional
            Pourcentage minimal d'intersection (défaut : 0.001).

        Retourne
        --------
        list[Chevauchement] : liste triée par gravité décroissante.
        """
        if not _SHAPELY:
            print("[raisonnement] ⚠ Shapely non installé – pip install shapely")
            return []

        seuil_m2  = seuil_m2  or self.SEUIL_SURFACE_M2
        seuil_pct = seuil_pct or self.SEUIL_POURCENTAGE

        # 1. Récupère les paires depuis SPARQL
        paires = self._extraire_paires_sparql()
        print(f"[raisonnement] {len(paires)} paires à tester dans {self._nb_communes(paires)} communes.")

        # 2. Test géométrique Shapely
        resultats: List[Chevauchement] = []
        for paire in paires:
            chev = self._tester_chevauchement(paire, seuil_m2, seuil_pct)
            if chev:
                resultats.append(chev)

        # 3. Tri par gravité décroissante
        ordre = {"Critique": 0, "Modéré": 1, "Faible": 2}
        resultats.sort(key=lambda c: (ordre.get(c.gravite, 3),
                                      -c.superficie_intersection))

        print(f"[raisonnement] {len(resultats)} chevauchement(s) détecté(s).")
        return resultats

    # ── Extraction SPARQL ─────────────────────────────────────────────────────

    def _extraire_paires_sparql(self) -> list[dict]:
        from ..sparql.requetes import MoteurSPARQL
        moteur = MoteurSPARQL(self.gc)
        return moteur.paires_parcelles_meme_commune()

    def _nb_communes(self, paires: list[dict]) -> int:
        return len({p.get("commune", "") for p in paires})

    # ── Analyse géométrique Shapely ───────────────────────────────────────────

    def _tester_chevauchement(
        self,
        paire: dict,
        seuil_m2: float,
        seuil_pct: float,
    ) -> Chevauchement | None:
        wkt1 = paire.get("wkt1", "")
        wkt2 = paire.get("wkt2", "")
        if not wkt1 or not wkt2:
            return None

        try:
            geom1 = shapely_wkt.loads(wkt1)
            geom2 = shapely_wkt.loads(wkt2)
        except (WKTReadingError, Exception):
            return None

        if not geom1.is_valid:
            geom1 = geom1.buffer(0)
        if not geom2.is_valid:
            geom2 = geom2.buffer(0)

        if not geom1.intersects(geom2):
            return None

        try:
            intersection = geom1.intersection(geom2)
        except Exception:
            return None

        if intersection.is_empty:
            return None

        # Surface en m² (conversion degrés → m²)
        surf_inter_deg2 = intersection.area
        surf_inter_m2   = surf_inter_deg2 * self.DEG2_TO_M2
        surf1_m2        = geom1.area * self.DEG2_TO_M2
        surf2_m2        = geom2.area * self.DEG2_TO_M2
        min_surf        = min(surf1_m2, surf2_m2)

        if surf_inter_m2 < seuil_m2:
            return None
        pct = surf_inter_m2 / min_surf if min_surf > 0 else 0
        if pct < seuil_pct:
            return None

        # Gravité
        pct_p1 = surf_inter_m2 / surf1_m2 if surf1_m2 > 0 else 0
        pct_p2 = surf_inter_m2 / surf2_m2 if surf2_m2 > 0 else 0
        max_pct = max(pct_p1, pct_p2)
        if max_pct >= 0.5:
            gravite = "Critique"
        elif max_pct >= 0.1:
            gravite = "Modéré"
        else:
            gravite = "Faible"

        try:
            wkt_inter = intersection.wkt
        except Exception:
            wkt_inter = ""

        return Chevauchement(
            uri_p1        = paire.get("p1", ""),
            uri_p2        = paire.get("p2", ""),
            num_p1        = paire.get("num1", ""),
            num_p2        = paire.get("num2", ""),
            commune       = paire.get("commune", ""),
            nom_commune   = paire.get("nomCommune", ""),
            superficie_p1 = round(surf1_m2, 2),
            superficie_p2 = round(surf2_m2, 2),
            superficie_intersection = round(surf_inter_m2, 2),
            pourcentage_p1= round(pct_p1 * 100, 2),
            pourcentage_p2= round(pct_p2 * 100, 2),
            wkt_intersection= wkt_inter,
            gravite       = gravite,
        )

    # ── Inférence RDF ─────────────────────────────────────────────────────────

    def injecter_dans_graphe(self, chevauchements: List[Chevauchement]) -> int:
        """
        Réinjecte les chevauchements détectés dans le graphe RDF.

        Triplets ajoutés par chevauchement :
          p1 geo:sfOverlaps p2
          p1 cadastre:aChevauchementAvec p2
          _:chev cadastre:superficieChevauchement  <surface m²>
          _:chev cadastre:graviteChevauchement     <gravité>
          _:chev cadastre:pourcentageChevauchementP1 <pct>
          _:chev cadastre:pourcentageChevauchementP2 <pct>
        """
        from rdflib import BNode
        g = self.g
        n = 0

        # Propriétés dynamiques (non déclarées dans l'ontologie – extension locale)
        P_CHEV     = CADASTRE["aChevauchementAvec"]
        P_SURF     = CADASTRE["superficieChevauchement"]
        P_GRAV     = CADASTRE["graviteChevauchement"]
        P_PCT1     = CADASTRE["pourcentageChevauchementP1"]
        P_PCT2     = CADASTRE["pourcentageChevauchementP2"]
        P_WKT_CHEV = CADASTRE["wktChevauchement"]

        for c in chevauchements:
            u1 = URIRef(c.uri_p1) if c.uri_p1.startswith("http") else PARCELLE[c.uri_p1]
            u2 = URIRef(c.uri_p2) if c.uri_p2.startswith("http") else PARCELLE[c.uri_p2]

            # GeoSPARQL sfOverlaps (symétrique)
            g.add((u1, GEO["sfOverlaps"], u2))
            g.add((u2, GEO["sfOverlaps"], u1))

            # Nœud de chevauchement (blank node)
            bnode = BNode()
            g.add((bnode, RDF.type,  CADASTRE["Chevauchement"]))
            g.add((u1, P_CHEV, bnode))
            g.add((bnode, CADASTRE["concerneParcelle"], u1))
            g.add((bnode, CADASTRE["concerneParcelle"], u2))
            g.add((bnode, P_SURF, Literal(str(c.superficie_intersection), datatype=XSD.decimal)))
            g.add((bnode, P_GRAV, Literal(c.gravite)))
            g.add((bnode, P_PCT1, Literal(str(c.pourcentage_p1), datatype=XSD.decimal)))
            g.add((bnode, P_PCT2, Literal(str(c.pourcentage_p2), datatype=XSD.decimal)))
            if c.wkt_intersection:
                g.add((bnode, P_WKT_CHEV,
                       Literal(c.wkt_intersection, datatype=GEO["wktLiteral"])))
            n += 1

        print(f"[raisonnement] {n} chevauchement(s) injecté(s) dans le graphe RDF.")
        return n

    # ── Affichage ─────────────────────────────────────────────────────────────

    def afficher(self, chevauchements: List[Chevauchement]) -> None:
        if not chevauchements:
            msg = "Aucun chevauchement géométrique détecté."
            if _RICH:
                self.console.print(f"[green]✅ {msg}[/green]")
            else:
                print(msg)
            return

        if _RICH:
            self._afficher_rich(chevauchements)
        else:
            self._afficher_texte(chevauchements)

    def _afficher_rich(self, chevauchements: List[Chevauchement]) -> None:
        c = self.console
        nb_crit = sum(1 for x in chevauchements if x.gravite == "Critique")
        nb_mod  = sum(1 for x in chevauchements if x.gravite == "Modéré")
        nb_faib = sum(1 for x in chevauchements if x.gravite == "Faible")

        c.print(Panel(
            f"[bold red]{len(chevauchements)} chevauchement(s) detecte(s)[/bold red]\n"
            f"  Critique : {nb_crit}   Modere : {nb_mod}   Faible : {nb_faib}",
            title="[bold]Raisonnement Geometrique - Chevauchements[/bold]",
            border_style="red" if nb_crit else "yellow",
        ))

        table = Table(show_header=True, header_style="bold red", border_style="dim")
        table.add_column("Gravité",   style="bold", width=9)
        table.add_column("Parcelle 1", width=16)
        table.add_column("Parcelle 2", width=16)
        table.add_column("Commune",    width=14)
        table.add_column("Surf. P1 m²", justify="right", width=12)
        table.add_column("Surf. P2 m²", justify="right", width=12)
        table.add_column("Intersect. m²", justify="right", width=14)
        table.add_column("% P1",   justify="right", width=7)
        table.add_column("% P2",   justify="right", width=7)

        couleurs = {"Critique": "red", "Modéré": "yellow", "Faible": "white"}
        for x in chevauchements:
            coul = couleurs.get(x.gravite, "white")
            table.add_row(
                f"[{coul}]{x.gravite}[/{coul}]",
                x.num_p1, x.num_p2, x.nom_commune,
                f"{x.superficie_p1:,.0f}",
                f"{x.superficie_p2:,.0f}",
                f"{x.superficie_intersection:,.2f}",
                f"{x.pourcentage_p1:.1f}%",
                f"{x.pourcentage_p2:.1f}%",
            )
        c.print(table)

    def _afficher_texte(self, chevauchements: List[Chevauchement]) -> None:
        print(f"\n=== {len(chevauchements)} chevauchement(s) détecté(s) ===")
        for i, x in enumerate(chevauchements, 1):
            print(f"[{i}] {x.gravite:9} | {x.num_p1} ↔ {x.num_p2} | "
                  f"Commune: {x.nom_commune} | "
                  f"Intersection: {x.superficie_intersection:.2f} m² "
                  f"({x.pourcentage_p1:.1f}% / {x.pourcentage_p2:.1f}%)")

    # ── Export CSV ────────────────────────────────────────────────────────────

    def exporter_csv(
        self,
        chevauchements: List[Chevauchement],
        chemin: str = "rapports/chevauchements.csv",
    ) -> None:
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        champs = [
            "gravite", "num_p1", "num_p2", "nom_commune",
            "superficie_p1", "superficie_p2", "superficie_intersection",
            "pourcentage_p1", "pourcentage_p2",
        ]
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=champs, delimiter=";",
                                    extrasaction="ignore")
            writer.writeheader()
            for c in chevauchements:
                writer.writerow({
                    "gravite"               : c.gravite,
                    "num_p1"                : c.num_p1,
                    "num_p2"                : c.num_p2,
                    "nom_commune"           : c.nom_commune,
                    "superficie_p1"         : c.superficie_p1,
                    "superficie_p2"         : c.superficie_p2,
                    "superficie_intersection": c.superficie_intersection,
                    "pourcentage_p1"        : c.pourcentage_p1,
                    "pourcentage_p2"        : c.pourcentage_p2,
                })
        print(f"[raisonnement] Exporté → {chemin} ({len(chevauchements)} lignes)")

    # ── Carte Folium ──────────────────────────────────────────────────────────

    def generer_carte(
        self,
        chevauchements: List[Chevauchement],
        chemin: str = "rapports/carte_chevauchements.html",
        toutes_parcelles: bool = True,
    ) -> None:
        """
        Génère une carte Folium HTML avec :
          - toutes les parcelles (polygones verts)
          - les chevauchements surlignés en rouge/orange/jaune selon gravité
        """
        if not _FOLIUM:
            print("[raisonnement] ⚠ folium non installé – pip install folium")
            return
        if not _SHAPELY:
            print("[raisonnement] ⚠ Shapely requis pour la carte.")
            return

        Path(chemin).parent.mkdir(parents=True, exist_ok=True)

        # Centre de la carte sur Abidjan par défaut
        carte = folium.Map(location=[5.36, -4.01], zoom_start=10,
                           tiles="OpenStreetMap")

        # Couleurs par gravité
        couleurs_grav = {"Critique": "#e74c3c", "Modéré": "#e67e22", "Faible": "#f1c40f"}

        # Toutes les parcelles du graphe
        if toutes_parcelles:
            query = """
                PREFIX cadastre: <http://cadastre.ens-eze.org/ontologie#>
                PREFIX geo:      <http://www.opengis.net/ont/geosparql#>
                SELECT ?num ?wkt ?commune
                WHERE {
                    ?p cadastre:numeroParcelle ?num ;
                       geo:hasGeometry ?geom ;
                       cadastre:estSitueDans ?c .
                    ?geom geo:asWKT ?wkt .
                    ?c cadastre:nomCommune ?commune .
                }
            """
            for row in self.g.query(query):
                num, wkt_str, commune = str(row[0]), str(row[1]), str(row[2])
                try:
                    geom = shapely_wkt.loads(wkt_str)
                    coords = [[y, x] for x, y in geom.exterior.coords]
                    folium.Polygon(
                        locations=coords,
                        color="#27ae60", weight=1.5, fill=True,
                        fill_color="#2ecc71", fill_opacity=0.25,
                        tooltip=f"{num} ({commune})",
                    ).add_to(carte)
                except Exception:
                    pass

        # Chevauchements
        for c in chevauchements:
            if not c.wkt_intersection:
                continue
            try:
                geom = shapely_wkt.loads(c.wkt_intersection)
                if hasattr(geom, "exterior"):
                    coords = [[y, x] for x, y in geom.exterior.coords]
                else:
                    coords = [[y, x] for x, y in geom.convex_hull.exterior.coords]
                couleur = couleurs_grav.get(c.gravite, "#e74c3c")
                popup_txt = (
                    f"<b>{c.gravite}</b><br>"
                    f"{c.num_p1} ↔ {c.num_p2}<br>"
                    f"Intersection : {c.superficie_intersection:.2f} m²<br>"
                    f"P1 : {c.pourcentage_p1:.1f}%  P2 : {c.pourcentage_p2:.1f}%"
                )
                folium.Polygon(
                    locations=coords,
                    color=couleur, weight=2.5, fill=True,
                    fill_color=couleur, fill_opacity=0.5,
                    popup=folium.Popup(popup_txt, max_width=250),
                    tooltip=f"⚠ {c.gravite}: {c.num_p1}↔{c.num_p2}",
                ).add_to(carte)
            except Exception:
                pass

        carte.save(chemin)
        print(f"[raisonnement] Carte générée → {chemin}")
