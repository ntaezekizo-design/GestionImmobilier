"""
Routes GNN Analysis — Graph Neural Network pour analyse de connaissances
Conformité W3C • ISO 19152 • GeoSPARQL • PROV-O • SHACL
"""

import json
from flask import render_template, request, jsonify
from gestion_immobiliere.gnn_analysis import analyze_cadastral_graph, GNNAnalyzer
from web.graphe_singleton import get_graphe


def register_gnn_routes(app, cache):
    """Enregistre les routes GNN"""
    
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
            analysis = analyze_cadastral_graph(gc)
            return render_template(
                "gnn/analysis.html",
                statistics=analysis.get('statistics', {}),
                top_central_nodes=analysis.get('centrality', {}).get('top_nodes', []),
                num_communities=analysis.get('communities', {}).get('num_communities', 0),
                link_predictions=analysis.get('link_predictions', []),
                type_distribution=analysis.get('node_classification', {}).get('type_distribution', {}),
                anomalies=analysis.get('anomalies', {}),
                erreur=None
            )
        except Exception as e:
            return render_template(
                "gnn/analysis.html",
                erreur=str(e)
            )
    
    @app.route("/api/gnn/centrality", methods=["POST"])
    def api_gnn_centrality():
        """API : Analyse de centralité"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        
        try:
            result = analyzer.analyze_node_centrality()
            return jsonify({
                "status": "ok",
                "top_nodes": result.get('top_nodes', []),
                "num_analyzed": len(result.get('pagerank', {}))
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route("/api/gnn/communities", methods=["POST"])
    def api_gnn_communities():
        """API : Détection de communautés"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        
        try:
            result = analyzer.detect_communities()
            return jsonify({
                "status": "ok",
                "num_communities": result.get('num_communities', 0),
                "community_sizes": {
                    str(k): len(v) for k, v in result.get('communities', {}).items()
                }
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route("/api/gnn/link-prediction", methods=["POST"])
    def api_gnn_link_prediction():
        """API : Prédiction de liens"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        
        try:
            predictions = analyzer.predict_links(top_k=20)
            return jsonify({
                "status": "ok",
                "predictions": [
                    {
                        "source": str(s),
                        "target": str(t),
                        "confidence": float(score)
                    }
                    for s, t, score in predictions
                ]
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route("/api/gnn/node-classification", methods=["POST"])
    def api_gnn_node_classification():
        """API : Classification de nœuds"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        
        try:
            result = analyzer.classify_nodes()
            return jsonify({
                "status": "ok",
                "type_distribution": result.get('type_distribution', {}),
                "num_typed_nodes": result.get('num_typed_nodes', 0)
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route("/api/gnn/anomalies", methods=["POST"])
    def api_gnn_anomalies():
        """API : Détection d'anomalies (fraudes cadastrales)"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        
        try:
            anomalies = analyzer.detect_anomalies()
            return jsonify({
                "status": "ok",
                "isolated_nodes": [str(n) for n in anomalies.get('isolated_nodes', [])],
                "high_degree_nodes": anomalies.get('high_degree_nodes', []),
                "num_cycles": len(anomalies.get('cycles', []))
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route("/api/gnn/statistics", methods=["GET"])
    def api_gnn_statistics():
        """API : Statistiques du graphe"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        
        try:
            stats = analyzer.get_graph_statistics()
            return jsonify({
                "status": "ok",
                "statistics": stats
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    # ── Pages détaillées ────────────────────────────────────────────────────

    @app.route("/gnn/centralite")
    @cache.cached(timeout=600)
    def gnn_centralite():
        """Page centralité détaillée : PageRank, Betweenness, Closeness, Degree"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        try:
            result  = analyzer.analyze_node_centrality()
            stats   = analyzer.get_graph_statistics()
            # Préparer top-20 pour chaque métrique
            def _top(d, n=20):
                return sorted(d.items(), key=lambda x: x[1], reverse=True)[:n]

            return render_template(
                "gnn/centralite.html",
                top_pagerank   = _top(result["pagerank"]),
                top_betweenness= _top(result["betweenness"]),
                top_closeness  = _top(result["closeness"]),
                top_degree     = _top(result["degree"]),
                stats          = stats,
                erreur         = None,
            )
        except Exception as e:
            return render_template("gnn/centralite.html", erreur=str(e))

    @app.route("/gnn/communautes")
    @cache.cached(timeout=600)
    def gnn_communautes():
        """Page communautés + anomalies"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        try:
            comm     = analyzer.detect_communities()
            anom     = analyzer.detect_anomalies()
            stats    = analyzer.get_graph_statistics()
            # Tailles des communautés triées décroissantes
            comm_sizes = sorted(
                [(cid, len(members)) for cid, members in comm["communities"].items()],
                key=lambda x: x[1], reverse=True
            )
            return render_template(
                "gnn/communautes.html",
                num_communities  = comm["num_communities"],
                comm_sizes       = comm_sizes[:20],
                anomalies        = anom,
                stats            = stats,
                erreur           = None,
            )
        except Exception as e:
            return render_template("gnn/communautes.html", erreur=str(e))

    @app.route("/api/gnn/embeddings", methods=["POST"])
    def api_gnn_embeddings():
        """API : Embeddings de nœuds (Node2Vec / fallback hash)"""
        gc = get_graphe()
        analyzer = GNNAnalyzer(gc)
        try:
            dimension = int(request.json.get("dimension", 64)) if request.json else 64
            dimension = max(8, min(dimension, 256))   # borne 8–256
            embeddings = analyzer.get_node_embeddings(dimension=dimension)
            # Renvoyer un échantillon (max 50 nœuds pour éviter réponse trop lourde)
            sample = dict(list(embeddings.items())[:50])
            return jsonify({
                "status"     : "ok",
                "dimension"  : dimension,
                "num_nodes"  : len(embeddings),
                "sample"     : sample,
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
