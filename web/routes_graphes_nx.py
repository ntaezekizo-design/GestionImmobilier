"""
Routes Flask pour les graphes NetworkX/Matplotlib style académique.
Génère des images PNG base64 directement dans le navigateur.
"""

import json
from flask import render_template, request, jsonify, Response

from .graphe_singleton import get_graphe
from gestion_immobiliere.graphes.graphe_nx import (
    graphe_complet,
    graphe_propriete,
    graphe_mutations,
    graphe_communes,
    graphe_ontologie,
    graphe_depuis_sparql,
)
from gestion_immobiliere.sparql.queries import PREFIXES


GRAPHES_DISPONIBLES = {
    "complet": {
        "titre"  : "Graphe complet du cadastre burundais",
        "desc"   : "Toutes les entités ABox et leurs relations : parcelles, titres, propriétaires, communes, mutations, actes.",
        "icone"  : "bi-diagram-3-fill",
        "couleur": "primary",
        "fn"     : graphe_complet,
    },
    "propriete": {
        "titre"  : "Réseau de propriété",
        "desc"   : "Liens Parcelle → Titre foncier → Propriétaire.",
        "icone"  : "bi-share-fill",
        "couleur": "success",
        "fn"     : graphe_propriete,
    },
    "mutations": {
        "titre"  : "Mutations foncières — PROV-O",
        "desc"   : "Chaîne de provenance : vendeur → mutation → acheteur → titre.",
        "icone"  : "bi-arrow-left-right",
        "couleur": "warning",
        "fn"     : graphe_mutations,
    },
    "communes": {
        "titre"  : "Organisation spatiale",
        "desc"   : "Communes et leurs parcelles cadastrales.",
        "icone"  : "bi-geo-alt-fill",
        "couleur": "info",
        "fn"     : graphe_communes,
    },
    "ontologie": {
        "titre"  : "Ontologie LADM — TBox",
        "desc"   : "Hiérarchie des classes OWL et propriétés d'objet du modèle LADM.",
        "icone"  : "bi-diagram-2",
        "couleur": "danger",
        "fn"     : graphe_ontologie,
    },
}

EXEMPLES_SPARQL = {
    "titres_proprios": {
        "titre" : "Titres et propriétaires",
        "sparql": PREFIXES + """
SELECT ?titre ?proprio ?nomProprio WHERE {
    ?titre  cadastre:aPourProprietaire ?proprio .
    ?proprio cadastre:nomProprietaire  ?nomProprio .
}"""
    },
    "parcelles_communes": {
        "titre" : "Parcelles par commune",
        "sparql": PREFIXES + """
SELECT ?parcelle ?commune WHERE {
    ?parcelle cadastre:estSitueDans ?commune .
}"""
    },
    "mutations_acteurs": {
        "titre" : "Mutations et acteurs",
        "sparql": PREFIXES + """
SELECT ?mutation ?vendeur ?acheteur WHERE {
    ?mutation cadastre:vendeurMutation  ?vendeur ;
              cadastre:acheteurMutation ?acheteur .
}"""
    },
    "prov_chaine": {
        "titre" : "Chaîne PROV-O complète",
        "sparql": PREFIXES + """
SELECT ?titre ?mutation ?acheteur WHERE {
    ?titre prov:wasGeneratedBy     ?mutation .
    ?mutation prov:wasAssociatedWith ?acheteur .
}"""
    },
    "droits_actes": {
        "titre" : "Droits et actes notariés",
        "sparql": PREFIXES + """
SELECT ?titre ?droit ?acte WHERE {
    ?titre cadastre:aPourDroit  ?droit .
    ?droit cadastre:justifiePar ?acte .
}"""
    },
}


def register_graphes_nx_routes(app, cache):

    # ── Portail ────────────────────────────────────────────────────────────
    @app.route("/graphes/nx")
    def graphes_nx():
        return render_template(
            "graphes/nx_portail.html",
            graphes=GRAPHES_DISPONIBLES,
            exemples=EXEMPLES_SPARQL,
        )

    # ── Graphe prédéfini ───────────────────────────────────────────────────
    @app.route("/graphes/nx/<nom>")
    def graphe_nx_view(nom):
        if nom not in GRAPHES_DISPONIBLES:
            return render_template(
                "graphes/nx_portail.html",
                graphes=GRAPHES_DISPONIBLES,
                exemples=EXEMPLES_SPARQL,
                erreur=f"Graphe inconnu : {nom}",
            )
        gc   = get_graphe()
        meta = GRAPHES_DISPONIBLES[nom]
        try:
            img_b64 = meta["fn"](gc)
        except Exception as e:
            img_b64 = None
            erreur  = str(e)
        else:
            erreur = None

        return render_template(
            "graphes/nx_vue.html",
            nom    = nom,
            meta   = meta,
            img    = img_b64,
            erreur = erreur,
            graphes= GRAPHES_DISPONIBLES,
        )

    # ── API : génère un graphe prédéfini en PNG (téléchargement) ──────────
    @app.route("/api/graphes/nx/<nom>/png")
    def graphe_nx_png(nom):
        if nom not in GRAPHES_DISPONIBLES:
            return jsonify({"error": "Graphe inconnu"}), 404
        gc = get_graphe()
        import base64
        try:
            img_b64 = GRAPHES_DISPONIBLES[nom]["fn"](gc)
            img_bytes = base64.b64decode(img_b64)
            return Response(
                img_bytes,
                mimetype="image/png",
                headers={"Content-Disposition":
                         f'attachment; filename="graphe_{nom}.png"'},
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ── Graphe SPARQL personnalisé ─────────────────────────────────────────
    @app.route("/graphes/nx/sparql", methods=["GET", "POST"])
    def graphe_nx_sparql():
        gc         = get_graphe()
        img_b64    = None
        erreur     = None
        query_txt  = ""
        titre_res  = ""
        exemple_sel = request.args.get("exemple", "titres_proprios")

        if request.method == "POST":
            query_txt = request.form.get("sparql", "").strip()
            titre_res = request.form.get("titre_graphe", "Graphe SPARQL")
        else:
            if exemple_sel in EXEMPLES_SPARQL:
                query_txt = EXEMPLES_SPARQL[exemple_sel]["sparql"].strip()
                titre_res = EXEMPLES_SPARQL[exemple_sel]["titre"]

        if query_txt:
            try:
                img_b64 = graphe_depuis_sparql(gc, query_txt, titre=titre_res)
            except Exception as e:
                erreur = str(e)

        return render_template(
            "graphes/nx_sparql.html",
            graphes     = GRAPHES_DISPONIBLES,
            exemples    = EXEMPLES_SPARQL,
            exemple_sel = exemple_sel,
            query_txt   = query_txt,
            titre_res   = titre_res,
            img         = img_b64,
            erreur      = erreur,
        )
