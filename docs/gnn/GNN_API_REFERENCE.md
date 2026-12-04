# 📚 GNN API Reference — Complete Endpoint Documentation

**Version**: 1.0  
**Status**: Production-Ready  
**Last Updated**: December 2026  
**Audience**: Developers, API Consumers, Integration Teams

---

## Table of Contents

1. [API Overview](#api-overview)
2. [Authentication & Security](#authentication--security)
3. [Response Format](#response-format)
4. [Error Handling](#error-handling)
5. [Capability 1: Centrality Analysis](#capability-1-centrality-analysis)
6. [Capability 2: Community Detection](#capability-2-community-detection)
7. [Capability 3: Link Prediction](#capability-3-link-prediction)
8. [Capability 4: Node Classification](#capability-4-node-classification)
9. [Capability 5: Graph Statistics](#capability-5-graph-statistics)
10. [Capability 6: Anomaly Detection](#capability-6-anomaly-detection)
11. [Rate Limiting & Quotas](#rate-limiting--quotas)
12. [Best Practices](#best-practices)

---

## API Overview

### Base URL
```
http://127.0.0.1:5000/api/gnn
```

### Available Endpoints Summary

| Capability | Endpoint | Method | Purpose |
|-----------|----------|--------|---------|
| Centrality | `/centrality` | POST | Analyze node importance |
| Communities | `/communities` | POST | Detect clusters |
| Link Prediction | `/link-prediction` | POST | Predict missing relations |
| Node Classification | `/node-classification` | POST | Categorize nodes |
| Graph Statistics | `/statistics` | GET | Overall metrics |
| Anomalies | `/anomalies` | POST | Detect fraud/issues |

---

## Authentication & Security

### Current Implementation

**Type**: No authentication (development mode)

```python
# Development - open API
@app.route("/api/gnn/centrality", methods=["POST"])
def api_gnn_centrality():
    # No auth check
    result = analyze_node_centrality()
    return jsonify(result)
```

### Production Recommendation

```python
# Production - with authentication
from functools import wraps

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or not verify_token(token):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route("/api/gnn/centrality", methods=["POST"])
@require_auth
def api_gnn_centrality():
    ...
```

### CORS Configuration

```python
from flask_cors import CORS

CORS(app, resources={
    r"/api/gnn/*": {
        "origins": ["https://trusted-domain.com"],
        "methods": ["GET", "POST"],
        "max_age": 3600
    }
})
```

---

## Response Format

### Success Response (200 OK)

```json
{
  "status": "ok",
  "data": {
    "result_key": "result_value"
  },
  "timestamp": "2026-12-04T10:30:00Z",
  "execution_time_ms": 1250
}
```

### Error Response (4xx/5xx)

```json
{
  "status": "error",
  "error_code": "INVALID_GRAPH",
  "message": "Graph has no nodes",
  "timestamp": "2026-12-04T10:30:00Z"
}
```

### Standard Headers

```
Content-Type: application/json
X-Processing-Time: 1250ms
X-Graph-Nodes: 1500
X-Graph-Edges: 2800
Cache-Control: no-cache
```

---

## Error Handling

### Common Error Codes

| Code | HTTP | Meaning | Solution |
|------|------|---------|----------|
| `OK` | 200 | Success | Use data |
| `BAD_REQUEST` | 400 | Invalid input | Check parameters |
| `INVALID_GRAPH` | 400 | No graph loaded | Ensure RDF data exists |
| `ANALYSIS_FAILED` | 500 | Algorithm error | Check logs |
| `TIMEOUT` | 504 | Too slow | Use smaller dataset |

### Error Response Example

```bash
curl -X POST http://127.0.0.1:5000/api/gnn/centrality \
  -H "Content-Type: application/json" \
  -d '{}' \
  -w "\nStatus: %{http_code}\n"

# Output (empty graph):
{
  "status": "error",
  "error_code": "INVALID_GRAPH",
  "message": "Graph has 0 nodes. Load data first.",
  "timestamp": "2026-12-04T10:30:00Z"
}
Status: 400
```

---

## Capability 1: Centrality Analysis

### Endpoint: `/api/gnn/centrality`

**Purpose**: Analyze importance/centrality of nodes  
**Method**: POST  
**Content-Type**: application/json

### Request

```bash
curl -X POST http://127.0.0.1:5000/api/gnn/centrality \
  -H "Content-Type: application/json" \
  -d '{}' \
  -s | jq .
```

**Request Body**:
```json
{}
```

**Parameters** (all optional):
- None currently (future: filters, specific centrality types)

### Response

```json
{
  "status": "ok",
  "data": {
    "top_nodes": [
      ["parc_prime_001", 0.0523],
      ["titre_important_001", 0.0421],
      ["proprio_influential_001", 0.0389],
      ["parc_002", 0.0356],
      ["commune_central_001", 0.0298]
    ],
    "num_analyzed": 1500,
    "centrality_metrics": {
      "pagerank": {
        "parc_prime_001": 0.0523,
        "titre_important_001": 0.0421,
        "...": "..."
      },
      "betweenness": { "...": "..." },
      "closeness": { "...": "..." },
      "degree": { "...": "..." }
    }
  },
  "timestamp": "2026-12-04T10:30:00Z",
  "execution_time_ms": 850
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `top_nodes` | Array[Array[String, Float]] | Top 10 most central nodes |
| `num_analyzed` | Integer | Total nodes analyzed |
| `centrality_metrics` | Object | All 4 centrality measures |

### Python Example

```python
import requests
import json

response = requests.post(
    'http://127.0.0.1:5000/api/gnn/centrality',
    headers={'Content-Type': 'application/json'},
    json={}
)

data = response.json()
top_nodes = data['data']['top_nodes']

for node_id, score in top_nodes:
    print(f"{node_id}: {score:.4f}")

# Output:
# parc_prime_001: 0.0523
# titre_important_001: 0.0421
# proprio_influential_001: 0.0389
```

### Common Use Cases

1. **Find influential properties**
   ```
   Filter top_nodes where node_id contains 'parc'
   ```

2. **Identify key owners**
   ```
   Filter top_nodes where node_id contains 'proprio'
   ```

3. **Monitor changes over time**
   ```
   Compare top_nodes from different time periods
   ```

---

## Capability 2: Community Detection

### Endpoint: `/api/gnn/communities`

**Purpose**: Detect clusters/communities in the graph  
**Method**: POST

### Request

```bash
curl -X POST http://127.0.0.1:5000/api/gnn/communities \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Response

```json
{
  "status": "ok",
  "data": {
    "num_communities": 12,
    "community_sizes": {
      "0": 125,
      "1": 98,
      "2": 87,
      "3": 76,
      "...": "..."
    },
    "communities": {
      "0": ["parc_001", "parc_002", "titulo_001", "..."],
      "1": ["parc_003", "parc_004", "titulo_002", "..."],
      "...": ["..."]
    }
  },
  "execution_time_ms": 320
}
```

### Python Example

```python
response = requests.post(
    'http://127.0.0.1:5000/api/gnn/communities'
)

data = response.json()['data']

print(f"Found {data['num_communities']} communities")

for comm_id, nodes in data['communities'].items():
    print(f"Community {comm_id}: {len(nodes)} nodes")
    print(f"  Largest community: {max(data['community_sizes'].values())} nodes")
```

### Interpretation

- **Large community (>100 nodes)**: Geographic cluster or related owners
- **Small community (5-10 nodes)**: Tight ownership network
- **Isolated nodes (1 node)**: Independent properties

---

## Capability 3: Link Prediction

### Endpoint: `/api/gnn/link-prediction`

**Purpose**: Predict missing relationships  
**Method**: POST

### Request

```bash
curl -X POST http://127.0.0.1:5000/api/gnn/link-prediction \
  -H "Content-Type: application/json" \
  -d '{"top_k": 15}'
```

### Response

```json
{
  "status": "ok",
  "data": {
    "predictions": [
      ["parc_001", "proprio_002", 0.87],
      ["parc_002", "commune_002", 0.85],
      ["titulo_001", "proprio_001", 0.82],
      ["parc_003", "parc_004", 0.79],
      ["..."]
    ],
    "top_k": 15,
    "confidence_threshold": 0.7
  },
  "execution_time_ms": 1250
}
```

### Response Fields

| Field | Type | Meaning |
|-------|------|---------|
| `predictions` | Array[Array[String, String, Float]] | [source, target, confidence] tuples |
| `top_k` | Integer | Number of predictions returned |
| `confidence_threshold` | Float | Minimum confidence (0.0-1.0) |

### Confidence Interpretation

| Score | Confidence | Action |
|-------|-----------|--------|
| 0.90+ | Very High | Likely correct, verify manually |
| 0.80-0.89 | High | Probably correct, needs review |
| 0.70-0.79 | Medium | Possible, investigate further |
| <0.70 | Low | Unlikely, ignore |

### Python Example

```python
response = requests.post(
    'http://127.0.0.1:5000/api/gnn/link-prediction',
    json={'top_k': 20}
)

predictions = response.json()['data']['predictions']

for source, target, confidence in predictions:
    if confidence > 0.85:
        print(f"⭐ {source} → {target} ({confidence:.2%})")
    else:
        print(f"   {source} → {target} ({confidence:.2%})")
```

---

## Capability 4: Node Classification

### Endpoint: `/api/gnn/node-classification`

**Purpose**: Categorize nodes by type  
**Method**: POST

### Response

```json
{
  "status": "ok",
  "data": {
    "type_distribution": {
      "cadastre:Parcelle": 500,
      "cadastre:TitreFoncier": 450,
      "cadastre:Proprietaire": 200,
      "cadastre:Mutation": 180,
      "other": 170
    },
    "num_typed_nodes": 1500,
    "num_total_nodes": 1500,
    "coverage": 1.0
  },
  "execution_time_ms": 150
}
```

### Interpretation

- **Parcelle**: Land parcels (should be ~40-50% of nodes)
- **TitreFoncier**: Land titles (should be ~30-35%)
- **Proprietaire**: Property owners (should be ~10-15%)
- **Mutation**: Property transfers (should be ~10%)
- **Coverage**: % of typed nodes (should be close to 1.0)

### Python Example

```python
import matplotlib.pyplot as plt

response = requests.post(
    'http://127.0.0.1:5000/api/gnn/node-classification'
)

dist = response.json()['data']['type_distribution']

# Visualize
types = [k.split(':')[1] for k in dist.keys()]
counts = list(dist.values())

plt.pie(counts, labels=types, autopct='%1.1f%%')
plt.title('Node Type Distribution')
plt.show()
```

---

## Capability 5: Graph Statistics

### Endpoint: `/api/gnn/statistics`

**Purpose**: Overall graph metrics  
**Method**: GET (or POST)

### Request

```bash
curl -X GET http://127.0.0.1:5000/api/gnn/statistics
```

### Response

```json
{
  "status": "ok",
  "data": {
    "num_nodes": 1500,
    "num_edges": 2800,
    "num_triplets": 2800,
    "density": 0.00124,
    "avg_clustering_coeff": 0.456,
    "diameter": 7,
    "num_weakly_connected_components": 3
  },
  "execution_time_ms": 200
}
```

### Metric Interpretation

| Metric | Range | Good Value | Meaning |
|--------|-------|-----------|---------|
| Density | 0-1 | 0.001-0.01 | How connected graph is |
| Clustering Coeff | 0-1 | >0.3 | Local clustering tendency |
| Diameter | 1+ | 5-10 | Graph diameter (longest path) |
| Components | 1+ | 1 | Number of disconnected parts |

### Health Monitoring

```python
response = requests.get(
    'http://127.0.0.1:5000/api/gnn/statistics'
).json()['data']

# Check graph health
if response['num_weakly_connected_components'] > 1:
    print("⚠️  Graph has disconnected components")
    
if response['avg_clustering_coeff'] < 0.3:
    print("⚠️  Low clustering - check data quality")
```

---

## Capability 6: Anomaly Detection

### Endpoint: `/api/gnn/anomalies`

**Purpose**: Detect frauds, overlaps, orphaned data  
**Method**: POST

### Response

```json
{
  "status": "ok",
  "data": {
    "anomalies": [
      {
        "node": "parc_001",
        "type": "overlap",
        "score": 0.92,
        "reason": "Geometry overlaps with parc_002 by 15%"
      },
      {
        "node": "parc_orphan_001",
        "type": "orphaned",
        "score": 0.88,
        "reason": "No owner, no title attached"
      },
      {
        "node": "proprio_suspicious_001",
        "type": "fraud_signal",
        "score": 0.75,
        "reason": "10 mutations in 1 day"
      }
    ],
    "num_anomalies": 3,
    "severity_distribution": {
      "high": 1,
      "medium": 1,
      "low": 1
    }
  },
  "execution_time_ms": 650
}
```

### Anomaly Types

| Type | Score | Meaning | Action |
|------|-------|---------|--------|
| overlap | 0.8+ | Geometric overlap detected | Investigate geometry |
| orphaned | 0.7+ | Disconnected from graph | Check references |
| fraud_signal | 0.6+ | Suspicious pattern | Requires review |
| duplicate | 0.5+ | Potential duplicate | Verify data |

### Python Example

```python
response = requests.post(
    'http://127.0.0.1:5000/api/gnn/anomalies'
)

anomalies = response.json()['data']['anomalies']

# Alert on high-severity anomalies
for anom in anomalies:
    if anom['score'] > 0.85:
        print(f"🚨 {anom['type'].upper()}: {anom['node']}")
        print(f"   Reason: {anom['reason']}")
        print(f"   Score: {anom['score']:.2%}")
```

---

## Rate Limiting & Quotas

### Current Implementation

**Status**: No rate limiting (development)

```python
# Development - unlimited
@app.route("/api/gnn/centrality", methods=["POST"])
def api_gnn_centrality():
    return jsonify(result)
```

### Production Recommendation

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@app.route("/api/gnn/centrality", methods=["POST"])
@limiter.limit("10 per minute")
def api_gnn_centrality():
    return jsonify(result)
```

### Recommended Limits

| Endpoint | Per Minute | Per Hour | Per Day |
|----------|-----------|----------|---------|
| /centrality | 10 | 60 | 500 |
| /communities | 10 | 60 | 500 |
| /link-prediction | 5 | 30 | 200 |
| /anomalies | 5 | 30 | 200 |

---

## Best Practices

### 1. Error Handling

```python
import requests

try:
    response = requests.post(
        'http://127.0.0.1:5000/api/gnn/centrality',
        timeout=10
    )
    response.raise_for_status()
    
    data = response.json()
    if data['status'] != 'ok':
        print(f"API Error: {data['message']}")
        return None
        
    return data['data']
    
except requests.exceptions.Timeout:
    print("Request timeout - analysis too large")
except requests.exceptions.ConnectionError:
    print("Connection failed - server down?")
except Exception as e:
    print(f"Unexpected error: {e}")
```

### 2. Caching Results

```python
import hashlib
import json

def cached_analysis(analysis_type, cache_dir='/tmp/gnn_cache'):
    cache_key = hashlib.md5(
        f"{analysis_type}_{datetime.now().isoformat()[:10]}".encode()
    ).hexdigest()
    cache_file = f"{cache_dir}/{cache_key}.json"
    
    # Check cache
    if os.path.exists(cache_file):
        with open(cache_file) as f:
            return json.load(f)
    
    # Call API
    response = requests.post(
        f'http://127.0.0.1:5000/api/gnn/{analysis_type}'
    )
    result = response.json()
    
    # Store in cache
    with open(cache_file, 'w') as f:
        json.dump(result, f)
    
    return result
```

### 3. Batch Processing

```python
def batch_analysis(node_ids, analysis_type='centrality'):
    """Process multiple nodes efficiently"""
    
    results = []
    for batch in chunks(node_ids, 100):
        response = requests.post(
            f'http://127.0.0.1:5000/api/gnn/{analysis_type}',
            json={'nodes': batch}
        )
        results.extend(response.json()['data'])
    
    return results

def chunks(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i:i + n]
```

### 4. Monitoring

```python
import logging

logger = logging.getLogger('gnn_api')

def monitored_request(endpoint, **kwargs):
    """Log all API requests"""
    start = time.time()
    
    try:
        response = requests.post(
            f'http://127.0.0.1:5000/api/gnn/{endpoint}',
            **kwargs
        )
        duration = time.time() - start
        
        logger.info(
            f"GNN API: {endpoint} completed in {duration:.2f}s"
        )
        return response.json()
        
    except Exception as e:
        logger.error(f"GNN API: {endpoint} failed: {e}")
        raise
```

---

## Summary

### Quick Reference

```
POST   /api/gnn/centrality          → Find important nodes
POST   /api/gnn/communities         → Detect clusters
POST   /api/gnn/link-prediction     → Predict relations
POST   /api/gnn/node-classification → Categorize nodes
GET    /api/gnn/statistics          → Overall metrics
POST   /api/gnn/anomalies           → Find issues
```

### Common Workflows

**1. System Health Check**
```python
stats = requests.get('/api/gnn/statistics').json()
anomalies = requests.post('/api/gnn/anomalies').json()
```

**2. Find Key Players**
```python
centrality = requests.post('/api/gnn/centrality').json()
top_nodes = centrality['data']['top_nodes']
```

**3. Detect Issues**
```python
anomalies = requests.post('/api/gnn/anomalies').json()
high_severity = [a for a in anomalies['data']['anomalies'] 
                 if a['score'] > 0.85]
```

---

**Next Document**: User Guide (25 pages)
