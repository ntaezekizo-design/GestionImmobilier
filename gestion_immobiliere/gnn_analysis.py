"""
GNN Analysis Module — Graph Neural Network pour analyse de graphes de connaissances
Conformité : W3C, ISO 19152, GeoSPARQL, PROV-O, SHACL
"""

import numpy as np
from typing import Dict, List, Tuple, Any
import networkx as nx
from rdflib import Graph

try:
    import torch
    import torch_geometric
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

class GNNAnalyzer:
    """Analyseur GNN pour graphes RDF/OWL"""
    
    def __init__(self, graph: Graph):
        """
        Initialise l'analyseur GNN
        
        Args:
            graph: Graphe RDF (rdflib.Graph)
        """
        self.rdf_graph = graph
        self.nx_graph = self._rdf_to_networkx()
        self.torch_available = HAS_TORCH
        
    def _rdf_to_networkx(self) -> nx.Graph:
        """Convertit le graphe RDF en graphe NetworkX"""
        g = nx.DiGraph()
        
        for s, p, o in self.rdf_graph:
            s_str = str(s)
            o_str = str(o)
            p_str = str(p)
            
            g.add_node(s_str, type='subject')
            g.add_node(o_str, type='object')
            g.add_edge(s_str, o_str, relation=p_str)
        
        return g
    
    # ═══ CENTRALITY ANALYSIS ═══
    def analyze_node_centrality(self) -> Dict[str, Any]:
        """
        Analyse la centralité des nœuds
        
        Returns:
            Dict avec différentes métriques de centralité
        """
        betweenness = nx.betweenness_centrality(self.nx_graph)
        closeness = nx.closeness_centrality(self.nx_graph)
        degree = nx.degree_centrality(self.nx_graph)
        
        # PageRank (utile pour les graphes fonciers : importance des propriétés)
        # weight=None → toutes les arêtes valent 1 (relation contient des URIs, pas des floats)
        pagerank = nx.pagerank(self.nx_graph, weight=None)
        
        return {
            'betweenness': betweenness,
            'closeness': closeness,
            'degree': degree,
            'pagerank': pagerank,
            'top_nodes': sorted(pagerank.items(), key=lambda x: x[1], reverse=True)[:10]
        }
    
    # ═══ COMMUNITY DETECTION ═══
    def detect_communities(self) -> Dict[str, Any]:
        """
        Détecte les communautés dans le graphe
        
        Returns:
            Dict avec les communautés détectées
        """
        # Convertir en graphe non-orienté pour Louvain
        undirected = self.nx_graph.to_undirected()
        
        try:
            import community as community_louvain
            communities = community_louvain.best_partition(undirected)
        except ImportError:
            # Fallback : détection simple par composantes connexes
            communities = {}
            for idx, component in enumerate(nx.connected_components(undirected)):
                for node in component:
                    communities[node] = idx
        
        # Organiser par communauté
        comm_dict = {}
        for node, comm_id in communities.items():
            if comm_id not in comm_dict:
                comm_dict[comm_id] = []
            comm_dict[comm_id].append(node)
        
        return {
            'communities': comm_dict,
            'num_communities': len(comm_dict),
            'node_communities': communities
        }
    
    # ═══ LINK PREDICTION ═══
    def predict_links(self, top_k: int = 10) -> List[Tuple[str, str, float]]:
        """
        Prédit les liens manquants (prédiction de propriétés ou relations)
        
        Args:
            top_k: Nombre de prédictions à retourner
            
        Returns:
            Liste de tuples (source, cible, score)
        """
        from itertools import combinations
        
        predictions = []
        nodes = list(self.nx_graph.nodes())
        
        # Calculer la similarité Jaccard pour toutes les paires
        for u, v in combinations(nodes, 2):
            if not self.nx_graph.has_edge(u, v) and not self.nx_graph.has_edge(v, u):
                # Similarité Jaccard basée sur les voisins
                u_neighbors = set(self.nx_graph.neighbors(u))
                v_neighbors = set(self.nx_graph.neighbors(v))
                
                intersection = len(u_neighbors & v_neighbors)
                union = len(u_neighbors | v_neighbors)
                
                if union > 0:
                    similarity = intersection / union
                    predictions.append((u, v, similarity))
        
        # Trier par score descendant
        predictions.sort(key=lambda x: x[2], reverse=True)
        return predictions[:top_k]
    
    # ═══ NODE CLASSIFICATION ═══
    def classify_nodes(self) -> Dict[str, Any]:
        """
        Classifie les nœuds par type (W3C RDF types)
        
        Returns:
            Dict avec classification des nœuds
        """
        from rdflib.namespace import RDF
        
        classification = {}
        
        for node in self.rdf_graph.subjects():
            types = list(self.rdf_graph.objects(node, RDF.type))
            classification[str(node)] = [str(t) for t in types]
        
        # Résumer par type
        type_counts = {}
        for node_types in classification.values():
            for t in node_types:
                type_counts[t] = type_counts.get(t, 0) + 1
        
        return {
            'node_classification': classification,
            'type_distribution': type_counts,
            'num_typed_nodes': len([v for v in classification.values() if v])
        }
    
    # ═══ GRAPH STATISTICS ═══
    def get_graph_statistics(self) -> Dict[str, Any]:
        """
        Retourne les statistiques globales du graphe
        
        Returns:
            Dict avec les statistiques du graphe
        """
        return {
            'num_nodes': self.nx_graph.number_of_nodes(),
            'num_edges': self.nx_graph.number_of_edges(),
            'num_triplets': len(self.rdf_graph),
            'density': nx.density(self.nx_graph),
            'avg_clustering_coeff': nx.average_clustering(self.nx_graph.to_undirected()) 
                                   if self.nx_graph.number_of_nodes() > 0 else 0,
            'diameter': nx.diameter(self.nx_graph.to_undirected().copy()) 
                       if nx.is_connected(self.nx_graph.to_undirected()) else -1,
            'num_weakly_connected_components': nx.number_weakly_connected_components(self.nx_graph),
        }
    
    # ═══ ANOMALY DETECTION (Fraude / Chevauchements) ═══
    def detect_anomalies(self) -> Dict[str, Any]:
        """
        Détecte les anomalies dans le graphe (applicable aux fraudes cadastrales)
        
        Returns:
            Dict avec anomalies détectées
        """
        anomalies = {
            'duplicate_edges': [],
            'isolated_nodes': [],
            'high_degree_nodes': [],
            'cycles': []
        }
        
        # Nœuds isolés
        anomalies['isolated_nodes'] = list(nx.isolates(self.nx_graph))
        
        # Nœuds à haut degré (potentiellement suspects)
        degrees = dict(self.nx_graph.degree())
        avg_degree = np.mean(list(degrees.values())) if degrees else 0
        std_degree = np.std(list(degrees.values())) if degrees else 0
        
        for node, degree in degrees.items():
            if degree > avg_degree + 2 * std_degree:
                anomalies['high_degree_nodes'].append({
                    'node': str(node),
                    'degree': degree,
                    'z_score': (degree - avg_degree) / (std_degree or 1)
                })
        
        # Détection de cycles (chevauchements de propriété)
        try:
            cycles = list(nx.simple_cycles(self.nx_graph))
            anomalies['cycles'] = [list(map(str, cycle)) for cycle in cycles[:20]]
        except:
            pass
        
        return anomalies
    
    # ═══ EMBEDDING / REPRÉSENTATION ═══
    def get_node_embeddings(self, dimension: int = 128) -> Dict[str, List[float]]:
        """
        Génère des embeddings de nœuds (DeepWalk-like)
        
        Args:
            dimension: Dimension de l'embedding
            
        Returns:
            Dict avec embeddings des nœuds
        """
        try:
            from node2vec import Node2Vec
            
            node2vec = Node2Vec(self.nx_graph, dimensions=dimension, walk_length=30, num_walks=200)
            model = node2vec.fit(window=10, min_count=1)
            
            embeddings = {}
            for node in self.nx_graph.nodes():
                embeddings[str(node)] = model.wv[str(node)].tolist()
            
            return embeddings
        except ImportError:
            # Fallback : embeddings simples basés sur les voisins
            embeddings = {}
            for node in self.nx_graph.nodes():
                neighbors = list(self.nx_graph.neighbors(node))
                # Simple one-hot-like encoding
                embedding = np.zeros(dimension)
                for i, neighbor in enumerate(neighbors[:dimension]):
                    embedding[i] = hash(str(neighbor)) % 100 / 100.0
                embeddings[str(node)] = embedding.tolist()
            
            return embeddings


def analyze_cadastral_graph(graph: Graph) -> Dict[str, Any]:
    """
    Analyseur complet pour graphe cadastral
    
    Args:
        graph: Graphe RDF du cadastre
        
    Returns:
        Dict avec toutes les analyses
    """
    analyzer = GNNAnalyzer(graph)
    
    return {
        'statistics': analyzer.get_graph_statistics(),
        'centrality': analyzer.analyze_node_centrality(),
        'communities': analyzer.detect_communities(),
        'link_predictions': analyzer.predict_links(top_k=15),
        'node_classification': analyzer.classify_nodes(),
        'anomalies': analyzer.detect_anomalies(),
        'embeddings': analyzer.get_node_embeddings(dimension=64)
    }
