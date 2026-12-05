"""
Routes GNN Analysis — Graph Neural Network pour analyse de connaissances
Conformité W3C • ISO 19152 • GeoSPARQL • PROV-O • SHACL
"""

import json
from flask import render_template, request, jsonify
from flask_login import login_required
from gestion_immobiliere.gnn_analysis import analyze_cadastral_graph, GNNAnalyzer
from web.graphe_singleton import get_graphe

# Valeurs vides passées au template quand l'analyse échoue
_EMPTY_STATS = {
    'num_nodes': 0, 'num_edges': 0, 'num_triplets': 0,
    'density': 0.0, 'avg_clustering_coeff': 0.0,
    'diameter': -1, 'num_weakly_connected_components': 0,
}
_EMPTY_ANOMALIES = {
    'isolated_nodes': [], 'high_degree_nodes': [], 'cycles': [], 'duplicate_edges': [],
}


def register_gnn_routes(app, cache):
    """Enregistre les routes GNN"""

    # ── Helper : extraire le rdflib.Graph depuis le singleton ──────────────
    def _rdf(gc):
        """Retourne le rdflib.Graph brut (gc.g) depuis un GrapheCadastral."""
        return gc.g

    # ── Pages HTML ──────────────────────────────────────────────────────────

    @app.route("/gnn")
    def gnn_index():
        """Portail GNN"""
        return render_template("gnn/portail.html")

    @app.route("/gnn/analysis")
    @cache.cached(timeout=600)
    def gnn_analysis():
        """Analyse GNN complète du graphe de connaissances"""
        gc = get_graphe()
        try:
            analysis = analyze_cadastral_graph(_rdf(gc))
            return render_template(
                "gnn/analysis.html",
                statistics        = analysis.get('statistics', _EMPTY_STATS),
                top_central_nodes = analysis.get('centrality', {}).get('top_nodes', []),
                num_communities   = analysis.get('communities', {}).get('num_communities', 0),
                link_predictions  = analysis.get('link_predictions', []),
                type_distribution = analysis.get('node_classification', {}).get('type_distribution', {}),
                anomalies         = analysis.get('anomalies', _EMPTY_ANOMALIES),
                erreur            = None,
            )
        except Exception as e:
            return render_template(
                "gnn/analysis.html",
                statistics        = _EMPTY_STATS,
                top_central_nodes = [],
                num_communities   = 0,
                link_predictions  = [],
                type_distribution = {},
                anomalies         = _EMPTY_ANOMALIES,
                erreur            = str(e),
            )

    @app.route("/gnn/centralite")
    @cache.cached(timeout=600)
    def gnn_centralite():
        """Page centralité détaillée : PageRank, Betweenness, Closeness, Degree"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            result = analyzer.analyze_node_centrality()
            stats  = analyzer.get_graph_statistics()

            def _top(d, n=20):
                return sorted(d.items(), key=lambda x: x[1], reverse=True)[:n]

            return render_template(
                "gnn/centralite.html",
                top_pagerank    = _top(result["pagerank"]),
                top_betweenness = _top(result["betweenness"]),
                top_closeness   = _top(result["closeness"]),
                top_degree      = _top(result["degree"]),
                stats           = stats,
                erreur          = None,
            )
        except Exception as e:
            return render_template(
                "gnn/centralite.html",
                top_pagerank=[], top_betweenness=[], top_closeness=[], top_degree=[],
                stats=_EMPTY_STATS, erreur=str(e),
            )

    @app.route("/gnn/communautes")
    @cache.cached(timeout=600)
    def gnn_communautes():
        """Page communautés + anomalies"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            comm  = analyzer.detect_communities()
            anom  = analyzer.detect_anomalies()
            stats = analyzer.get_graph_statistics()
            comm_sizes = sorted(
                [(cid, len(members)) for cid, members in comm["communities"].items()],
                key=lambda x: x[1], reverse=True,
            )
            return render_template(
                "gnn/communautes.html",
                num_communities = comm["num_communities"],
                comm_sizes      = comm_sizes[:20],
                anomalies       = anom,
                stats           = stats,
                erreur          = None,
            )
        except Exception as e:
            return render_template(
                "gnn/communautes.html",
                num_communities=0, comm_sizes=[], anomalies=_EMPTY_ANOMALIES,
                stats=_EMPTY_STATS, erreur=str(e),
            )

    # ── API JSON ────────────────────────────────────────────────────────────

    @app.route("/api/gnn/centrality", methods=["POST"])
    def api_gnn_centrality():
        """API : Analyse de centralité"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            result = analyzer.analyze_node_centrality()
            return jsonify({
                "status"      : "ok",
                "top_nodes"   : result.get('top_nodes', []),
                "num_analyzed": len(result.get('pagerank', {})),
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/gnn/communities", methods=["POST"])
    def api_gnn_communities():
        """API : Détection de communautés"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            result = analyzer.detect_communities()
            return jsonify({
                "status"          : "ok",
                "num_communities" : result.get('num_communities', 0),
                "community_sizes" : {
                    str(k): len(v) for k, v in result.get('communities', {}).items()
                },
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/gnn/link-prediction", methods=["POST"])
    def api_gnn_link_prediction():
        """API : Prédiction de liens"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            predictions = analyzer.predict_links(top_k=20)
            return jsonify({
                "status"     : "ok",
                "predictions": [
                    {"source": str(s), "target": str(t), "confidence": float(score)}
                    for s, t, score in predictions
                ],
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/gnn/node-classification", methods=["POST"])
    def api_gnn_node_classification():
        """API : Classification de nœuds"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            result = analyzer.classify_nodes()
            return jsonify({
                "status"           : "ok",
                "type_distribution": result.get('type_distribution', {}),
                "num_typed_nodes"  : result.get('num_typed_nodes', 0),
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/gnn/anomalies", methods=["POST"])
    def api_gnn_anomalies():
        """API : Détection d'anomalies (fraudes cadastrales)"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            anomalies = analyzer.detect_anomalies()
            return jsonify({
                "status"            : "ok",
                "isolated_nodes"    : [str(n) for n in anomalies.get('isolated_nodes', [])],
                "high_degree_nodes" : anomalies.get('high_degree_nodes', []),
                "num_cycles"        : len(anomalies.get('cycles', [])),
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/gnn/statistics", methods=["GET"])
    def api_gnn_statistics():
        """API : Statistiques du graphe"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            stats = analyzer.get_graph_statistics()
            return jsonify({"status": "ok", "statistics": stats})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/gnn/embeddings", methods=["POST"])
    def api_gnn_embeddings():
        """API : Embeddings de nœuds (Node2Vec / spectral / fallback)"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(_rdf(gc))
        try:
            dimension  = int(request.json.get("dimension", 64)) if request.json else 64
            dimension  = max(8, min(dimension, 256))
            result     = analyzer.get_node_embeddings(dimension=dimension)
            embeddings = result.get("embeddings", {})
            sample     = dict(list(embeddings.items())[:50])
            return jsonify({
                "status"         : "ok",
                "dimension"      : result.get("dimension", dimension),
                "method"         : result.get("method", "unknown"),
                "is_fallback"    : result.get("is_fallback", True),
                "num_nodes"      : len(embeddings),
                "sample"         : sample,
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    # ── Page dédiée : Fraude IA ─────────────────────────────────────────────

    @app.route("/gnn/fraude")
    @cache.cached(timeout=300)   # 5 min — plus court car fraude critique
    def gnn_fraude():
        """Page d'analyse de fraude intégrée : DetecteurFraude + métriques GNN."""
        from gestion_immobiliere.ia.detecteur_fraude import DetecteurFraude

        gc = get_graphe()
        try:
            # 1. Détection fraude classique
            detecteur = DetecteurFraude(gc)
            alertes   = detecteur.analyser()

            # 2. Métriques GNN pour enrichir le contexte
            analyzer  = GNNAnalyzer(_rdf(gc))
            stats     = analyzer.get_graph_statistics()
            anomalies = analyzer.detect_anomalies()

            # 3. Préparer les lignes pour le tableau
            rows = [{
                "id"             : a.mutation_id.rsplit("/", 1)[-1],
                "mutation_id"    : a.mutation_id,
                "type"           : a.type_mutation,
                "date"           : a.date_mutation,
                "prix"           : a.prix_mutation,
                "valeur"         : a.valeur_estimee,
                "ratio"          : round(a.ratio_prix_valeur, 4),
                "vendeur"        : a.vendeur,
                "acheteur"       : a.acheteur,
                "titre"          : a.numero_titre,
                "score_final"    : a.score_final,
                "score_iso"      : a.score_isolation,
                "score_zscore"   : a.score_zscore,
                "score_regles"   : a.score_regles,
                "niveau"         : a.niveau,
                "raisons"        : a.raisons,
            } for a in alertes]

            # 4. KPI récapitulatifs
            nb_critique = sum(1 for a in alertes if a.niveau == "Critique")
            nb_suspect  = sum(1 for a in alertes if a.niveau == "Suspect")
            score_moyen = round(sum(a.score_final for a in alertes) / len(alertes), 3) if alertes else 0
            score_max   = round(max((a.score_final for a in alertes), default=0), 3)

            return render_template(
                "gnn/fraude.html",
                mutations    = rows,
                nb_critique  = nb_critique,
                nb_suspect   = nb_suspect,
                nb_total     = len(alertes),
                score_moyen  = score_moyen,
                score_max    = score_max,
                stats        = stats,
                anomalies    = anomalies,
                erreur       = None,
            )
        except Exception as e:
            return render_template(
                "gnn/fraude.html",
                mutations=[], nb_critique=0, nb_suspect=0, nb_total=0,
                score_moyen=0, score_max=0, stats=_EMPTY_STATS,
                anomalies=_EMPTY_ANOMALIES, erreur=str(e),
            )

    @app.route("/api/gnn/fraude", methods=["GET"])
    @login_required
    def api_gnn_fraude():
        """API : résumé JSON de l'analyse fraude (pour le dashboard et les webhooks)."""
        from gestion_immobiliere.ia.detecteur_fraude import DetecteurFraude
        from flask_login import current_user

        gc       = get_graphe()
        detecteur = DetecteurFraude(gc)
        try:
            alertes = detecteur.analyser()
            return jsonify({
                "status"         : "ok",
                "nb_total"       : len(alertes),
                "nb_critique"    : sum(1 for a in alertes if a.niveau == "Critique"),
                "nb_suspect"     : sum(1 for a in alertes if a.niveau == "Suspect"),
                "score_moyen"    : round(sum(a.score_final for a in alertes) / len(alertes), 3) if alertes else 0,
                "score_max"      : round(max((a.score_final for a in alertes), default=0), 3),
                "alertes_top5"   : [
                    {
                        "id"      : a.mutation_id.rsplit("/", 1)[-1],
                        "niveau"  : a.niveau,
                        "score"   : a.score_final,
                        "type"    : a.type_mutation,
                        "raisons" : a.raisons,
                    }
                    for a in alertes[:5]
                ],
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
