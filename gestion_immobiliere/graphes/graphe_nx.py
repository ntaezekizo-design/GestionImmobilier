"""
Génération de graphes de connaissances style NetworkX/Matplotlib.

Produit des images PNG haute résolution avec :
  - Nœuds colorés et dimensionnés par type (Parcelle, Titre, Propriétaire…)
  - Arêtes étiquetées avec le nom de la propriété RDF
  - Légende des types de nœuds
  - Titre et sous-titre informatifs
  - Layout force-directed (spring) ou hiérarchique
"""

import io
import base64
import warnings
from collections import defaultdict
from typing import Optional

import matplotlib
matplotlib.use("Agg")          # Backend non-interactif (pas de fenêtre GUI)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx

warnings.filterwarnings("ignore")

# ── Palette de couleurs par type de nœud ─────────────────────────────────────
NODE_COLORS = {
    "Parcelle"      : "#4e79a7",   # bleu
    "TitreFoncier"  : "#f28e2b",   # orange
    "Proprietaire"  : "#e15759",   # rouge
    "PersonnePhysique": "#e15759",
    "PersonneMorale"  : "#b07aa1",
    "Commune"       : "#76b7b2",   # cyan
    "Province"      : "#59a14f",   # vert
    "MutationFonciere": "#edc948", # jaune
    "ActeNotarie"   : "#ff9da7",   # rose
    "Droit"         : "#9c755f",   # marron
    "GeoNames"      : "#bab0ac",   # gris
    "Ontologie"     : "#d37295",   # rose foncé
    "Autre"         : "#aaaaaa",
}

NODE_SIZES = {
    "Parcelle"      : 1200,
    "TitreFoncier"  : 1000,
    "Proprietaire"  : 1100,
    "PersonnePhysique": 1100,
    "PersonneMorale"  : 1100,
    "Commune"       : 900,
    "Province"      : 1300,
    "MutationFonciere": 800,
    "ActeNotarie"   : 700,
    "Droit"         : 700,
    "GeoNames"      : 600,
    "Ontologie"     : 1400,
    "Autre"         : 500,
}

# ── Propriétés à afficher comme arêtes (nom court) ───────────────────────────
PROP_LABELS = {
    "aPourTitre"           : "a_titre",
    "aPourProprietaire"    : "proprio",
    "estSitueDans"         : "situé_dans",
    "aMutation"            : "mutation",
    "vendeurMutation"      : "vendeur",
    "acheteurMutation"     : "acheteur",
    "justifiePar"          : "justifié_par",
    "aPourDroit"           : "droit",
    "lieuGeoNames"         : "geonames",
    "wasGeneratedBy"       : "généré_par",
    "wasAssociatedWith"    : "associé_à",
    "wasDerivedFrom"       : "dérivé_de",
    "subClassOf"           : "sous-classe",
    "domain"               : "domaine",
    "range"                : "codomaine",
}

# ── Propriétés à ignorer (trop verbeux) ──────────────────────────────────────
SKIP_PROPS = {
    "type", "label", "comment", "isDefinedBy", "asWKT", "hasGeometry",
    "generatedAtTime", "wasAttributedTo", "sameAs", "inScheme",
    "prefLabel", "versionInfo", "imports", "numeroParcelle",
    "superficie", "usageParcelle", "coordonneesWKT", "nomProprietaire",
    "cinProprietaire", "telephoneProprietaire", "adresseProprietaire",
    "dateNaissanceProprietaire", "nomCommune", "codeCommune",
    "numeroTitre", "dateEnregistrement", "valeurEstimee",
    "dateMutation", "prixMutation", "typeMutation", "scoreAnomalie",
    "numeroActe", "dateActe", "notaire", "typeDroit", "dateDebutDroit",
}


def _short(uri: str) -> str:
    """Extrait la partie locale d'une URI."""
    s = str(uri)
    return s.rsplit("#", 1)[-1] if "#" in s else s.rsplit("/", 1)[-1]


def _node_type(uri_str: str, g) -> str:
    """Détermine le type d'un nœud depuis le graphe RDF."""
    from rdflib.namespace import RDF
    from gestion_immobiliere.ontologie.namespaces import CADASTRE
    from rdflib import URIRef

    uri = URIRef(uri_str)
    for cls in ["Parcelle", "TitreFoncier", "PersonnePhysique",
                "PersonneMorale", "Commune", "Province",
                "MutationFonciere", "ActeNotarie", "Droit"]:
        if (uri, RDF.type, CADASTRE[cls]) in g:
            return cls
    if "geonames" in uri_str.lower() or "sws.geonames" in uri_str:
        return "GeoNames"
    if "ontologie#" in uri_str:
        return "Ontologie"
    return "Autre"


def _best_label(uri_str: str, g, max_len: int = 22) -> str:
    """Trouve le meilleur libellé pour un nœud."""
    from rdflib import URIRef
    from gestion_immobiliere.ontologie.namespaces import CADASTRE

    uri = URIRef(uri_str)
    for prop in [CADASTRE["numeroParcelle"], CADASTRE["numeroTitre"],
                 CADASTRE["nomProprietaire"], CADASTRE["nomCommune"],
                 CADASTRE["dateMutation"], CADASTRE["numeroActe"]]:
        val = next(g.objects(uri, prop), None)
        if val:
            s = str(val)
            return s[:max_len] + ("…" if len(s) > max_len else "")
    local = _short(uri_str)
    return local[:max_len]


# ═══════════════════════════════════════════════════════════════════════════════
# FONCTIONS PRINCIPALES
# ═══════════════════════════════════════════════════════════════════════════════

def graphe_complet(gc, max_nodes: int = 80,
                   figsize=(18, 11), titre: str = "Graphe complet du cadastre burundais") -> str:
    """
    Génère le graphe complet de toutes les entités ABox.
    Retourne une image PNG encodée en base64.
    """
    g   = gc.g
    G   = nx.DiGraph()

    from rdflib import URIRef, Literal
    from rdflib.namespace import RDF

    ABOX_NS = [
        "http://cadastre.ens-eze.org/parcelle/",
        "http://cadastre.ens-eze.org/titre/",
        "http://cadastre.ens-eze.org/proprietaire/",
        "http://cadastre.ens-eze.org/commune/",
        "http://cadastre.ens-eze.org/activite/",
        "http://cadastre.ens-eze.org/acte/",
    ]

    def is_abox(uri):
        return any(str(uri).startswith(ns) for ns in ABOX_NS)

    # Collecte nœuds et arêtes
    edge_labels_map = {}
    for s, p, o in g:
        if not is_abox(s):
            continue
        plbl = _short(str(p))
        if plbl in SKIP_PROPS:
            continue
        if not isinstance(o, URIRef) or not is_abox(o):
            continue

        sid = str(s)
        oid = str(o)
        G.add_node(sid)
        G.add_node(oid)
        edge_key = PROP_LABELS.get(plbl, plbl[:14])
        G.add_edge(sid, oid, label=edge_key)
        edge_labels_map[(sid, oid)] = edge_key

    # Limite le nombre de nœuds si nécessaire
    if len(G.nodes) > max_nodes:
        # Garde les nœuds les plus connectés
        top = sorted(G.degree(), key=lambda x: -x[1])[:max_nodes]
        keep = {n for n, _ in top}
        G   = G.subgraph(keep).copy()
        edge_labels_map = {k: v for k, v in edge_labels_map.items()
                           if k[0] in keep and k[1] in keep}

    return _render_graph(G, g, edge_labels_map, titre, figsize)


def graphe_propriete(gc, figsize=(16, 10)) -> str:
    """Graphe centré sur les liens propriétaires ↔ titres ↔ parcelles."""
    g = gc.g
    G = nx.DiGraph()
    from rdflib import URIRef
    from gestion_immobiliere.ontologie.namespaces import CADASTRE

    edge_labels_map = {}
    for parcelle in g.subjects(None, None):
        if "/parcelle/" not in str(parcelle):
            continue
        for titre in g.objects(parcelle, CADASTRE["aPourTitre"]):
            G.add_node(str(parcelle))
            G.add_node(str(titre))
            G.add_edge(str(parcelle), str(titre), label="a_titre")
            edge_labels_map[(str(parcelle), str(titre))] = "a_titre"

            for proprio in g.objects(titre, CADASTRE["aPourProprietaire"]):
                G.add_node(str(proprio))
                G.add_edge(str(titre), str(proprio), label="proprio")
                edge_labels_map[(str(titre), str(proprio))] = "proprio"

    return _render_graph(G, g, edge_labels_map,
                         "Réseau de propriété — Parcelles · Titres · Propriétaires",
                         figsize)


def graphe_mutations(gc, figsize=(16, 10)) -> str:
    """Graphe des mutations foncières (PROV-O)."""
    g = gc.g
    G = nx.DiGraph()
    from gestion_immobiliere.ontologie.namespaces import CADASTRE, PROV

    edge_labels_map = {}
    for mut in g.subjects(None, None):
        if "/activite/" not in str(mut):
            continue
        for vendeur in g.objects(mut, CADASTRE["vendeurMutation"]):
            G.add_node(str(mut))
            G.add_node(str(vendeur))
            G.add_edge(str(vendeur), str(mut), label="vend")
            edge_labels_map[(str(vendeur), str(mut))] = "vend"
        for acheteur in g.objects(mut, CADASTRE["acheteurMutation"]):
            G.add_node(str(mut))
            G.add_node(str(acheteur))
            G.add_edge(str(mut), str(acheteur), label="achète")
            edge_labels_map[(str(mut), str(acheteur))] = "achète"
        for titre in g.objects(mut, CADASTRE["aMutation"]):
            G.add_node(str(titre))
            G.add_edge(str(titre), str(mut), label="généré_par")
            edge_labels_map[(str(titre), str(mut))] = "généré_par"

    return _render_graph(G, g, edge_labels_map,
                         "Mutations foncières — Chaîne PROV-O",
                         figsize)


def graphe_communes(gc, figsize=(14, 9)) -> str:
    """Graphe communes → parcelles."""
    g = gc.g
    G = nx.DiGraph()
    from gestion_immobiliere.ontologie.namespaces import CADASTRE

    edge_labels_map = {}
    for parcelle in g.subjects(None, None):
        if "/parcelle/" not in str(parcelle):
            continue
        for commune in g.objects(parcelle, CADASTRE["estSitueDans"]):
            if "/commune/" not in str(commune):
                continue
            G.add_node(str(commune))
            G.add_node(str(parcelle))
            G.add_edge(str(commune), str(parcelle), label="contient")
            edge_labels_map[(str(commune), str(parcelle))] = "contient"

    return _render_graph(G, g, edge_labels_map,
                         "Organisation spatiale — Communes et Parcelles",
                         figsize)


def graphe_ontologie(gc, figsize=(16, 10)) -> str:
    """Graphe de la hiérarchie ontologique LADM (TBox)."""
    g = gc.g
    G = nx.DiGraph()
    from rdflib.namespace import RDF, RDFS, OWL
    from gestion_immobiliere.ontologie.namespaces import CADASTRE

    edge_labels_map = {}

    # Classes locales
    for cls in g.subjects(RDF.type, OWL.Class):
        if "cadastre.ens-eze.org/ontologie" not in str(cls):
            continue
        G.add_node(str(cls))
        for parent in g.objects(cls, RDFS.subClassOf):
            G.add_node(str(parent))
            G.add_edge(str(cls), str(parent), label="subClassOf")
            edge_labels_map[(str(cls), str(parent))] = "subClassOf"

    # Propriétés d'objet : domaine → codomaine
    for prop in g.subjects(RDF.type, OWL.ObjectProperty):
        if "cadastre.ens-eze.org" not in str(prop):
            continue
        domain = next(g.objects(prop, RDFS.domain), None)
        range_ = next(g.objects(prop, RDFS.range), None)
        plbl   = _short(str(prop))
        if domain and range_:
            G.add_node(str(domain))
            G.add_node(str(range_))
            G.add_edge(str(domain), str(range_),
                       label=plbl[:12])
            edge_labels_map[(str(domain), str(range_))] = plbl[:12]

    return _render_graph(G, g, edge_labels_map,
                         "Ontologie LADM — Hiérarchie des classes et propriétés",
                         figsize, layout="kamada")


def graphe_depuis_sparql(gc, sparql_query: str,
                         titre: str = "Graphe SPARQL",
                         figsize=(16, 10)) -> str:
    """
    Construit un graphe depuis les résultats d'une requête SPARQL SELECT.
    Les colonnes URI deviennent des nœuds, les colonnes Literal des étiquettes.
    """
    from rdflib import URIRef, Literal

    g      = gc.g
    result = g.query(sparql_query)
    G      = nx.DiGraph()
    edge_labels_map = {}

    var_names = [str(v) for v in result.vars]

    for row in result:
        vals = []
        for i in range(len(var_names)):
            try:
                vals.append((var_names[i], row[i]))
            except Exception:
                vals.append((var_names[i], None))

        uri_cols  = [(vn, v) for vn, v in vals
                     if v is not None and isinstance(v, URIRef)]
        lit_cols  = {vn: str(v) for vn, v in vals
                     if v is not None and isinstance(v, Literal)}

        for vn, uri in uri_cols:
            G.add_node(str(uri))

        for i in range(len(uri_cols) - 1):
            f = str(uri_cols[i][1])
            t = str(uri_cols[i + 1][1])
            lbl = lit_cols.get("type", lit_cols.get("typeDroit",
                  lit_cols.get("typeMutation", uri_cols[i][0][:10])))
            G.add_edge(f, t, label=lbl[:12])
            edge_labels_map[(f, t)] = lbl[:12]

    return _render_graph(G, g, edge_labels_map, titre, figsize)


# ═══════════════════════════════════════════════════════════════════════════════
# MOTEUR DE RENDU MATPLOTLIB
# ═══════════════════════════════════════════════════════════════════════════════

def _render_graph(G: nx.DiGraph, rdf_graph, edge_labels_map: dict,
                  titre: str, figsize: tuple,
                  layout: str = "spring") -> str:
    """
    Dessine le graphe NetworkX avec Matplotlib et retourne
    l'image encodée en base64 (PNG).
    """
    if len(G.nodes) == 0:
        return _image_vide("Aucun nœud à afficher.")

    # ── Layout ──────────────────────────────────────────────────────────────
    if layout == "kamada" and len(G.nodes) <= 60:
        try:
            pos = nx.kamada_kawai_layout(G)
        except Exception:
            pos = nx.spring_layout(G, k=2.5, iterations=80, seed=42)
    elif layout == "circular":
        pos = nx.circular_layout(G)
    elif layout == "shell":
        pos = nx.shell_layout(G)
    else:
        pos = nx.spring_layout(G,
                               k=2.8 / max(1, len(G.nodes) ** 0.4),
                               iterations=100,
                               seed=42)

    # ── Propriétés visuelles des nœuds ──────────────────────────────────────
    node_list   = list(G.nodes)
    node_colors = []
    node_sizes  = []
    node_labels = {}
    types_seen  = {}

    for n in node_list:
        ntype = _node_type(n, rdf_graph)
        col   = NODE_COLORS.get(ntype, NODE_COLORS["Autre"])
        size  = NODE_SIZES.get(ntype, 500)
        node_colors.append(col)
        node_sizes.append(size)
        node_labels[n] = _best_label(n, rdf_graph)
        if ntype not in types_seen:
            types_seen[ntype] = col

    # ── Figure ───────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=figsize, facecolor="#fafafa")
    ax.set_facecolor("#fafafa")

    # Arêtes
    nx.draw_networkx_edges(
        G, pos, ax=ax,
        edge_color="#999999",
        arrows=True,
        arrowsize=16,
        arrowstyle="-|>",
        connectionstyle="arc3,rad=0.08",
        width=0.9,
        alpha=0.65,
        min_source_margin=18,
        min_target_margin=18,
    )

    # Nœuds
    nx.draw_networkx_nodes(
        G, pos, ax=ax,
        nodelist=node_list,
        node_color=node_colors,
        node_size=node_sizes,
        alpha=0.92,
        linewidths=1.5,
        edgecolors="white",
    )

    # Étiquettes des nœuds
    nx.draw_networkx_labels(
        G, pos, ax=ax,
        labels=node_labels,
        font_size=7.5,
        font_color="#1a1a2e",
        font_weight="bold",
        font_family="DejaVu Sans",
    )

    # Étiquettes des arêtes
    if edge_labels_map and len(G.edges) <= 120:
        nx.draw_networkx_edge_labels(
            G, pos, ax=ax,
            edge_labels=edge_labels_map,
            font_size=6,
            font_color="#444444",
            font_family="DejaVu Sans",
            bbox=dict(boxstyle="round,pad=0.15",
                      fc="white", ec="none", alpha=0.65),
            label_pos=0.4,
        )

    # ── Titre ────────────────────────────────────────────────────────────────
    ax.set_title(
        titre,
        fontsize=14, fontweight="bold",
        color="#1a1a2e", pad=16,
        fontfamily="DejaVu Sans",
    )

    # Sous-titre informatif
    ax.text(
        0.5, -0.02,
        f"{len(G.nodes)} nœuds · {len(G.edges)} liens · "
        f"Graphe de Connaissances RDF/OWL — LADM ISO 19152",
        transform=ax.transAxes,
        ha="center", fontsize=8, color="#555",
    )

    # ── Légende ───────────────────────────────────────────────────────────────
    patches = [
        mpatches.Patch(color=col, label=ntype)
        for ntype, col in sorted(types_seen.items())
    ]
    ax.legend(
        handles=patches,
        loc="upper left",
        fontsize=8,
        framealpha=0.9,
        fancybox=True,
        edgecolor="#cccccc",
        title="Type de nœud",
        title_fontsize=8,
    )

    ax.axis("off")
    plt.tight_layout(pad=1.5)

    # ── Export PNG base64 ─────────────────────────────────────────────────────
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130,
                bbox_inches="tight", facecolor="#fafafa")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def _image_vide(msg: str) -> str:
    """Retourne une image vide avec un message d'erreur."""
    fig, ax = plt.subplots(figsize=(8, 4), facecolor="#fafafa")
    ax.text(0.5, 0.5, msg, ha="center", va="center",
            fontsize=12, color="#888")
    ax.axis("off")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=96, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")
