# 🧠 GNN — Graph Neural Networks Documentation

## Vue d'ensemble

Les **Graph Neural Networks (GNN)** appliquent l'apprentissage profond aux graphes pour :
- Analyser les structures complexes
- Détecter les anomalies (fraudes cadastrales)
- Prédire les liens manquants
- Classifier les entités
- Générer des embeddings (représentations vectorielles)

## Architecture

```
Graphe RDF (Cadastre)
        ↓
    GNNAnalyzer
        ↓
  ┌─────┴─────┬──────────┬────────────┬─────────────┐
  ↓           ↓          ↓            ↓             ↓
Centralité  Communautés LinkPred   Classification  Anomalies
(PageRank)  (Louvain)   (Jaccard)   (RDF Types)   (Z-score)
  ↓           ↓          ↓            ↓             ↓
  ● Top K  ● Clusters  ● Liens    ● Distribution  ● Suspects
  ● Degree ● Sizes     ● Scores   ● Counts        ● Isolés
  ● Betw.  ● Members   ● Pairs    ● Stats         ● Cycles
```

## 1. Analyse de Centralité

### PageRank
**Concept** : Importance d'un nœud basée sur les liens entrants

**Application cadastrale** :
- Parcelles emblématiques
- Propriétaires influents
- Points de convergence des mutations

**Exemple** :
```python
analyzer = GNNAnalyzer(rdf_graph)
centrality = analyzer.analyze_node_centrality()
top_10 = centrality['pagerank']  # Nœuds les plus importants
```

### Betweenness
**Concept** : Nombre de chemins courts passant par un nœud

**Application** :
- Intermédiaires dans les chaînes de propriété
- Points de passage obligatoires

### Closeness
**Concept** : Distance moyenne aux autres nœuds

**Application** :
- Accessibilité d'une parcelle dans le réseau

---

## 2. Détection de Communautés

### Algorithme Louvain
**Concept** : Partitionne le graphe en communautés denses

**Application cadastrale** :
- Voisinages geographiques
- Groupes de propriétés liées
- Clusters économiques

**Exemple** :
```python
communities = analyzer.detect_communities()
print(f"Nombre de communautés: {communities['num_communities']}")
for comm_id, nodes in communities['communities'].items():
    print(f"Communauté {comm_id}: {len(nodes)} nœuds")
```

---

## 3. Prédiction de Liens

### Similarité Jaccard
**Concept** : Mesure le chevauchement entre voisinages

**Formule** :
```
J(A, B) = |A ∩ B| / |A ∪ B|
```

**Application cadastrale** :
- Découvrir les liens manquants
- Identifier les propriétaires probables
- Repérer les mutations manquantes

**Exemple** :
```python
predictions = analyzer.predict_links(top_k=15)
# [(parcelle1, parcelle2, 0.85), ...]
# Score élevé → relation probable
```

**Interprétation** :
- Score 0.9+ : Relation quasi certaine
- Score 0.7-0.9 : À vérifier
- Score < 0.5 : Peu probable

---

## 4. Classification de Nœuds

### RDF Type Classification
**Concept** : Classe chaque nœud selon son rdf:type

**Types LADM** :
- `cadastre:Parcelle` → LA_SpatialUnit
- `cadastre:TitreFoncier` → LA_BAUnit
- `cadastre:Propriétaire` → LA_Party
- `cadastre:Mutation` → prov:Activity
- `cadastre:Droit` → LA_RRR

**Exemple** :
```python
classification = analyzer.classify_nodes()
type_dist = classification['type_distribution']
# {'cadastre:Parcelle': 2500, 'cadastre:TitreFoncier': 1200, ...}
```

---

## 5. Détection d'Anomalies

### Types d'anomalies

#### A. Nœuds Isolés
**Définition** : Pas de connexions (in/out)

**Risque cadastral** :
- Parcelles orphelines
- Données corrompues
- Entrées mal saisies

**Exemple** :
```python
anomalies = analyzer.detect_anomalies()
isolated = anomalies['isolated_nodes']  # ['parcelle_123', ...]
```

#### B. Nœuds Suspects (High Degree)
**Concept** : Z-score > 2σ (écart type)

**Risque cadastral** :
- Propriétaire de 100+ parcelles (peut être normal)
- Mutations anormales (fraude possible)
- Propriétés techniquement impossibles

**Calcul** :
```
z_score = (degree - mean_degree) / std_degree
Suspect si z_score > 2
```

**Exemple** :
```python
high_degree = anomalies['high_degree_nodes']
# [
#   {'node': 'proprio_999', 'degree': 500, 'z_score': 3.5},
#   ...
# ]
```

#### C. Cycles (Chevauchements)
**Concept** : Boucles dans le graphe orienté

**Risque cadastral** :
- Chevauchements de propriété
- Mutations circulaires
- Fraudes (parcelle 1→2→3→1)

**Exemple** :
```python
cycles = anomalies['cycles']
# [['parcelle_1', 'parcelle_2', 'parcelle_1'], ...]
```

---

## 6. Node Embeddings

### Node2Vec
**Concept** : Génère des représentations vectorielles par random walks

**Dimension** : 64D (configurable)

**Application** :
- Clustering non supervisé
- Similitude sémantique entre nœuds
- Input pour deep learning

**Exemple** :
```python
embeddings = analyzer.get_node_embeddings(dimension=64)
# {'parcelle_1': [0.123, -0.456, ...], ...}

# Distance cosinale entre deux nœuds
from scipy.spatial.distance import cosine
dist = cosine(embeddings['parcelle_1'], embeddings['parcelle_2'])
```

---

## 7. Statistiques Globales

```python
stats = analyzer.get_graph_statistics()
# {
#   'num_nodes': 2500,
#   'num_edges': 5000,
#   'num_triplets': 15000,
#   'density': 0.0008,
#   'avg_clustering_coeff': 0.15,
#   'diameter': 12,
#   'num_weakly_connected_components': 3
# }
```

| Métrique | Signification |
|----------|---------------|
| **Density** | Proportion d'arêtes vs max possible (0-1) |
| **Clustering Coeff** | Degré de "triangulation" du graphe |
| **Diameter** | Chemin le plus long entre 2 nœuds |
| **Composantes** | Nombre de sous-graphes déconnectés |

---

## 8. Routes API

### POST /api/gnn/centrality
```json
Request: {}
Response: {
  "status": "ok",
  "top_nodes": [
    ["parcelle_1", 0.045],
    ["titre_foncier_2", 0.042],
    ...
  ],
  "num_analyzed": 2500
}
```

### POST /api/gnn/communities
```json
Response: {
  "status": "ok",
  "num_communities": 8,
  "community_sizes": {
    "0": 450,
    "1": 380,
    ...
  }
}
```

### POST /api/gnn/link-prediction
```json
Response: {
  "status": "ok",
  "predictions": [
    {
      "source": "parcelle_1",
      "target": "parcelle_2",
      "confidence": 0.87
    },
    ...
  ]
}
```

### POST /api/gnn/anomalies
```json
Response: {
  "status": "ok",
  "isolated_nodes": ["orphan_1", "orphan_2"],
  "high_degree_nodes": [
    {
      "node": "suspect_123",
      "degree": 450,
      "z_score": 3.2
    }
  ],
  "num_cycles": 5
}
```

### GET /api/gnn/statistics
```json
Response: {
  "status": "ok",
  "statistics": {
    "num_nodes": 2500,
    "num_edges": 5000,
    "density": 0.0008,
    ...
  }
}
```

---

## 9. Cas d'Usage Cadastraux

### Fraude Foncière
```python
anomalies = analyzer.detect_anomalies()

# Détecte :
# - Propriétaires suspects (haut degré)
# - Transactions circulaires (cycles)
# - Parcelles orphelines (isolées)
```

### Voisinage Cadastral
```python
communities = analyzer.detect_communities()

# Identifie les quartiers/secteurs
# Groupe les parcelles par proximité relationnelle
```

### Complétude des Données
```python
predictions = analyzer.predict_links()

# Découvre les mutations manquantes
# Repère les relations à vérifier
```

### Réseau de Propriété
```python
centrality = analyzer.analyze_node_centrality()

# Identifie les propriétaires clés
# Analyse les intermédiaires
```

---

## 10. Installation & Dépendances

### Optionnel (recommandé)
```bash
pip install networkx scipy scikit-learn node2vec community-louvain

# Pour PyTorch avancé (futur)
pip install torch torch-geometric
```

### Fallback
L'application fonctionne sans dépendances optionnelles :
- Louvain → Connected components
- Node2Vec → Embeddings simples

---

## 11. Performance

| Opération | Temps (1000 nœuds) | Temps (10000 nœuds) |
|-----------|-------------------|-------------------|
| Centralité | ~100ms | ~1s |
| Communautés | ~50ms | ~500ms |
| Link Prediction | ~200ms | ~20s |
| Embeddings | ~500ms | ~50s |
| Anomalies | ~150ms | ~2s |

**Conseils** :
- Cache résultats (Flask @cache)
- Limiter top_k pour prédictions
- Faire l'analyse hors-heures

---

## 12. Limitations & Futur

### Limitations actuelles
- Pas de deep learning (PyTorch)
- Embeddings basiques
- Link Prediction simple (Jaccard)

### À venir
- [ ] GCN (Graph Convolutional Networks)
- [ ] GraphSAGE (inductive learning)
- [ ] Attention mechanisms
- [ ] Dashboard temps réel
- [ ] Alertes fraude automatiques

---

**Version** : 1.0  
**Auteur** : ENS EZE — Burundi 2026  
**Licence** : MIT (Libre utilisation)
