# 🗺️ SIG Cadastral Burundi — Système de Gestion Foncière et Cadastrale

**Version** : 1.1 | **Status** : ✅ Production | **Dernière mise à jour** : Décembre 2026  
**Nouvelles v1.1**: 🌍 Multi-langue (FR/RN/EN) ✅ | 📥 Exports (PDF/Excel/GeoJSON/Shapefile/KML) ✅ | 🧠 GNN Documentation ✅ | 📚 Architecture + API Guides (35 pages) ✅

---

## 📋 Table des Matières

1. [Vue d'Ensemble](#vue-densemble)
2. [Graphes de Connaissances & Web Sémantique](#graphes-de-connaissances--web-sémantique)
3. [Fonctionnalités Principales](#fonctionnalités-principales)
4. [Architecture Technique](#architecture-technique)
5. [Installation & Lancement](#installation--lancement)
6. [Guide d'Utilisation](#guide-dutilisation)
7. [Conformité aux Normes](#conformité-aux-normes)
8. [Support & Documentation](#support--documentation)

---

## 🎯 Vue d'Ensemble

Le **SIG Cadastral Burundi** est une application web de **gestion immobilière et cadastrale** basée sur :
- **Graphes de connaissances RDF/OWL**
- **Web sémantique W3C**
- **Norme ISO 19152 (LADM)**
- **Graph Neural Networks (GNN)**
- **Support multi-langue** (Français, Kirundi, Anglais)
- **Exports multi-formats** (PDF, Excel, GeoJSON, Shapefile, KML)

L'application permet de :
✅ Gérer parcelles, titres fonciers, propriétaires en 3 langues  
✅ Analyser les relations foncières (6 capacités GNN)  
✅ Détecter les fraudes cadastrales (IA/GNN)  
✅ Générer des rapports (PDF, Excel, GeoJSON, Shapefile, KML)  
✅ Visualiser les graphes de connaissances  
✅ Consulter documentation GNN complète (35+ pages)  

---

## 🧠 Graphes de Connaissances & Web Sémantique

### 1. **Ontologie LADM (ISO 19152)**

L'application implémente **complètement** la norme ISO 19152 :

```turtle
# Hiérarchie des classes
cadastre:Parcelle a owl:Class ;
  rdfs:subClassOf ladm:LA_SpatialUnit ;
  rdfs:label "Unité spatiale cadastrale"@fr .

cadastre:TitreFoncier a owl:Class ;
  rdfs:subClassOf ladm:LA_BAUnit ;
  rdfs:label "Titre de propriété"@fr .

cadastre:Propriétaire a owl:Class ;
  rdfs:subClassOf ladm:LA_Party ;
  rdfs:label "Partie intéressée"@fr .

cadastre:Droit a owl:Class ;
  rdfs:subClassOf ladm:LA_RRR ;
  rdfs:label "Droit, restriction ou responsabilité"@fr .

cadastre:Mutation a owl:Class ;
  rdfs:subClassOf prov:Activity ;
  rdfs:label "Acte de mutation foncière"@fr .
```

### 2. **Relations Sémantiques (Object Properties)**

```turtle
# Propriétés d'objet
cadastre:aPourTitre a owl:ObjectProperty ;
  rdfs:domain cadastre:Parcelle ;
  rdfs:range cadastre:TitreFoncier ;
  rdfs:label "a pour titre foncier"@fr .

cadastre:aPourProprietaire a owl:ObjectProperty ;
  rdfs:domain cadastre:TitreFoncier ;
  rdfs:range cadastre:Propriétaire ;
  rdfs:label "a pour propriétaire"@fr .

cadastre:aPourDroit a owl:ObjectProperty ;
  rdfs:domain cadastre:TitreFoncier ;
  rdfs:range cadastre:Droit ;
  rdfs:label "a pour droit"@fr .

# Provenance (PROV-O)
prov:wasGeneratedBy a owl:ObjectProperty ;
  rdfs:domain ladm:LA_BAUnit ;
  rdfs:range prov:Activity ;
  rdfs:label "a été généré par"@fr .

prov:wasAssociatedWith a owl:ObjectProperty ;
  rdfs:domain prov:Activity ;
  rdfs:range cadastre:Propriétaire ;
  rdfs:label "était associé à"@fr .
```

### 3. **Requêtes SPARQL (Exploitation des Graphes)**

#### **Requête 1 : Toutes les parcelles d'un propriétaire**
```sparql
PREFIX cadastre: <http://cadastre.burundi.rdf/>
PREFIX ladm: <http://www.opengis.net/ont/ladm/>

SELECT ?parcelle ?commune ?surface
WHERE {
  ?titre cadastre:aPourProprietaire ?proprio ;
         cadastre:aPourParcelle ?parcelle .
  ?parcelle cadastre:estSitueDans ?commune ;
            cadastre:superficie ?surface .
  FILTER (?proprio = <http://propriétaire_123>)
}
ORDER BY ?parcelle
```

#### **Requête 2 : Chaîne de mutation (Provenance)**
```sparql
PREFIX cadastre: <http://cadastre.burundi.rdf/>
PREFIX prov: <http://www.w3.org/ns/prov#>

SELECT ?titre ?mutation ?date ?acheteur ?vendeur
WHERE {
  ?titre prov:wasGeneratedBy ?mutation ;
         cadastre:aPourProprietaire ?acheteur .
  ?mutation prov:startedAtTime ?date ;
            prov:wasAssociatedWith ?vendeur ;
            cadastre:lieuMutation ?commune .
  FILTER (?commune = "Bujumbura")
}
ORDER BY DESC(?date)
```

#### **Requête 3 : Détection de chevauchements (GeoSPARQL)**
```sparql
PREFIX cadastre: <http://cadastre.burundi.rdf/>
PREFIX geo: <http://www.opengis.net/ont/sf#>
PREFIX geof: <http://www.opengis.net/ont/function/geof#>

SELECT ?parcelle1 ?parcelle2 ?intersection
WHERE {
  ?parcelle1 a cadastre:Parcelle ;
             geo:hasGeometry ?geom1 .
  ?parcelle2 a cadastre:Parcelle ;
             geo:hasGeometry ?geom2 .
  FILTER (geof:sfIntersects(?geom1, ?geom2) && ?parcelle1 < ?parcelle2)
  BIND (geof:intersection(?geom1, ?geom2) AS ?intersection)
}
```

#### **Requête 4 : Analyse de réseau (Communautés de propriété)**
```sparql
PREFIX cadastre: <http://cadastre.burundi.rdf/>

SELECT ?proprio1 ?proprio2 (COUNT(?titre) AS ?titres_communs)
WHERE {
  ?titre1 cadastre:aPourProprietaire ?proprio1 .
  ?titre2 cadastre:aPourProprietaire ?proprio2 .
  ?titre3 cadastre:aPourProprietaire ?proprio1 .
  ?titre3 cadastre:aPourProprietaire ?proprio2 .
  FILTER (?proprio1 < ?proprio2)
}
GROUP BY ?proprio1 ?proprio2
HAVING (COUNT(?titre) > 2)
ORDER BY DESC(COUNT(?titre))
```

### 4. **Validation SHACL**

```turtle
# Forme SHACL pour valider les parcelles
cadastre:ParcelleShape a sh:NodeShape ;
  sh:targetClass cadastre:Parcelle ;
  sh:property [
    sh:path cadastre:estSitueDans ;
    sh:minCount 1 ;
    sh:maxCount 1 ;
    sh:message "Chaque parcelle doit être dans exactement une commune"@fr
  ] ;
  sh:property [
    sh:path cadastre:superficie ;
    sh:datatype xsd:decimal ;
    sh:minInclusive 0 ;
    sh:message "La superficie doit être positive"@fr
  ] ;
  sh:property [
    sh:path cadastre:aPourTitre ;
    sh:minCount 0 ;
    sh:message "Une parcelle peut avoir 0 ou plusieurs titres"@fr
  ] .

# Validation de chevauchements
cadastre:ChevaucementShape a sh:NodeShape ;
  sh:targetClass cadastre:Parcelle ;
  sh:sparql [
    sh:message "Chevauchement détecté avec {$parcelle2}"@fr ;
    sh:prefixes [ sh:declare [ sh:prefix "geo" ;
                              sh:namespace "http://www.opengis.net/ont/sf#"^^xsd:anyURI ] ] ;
    sh:select """
      SELECT $this ?parcelle2
      WHERE {
        $this geo:hasGeometry ?geom1 .
        ?parcelle2 geo:hasGeometry ?geom2 .
        FILTER (geof:sfIntersects(?geom1, ?geom2) && $this < ?parcelle2)
      }
    """ ;
  ] .
```

### 5. **Données RDF en Format Turtle**

```turtle
@prefix cadastre: <http://cadastre.burundi.rdf/> .
@prefix ladm: <http://www.opengis.net/ont/ladm/> .
@prefix geo: <http://www.opengis.net/ont/sf#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

# Exemple : Parcelle cadastrale
cadastre:parcelle_001 a cadastre:Parcelle ;
  cadastre:reference "BJ-BJ-001-001-0001" ;
  cadastre:superficie "2500.50"^^xsd:decimal ;
  cadastre:estSitueDans cadastre:commune_bujumbura ;
  geo:hasGeometry [
    a geo:Polygon ;
    geo:asWKT "POLYGON ((29.8 -3.4, 29.81 -3.4, 29.81 -3.41, 29.8 -3.41, 29.8 -3.4))"^^geo:wktLiteral
  ] ;
  cadastre:aPourTitre cadastre:titre_foncier_001 ;
  prov:wasMemberOfPlan cadastre:plan_001 ;
  cadastre:dateCreation "2024-01-15"^^xsd:date .

# Titre foncier (droits de propriété)
cadastre:titre_foncier_001 a cadastre:TitreFoncier ;
  cadastre:aPourProprietaire cadastre:proprio_001 ;
  cadastre:aPourDroit cadastre:usufruit_001 ;
  cadastre:justifiePar cadastre:acte_notarie_001 ;
  prov:wasGeneratedBy cadastre:mutation_001 ;
  cadastre:dateEmission "2024-01-20"^^xsd:date .

# Propriétaire
cadastre:proprio_001 a cadastre:Propriétaire ;
  cadastre:nomProprietaire "Jean Nkurunziza" ;
  cadastre:prenomProprietaire "Jean" ;
  cadastre:type "personne_physique" ;
  cadastre:nationalite "Burundi" .

# Mutation foncière (Provenance)
cadastre:mutation_001 a cadastre:Mutation ;
  prov:startedAtTime "2024-01-19"^^xsd:date ;
  prov:endedAtTime "2024-01-20"^^xsd:date ;
  prov:wasAssociatedWith cadastre:proprio_ancien ;
  cadastre:vendeurMutation cadastre:proprio_ancien ;
  cadastre:acheteurMutation cadastre:proprio_001 ;
  cadastre:lieuMutation cadastre:commune_bujumbura ;
  cadastre:justifiePar cadastre:acte_notarie_001 .
```

---

## 🎯 Fonctionnalités Principales

### **A. Gestion des Données Foncières**

| Module | Fonctionnalités |
|--------|-----------------|
| **Parcelles** | CRUD parcelles, recherche, filtrage, export multi-format |
| **Titres Fonciers** | Gestion droits, historique, validation, export |
| **Propriétaires** | Gestion acteurs, profils, historique, export |
| **Mutations** | Enregistrement, traçabilité, audit, provenance |
| **Actes Notariés** | Stockage, validation, archivage, certificats |

### **B. Localisation & Multi-langue** ⭐ NEW

| Fonctionnalité | Support |
|---|---|
| **Langues disponibles** | 🇫🇷 Français, 🇧🇮 Kirundi, 🇬🇧 Anglais |
| **UI Multilingue** | Toutes les pages (57+ chaînes traduites) |
| **Sélecteur langue** | Dropdown dans le menu + `/lang/<code>` |
| **Routes API** | `/api/language`, `/api/languages` |
| **Persistance** | Cookie `locale` (30 jours) |

### **C. Analyse des Connaissances**

| Fonctionnalité | Description |
|---|---|
| **Portail RDF/OWL** | Visualisation du graphe complet |
| **Ontologie LADM** | Exploration hiérarchie classes |
| **Graphe RDF** | Visualisation relations |
| **SPARQL Interactif** | 12+ requêtes prédéfinies + custom |
| **Statistiques** | Métriques du graphe |

### **D. Intelligence Artificielle — GNN**

| Capacité GNN | Cas d'Usage |
|---|---|
| **Centralité (PageRank)** | Propriétaires clés, parcelles importantes |
| **Communautés (Louvain)** | Regroupement géographique/relationnel |
| **Prédiction de Liens** | Découvrir mutations manquantes |
| **Classification Nœuds** | Distribution types LADM |
| **Détection Anomalies** | Fraudes, chevauchements, orphelins |
| **Embeddings (Node2Vec)** | Représentation vectorielle nœuds |

### **E. Visualisations**

| Type | Technologie |
|---|---|
| **Graphes NetworkX** | Matplotlib, PNG, haute qualité |
| **Dashboard** | Chart.js, KPI, indicateurs |
| **Cartes Géographiques** | Leaflet, GeoJSON, GeoSPARQL |
| **Histogrammes** | Évolution temporelle, comparaisons |

### **F. Exports Multi-formats** ⭐ NEW

| Format | Endpoints | Cas d'Usage | Status |
|--------|-----------|-----------|--------|
| **PDF** | `/api/export/pdf/parcelle/<id>` | Certificats officiels | ✅ |
| **PDF Report** | `/api/export/pdf/parcelles/all` | Rapports cadastraux | ✅ |
| **Excel** | `/api/export/excel/{parcelles,titres,proprietaires}` | Analyse données | ✅ |
| **GeoJSON** | `/api/export/gis/geojson/parcelles` | Analyse SIG | ✅ |
| **Shapefile** | `/api/export/gis/shapefile/parcelles` | ArcGIS, QGIS | ✅ |
| **KML** | `/api/export/gis/kml/parcelles` | Google Earth | ✅ |

**Accès** : Boutons "Export" dans UI + `/api/export/formats`  
**Documentation** : Voir section **Exports Multi-formats** ci-dessous

### **G. Validation & Conformité**

| Fonctionnalité | Standard |
|---|---|
| **Validation SHACL** | W3C SHACL contraintes |
| **Vérification Géométrique** | GeoSPARQL sf:Geometry |
| **Audit Prov** | W3C PROV-O traçabilité |
| **Rapports** | Violations détaillées |

---

## 🌍 Localisation Multi-langue

### **Langues Supportées**

```
🇫🇷 Français   (fr) — Défaut, langue administrative
🇧🇮 Kirundi    (rn) — Langue nationale du Burundi
🇬🇧 Anglais    (en) — International, documentation
```

### **Implémentation Technique**

```python
# gestion_immobiliere/i18n.py
from flask_babel import Babel, gettext as _

LANGUAGES = {
    'fr': 'Français',
    'rn': 'Ikinyarwanda',
    'en': 'English'
}

babel = Babel()

def init_babel(app):
    babel.init_app(app)
```

### **Utilisation dans Templates**

```html
<!-- Toutes les chaînes UI traduites -->
<h1>{{ _('Gestion des Parcelles') }}</h1>
<p>{{ _('Superficie (m²)') }}</p>

<!-- Sélecteur de langue -->
{% include 'language_selector.html' %}
```

### **Routes API**

```
GET /lang/<code>              — Changer la langue (fr/rn/en)
GET /api/language             — Langue actuelle
GET /api/languages            — Langues disponibles
```

### **Couverture de Traduction**

✅ 57 chaînes UI extraites et traduites  
✅ Messages d'erreur localisés  
✅ Formats de date/heure adaptés  
✅ Support complet pour parcelles, titres, propriétaires  

---

## 📥 Exports Multi-formats

### **Format PDF**

```
Endpoints:
  POST /api/export/pdf/parcelle/<id>
  POST /api/export/pdf/parcelles/all

Contenus:
  - Certificat cadastral (1 page par parcelle)
  - Données complètes + géométrie
  - Codes barres pour archivage
  - Signatures numériques (optionnel)

Exemple:
  curl -X POST http://localhost:5000/api/export/pdf/parcelle/BJ-001
  → parcelle_BJ-001.pdf (500 KB)
```

### **Format Excel**

```
Endpoints:
  POST /api/export/excel/parcelles
  POST /api/export/excel/titres
  POST /api/export/excel/proprietaires

Contenus:
  - Feuille 1: Données principales
  - Feuille 2: Métadonnées + provenance
  - Feuille 3: Statistiques
  - Mise en forme: Headers, couleurs, liens

Exemple:
  curl -X POST http://localhost:5000/api/export/excel/parcelles
  → parcelles_export.xlsx (2 MB)
```

### **Format GeoJSON**

```
Endpoint:
  POST /api/export/gis/geojson/parcelles

Contenu:
  {
    "type": "FeatureCollection",
    "features": [
      {
        "type": "Feature",
        "geometry": { "type": "Polygon", "coordinates": [...] },
        "properties": {
          "reference": "BJ-BJ-001-001-0001",
          "superficie": 2500.50,
          "proprietaire": "...",
          "titre": "..."
        }
      }
    ]
  }

Utilisation: Leaflet, Mapbox, QGIS, ArcGIS
```

### **Format Shapefile (.zip)**

```
Endpoint:
  POST /api/export/gis/shapefile/parcelles

Contenus du ZIP:
  - parcelles.shp      (géométries)
  - parcelles.shx      (index)
  - parcelles.dbf      (attributs)
  - parcelles.prj      (projection WGS84)
  - parcelles.cpg      (encodage UTF-8)

Utilisation: QGIS, ArcGIS, mapinfo
```

### **Format KML (Google Earth)**

```
Endpoint:
  POST /api/export/gis/kml/parcelles

Contenu:
  <?xml version="1.0" encoding="UTF-8"?>
  <kml xmlns="http://www.opengis.net/kml/2.2">
    <Document>
      <Folder>
        <name>Parcelles Cadastrales</name>
        <Placemark>
          <name>BJ-BJ-001-001-0001</name>
          <Polygon>
            <outerBoundaryIs>
              <LinearRing>
                <coordinates>29.8,-3.4 29.81,-3.4 ...</coordinates>
              </LinearRing>
            </outerBoundaryIs>
          </Polygon>
        </Placemark>
      </Folder>
    </Document>
  </kml>

Utilisation: Google Earth, Google Maps, Cesium
```

### **API Générique**

```
GET /api/export/formats

Réponse:
{
  "formats": [
    {"name": "pdf", "mime": "application/pdf", "endpoints": [...]},
    {"name": "excel", "mime": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    {"name": "geojson", "mime": "application/geo+json"},
    {"name": "shapefile", "mime": "application/zip"},
    {"name": "kml", "mime": "application/vnd.google-earth.kml+xml"}
  ]
}
```

---

## 📚 Documentation GNN (Graph Neural Networks)

### **Guides Disponibles**

| Document | Contenu | Pages |
|----------|---------|-------|
| **GNN_ARCHITECTURE_GUIDE.md** | Architecture GNN, intégration, performance | 20 |
| **GNN_API_REFERENCE.md** | 6 endpoints GNN, exemples Python, erreurs | 15 |
| **GNN_USER_GUIDE.md** (Phase 3C) | Guide utilisation, cas d'usage, bonnes pratiques | 15 |
| **GNN_TESTING_SUITE.md** (Phase 4A) | Plan tests unitaires et intégration | 10 |

**Total Documentation** : 35+ pages  
**Accès** : `docs/gnn/` ou **Menu → Connaissances & IA → GNN Guides**

### **Contenu Architecture (Phase 3A)**

- Aperçu des 6 capacités GNN
- Modèles de données (RDF → GraphML)
- Pipeline intégration (sérialisation nœuds/arêtes)
- Algorithmes (Louvain, PageRank, Node2Vec)
- Optimisations performance & scalabilité
- Code exemples complets

### **Contenu API Reference (Phase 3B)**

```
1. GET /api/gnn/centrality
   - Calcul PageRank pour tous les nœuds
   - Tri par importance

2. GET /api/gnn/communities
   - Détection communautés (Louvain)
   - Clustering de propriétaires

3. GET /api/gnn/link-prediction
   - Prédiction mutations manquantes
   - Scoring Jaccard

4. GET /api/gnn/node-classification
   - Classify nœuds par type LADM
   - Distribution statistiques

5. GET /api/gnn/statistics
   - Densité, diamètre, composantes
   - Metriques globales

6. GET /api/gnn/anomaly-detection
   - Isolation Forest anomalies
   - Flags fraudes/orphelins
```

---

---

### **Composants v1.1 — Nouvelles Fonctionnalités**

```
Frontend Multi-langue (Flask-Babel)
├── Language Selector (flags dropdown)
├── 57 chaînes UI traduites (FR/RN/EN)
├── Stockage cookie locale (30 jours)
└── Routes API: /lang/<code>, /api/languages

Export Multi-formats
├── PDF Exporter (ReportLab) → certificats + rapports
├── Excel Exporter (OpenPyXL) → feuilles multi-lignes
├── GIS Exporter (GeoPandas/Fiona) → GeoJSON, Shapefile, KML
└── 11 endpoints API + boutons UI

GNN Documentation (35+ pages)
├── Architecture Guide (20 pages)
├── API Reference (15 pages)
├── User Guide (Phase 3C, 15 pages)
└── Testing Suite (Phase 4A, 10 pages)
```

### **Couche Frontend**
```
HTML5 / CSS3 / JavaScript ES6+
├── Sidebar Collapsible (200px → 56px)
├── Dashboard KPI
├── Éditeur SPARQL interactif
├── Visualisation graphes
└── Charts & Maps (Leaflet)
```

### **Couche Backend**
```
Flask 2.0+ (Python 3.8+)
├── RDFlib (gestion RDF/OWL)
├── NetworkX (analyse graphes)
├── SPARQL Endpoint
├── GNN Analyzer (centralité, communautés)
└── Validation SHACL
```

### **Couche Données**
```
RDF Turtle (.ttl)
├── cadastre.ttl (ABox - données)
├── ontologie_cadastre.ttl (TBox - schéma)
├── shapes_cadastre.ttl (SHACL - constraints)
└── GeoSPARQL (géométries)
```

---

## 🚀 Installation & Lancement

### **Prérequis**
```bash
Python 3.8+
pip install -r requirements.txt
```

### **Dépendances Principales**
```
# Framework & Web Sémantique
Flask==2.3.0           # Framework web
rdflib==6.3.0          # RDF/SPARQL
networkx==3.1          # Analyse graphes

# Visualisation
matplotlib==3.7.0      # Graphes
plotly==5.0.0          # Charts interactifs
leaflet==2.0.0         # Cartes géographiques

# Géométrie & GIS
shapely==2.0.0         # Géométrie spatiale
Fiona==1.9.6           # Shapefile I/O
geojson==3.0.1         # GeoJSON serialization
GeoPandas==0.13.0      # Données géospatiales

# Exports & Traitement Données
openpyxl==3.1.2        # Excel multi-sheet
pypdf==4.0.1           # PDF generation (ReportLab)
numpy==1.24.0          # Numériques

# Localisation Multi-langue
Flask-Babel==4.0.0     # i18n framework
babel==2.14.0          # Traductions
pytz==2024.1           # Timezones

# IA & ML (Phase 1-2)
scikit-learn==1.3.0    # Anomaly detection, embeddings (future)
node2vec==0.4.3        # Node embeddings (Phase 1)
```

### **Lancement Simple**
```bash
# Option 1 : Double-cliquez le raccourci desktop
Desktop → SIG Cadastral Burundi.lnk

# Option 2 : Ligne de commande
python app.py

# Option 3 : Production (Gunicorn)
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

**Accès** : http://127.0.0.1:5000/dashboard

---

## 📖 Guide d'Utilisation

### **1. Navigation Principale**

```
Menu Gauche (Sidebar)
├── Tableau de bord           → KPI, indicateurs
├── Registre foncier
│   ├── Parcelles             → CRUD, recherche
│   ├── Titres fonciers       → Droits, historique
│   ├── Propriétaires         → Acteurs, profils
│   └── Saisie données        → Formulaires
├── Analyse
│   ├── Chevauchements        → Détection géom.
│   ├── Validation SHACL      → Contraintes
│   ├── Détection IA          → Fraudes
│   └── Indicateurs           → Métriques
├── Connaissances & IA
│   ├── Portail RDF/OWL       → Graphe complet
│   ├── Ontologie LADM        → Hiérarchie
│   ├── Graphe RDF            → Relations
│   ├── SPARQL → Graphe       → Requêtes
│   ├── Statistiques          → Métriques
│   ├── Explorateur SPARQL    → 12+ requêtes
│   └── GNN Analysis          → AI insights
└── Visualisations
    ├── Éditeur graphes       → Chart.js
    ├── Galerie graphes       → 9 types
    ├── Graphes stats         → 8 variantes
    └── Graphes NetworkX      → Matplotlib
```

### **2. Workflow : Créer une Parcelle**

```
1. Saisie données
   ↓
2. RDF triplets générés
   ↓
3. Validation SHACL
   ↓
4. Indexation dans le graphe
   ↓
5. Vérification chevauchements (GeoSPARQL)
   ↓
6. Alerte si anomalie GNN détectée
   ↓
7. Enregistrement terminé ✓
```

### **3. Exemple : Requête SPARQL Personnalisée**

```sparql
# Trouver tous les propriétaires avec > 10 parcelles
PREFIX cadastre: <http://cadastre.burundi.rdf/>

SELECT ?proprio ?nom (COUNT(?titre) AS ?nombre_parcelles)
WHERE {
  ?titre cadastre:aPourProprietaire ?proprio ;
         cadastre:aPourParcelle ?parcelle .
  ?proprio cadastre:nomProprietaire ?nom .
}
GROUP BY ?proprio ?nom
HAVING (COUNT(?titre) > 10)
ORDER BY DESC(COUNT(?titre))
```

**Exécution** : Menu → Explorateur SPARQL → Coller requête → Exécuter

---

## ✅ Conformité aux Normes

### **W3C (Web Consortium)**
- ✅ **RDF** : Triplets sujets-prédicats-objets
- ✅ **OWL 2** : Ontologies avec inférences
- ✅ **SPARQL 1.1** : Requêtes graphes RDF
- ✅ **SHACL** : Validation contraintes
- ✅ **PROV-O** : Modèle provenance

### **OGC (Open Geospatial Consortium)**
- ✅ **GeoSPARQL** : Requêtes géospatiales
- ✅ **GeoJSON** : Représentation géométrique
- ✅ **WKT** : Well-Known Text format

### **ISO (International Organization)**
- ✅ **ISO 19152 (LADM)** : Modèle administratif terres
  - Classes : LA_SpatialUnit, LA_BAUnit, LA_Party, LA_RRR
  - Relations : ownership, rights, boundaries
  - Profils : standard, historique

---

## 📊 Cas d'Usage Majeurs

### **1. Fraude Cadastrale**
```
Détection via GNN Anomalies :
- Nœuds suspects (haut degré)
- Cycles (chevauchements)
- Transactions circulaires
→ Alertes automatiques
```

### **2. Voisinage Cadastral**
```
Analyse via Communautés Louvain :
- Regroupement parcelles liées
- Clusters géographiques
- Réseau propriétaires
→ Rapports statistiques
```

### **3. Complétude Données**
```
Prédiction via Link Prediction :
- Mutations manquantes
- Droits non enregistrés
- Relations à vérifier
→ Recommandations
```

### **4. Audit Foncier**
```
Traçabilité via PROV-O :
- Historique mutation
- Acteurs impliqués
- Dates & documents
→ Certificat d'authentification
```

---

## 📚 Documentation Complète

| Document | Contenu | Pages |
|----------|---------|-------|
| `GNN_ARCHITECTURE_GUIDE.md` | Architecture GNN, intégration, optimisations | 20 |
| `GNN_API_REFERENCE.md` | 6 endpoints GNN, exemples Python, error handling | 15 |
| `GNN_USER_GUIDE.md` | (Phase 3C) Guide utilisation, cas d'usage | 15 |
| `GNN_TESTING_SUITE.md` | (Phase 4A) Plan tests unitaires & intégration | 10 |
| `README.md` | Vue d'ensemble (ce fichier) | 25 |
| `REFONTE_COMPLETE.md` | Architecture v1.1 complète | 30 |
| `MISE_A_JOUR_v1.1.md` | Changements version 1.1 | 15 |
| `LANCER_APP.md` | Guide démarrage & dépannage | 10 |
| `RACCOURCI_DESKTOP.txt` | Info raccourci desktop | 5 |

**Total** : 145+ pages de documentation  
**Accès** : `docs/gnn/`, `docs/`, ou **Menu → Documentation**

---

## 🔧 Configuration Avancée

### **Variables d'Environnement**
```bash
FLASK_ENV=development      # ou production
DEBUG=True                 # Ou False en prod
DATABASE_URL=...          # Optionnel
RDF_ENDPOINT=http://...   # SPARQL endpoint
```

### **Performance**
```python
# Cache résultats GNN (sec)
app.config['CACHE_DEFAULT_TIMEOUT'] = 600

# Limite requêtes SPARQL
MAX_QUERY_SIZE = 100000

# Threads pour NetworkX
NUM_THREADS = 4
```

---

## 🐛 Dépannage

| Problème | Solution |
|----------|----------|
| **Port 5000 occupé** | Changer port dans `app.py` ou tuer processus |
| **Python non trouvé** | Installer Python 3.8+ et ajouter au PATH |
| **Dépendances manquantes** | `pip install -r requirements.txt` |
| **GNN lent** | Limiter `top_k` ou utiliser cache |
| **SPARQL timeout** | Vérifier requête, ajouter LIMIT |

---

## 📞 Support & Ressources

### **Documentation Officielle**
- [W3C RDF](https://www.w3.org/RDF/)
- [W3C SPARQL](https://www.w3.org/TR/sparql11-query/)
- [W3C SHACL](https://www.w3.org/TR/shacl/)
- [ISO 19152 LADM](https://www.iso.org/standard/51206.html)
- [OGC GeoSPARQL](https://www.ogc.org/standards/geosparql)

### **Ressources Techniques**
- [RDFlib Documentation](https://rdflib.readthedocs.io/)
- [NetworkX Algorithms](https://networkx.org/documentation/stable/reference/algorithms/)
- [SPARQL Tutoriel](https://www.wikidata.org/wiki/Wikidata:SPARQL_tutorial)

### **Contact & Support**
📧 **ENS EZE** — Burundi 2026  
📍 **Localisation** : Bujumbura, Burundi  
🌐 **Projet** : Gestion Foncière Cadastrale

---

## 📝 Licence & Attribution

**License** : MIT (Libre utilisation)  
**Développement** : École Normale Supérieure EZE — Burundi  
**Année** : 2026  
**Standards** : W3C • ISO 19152 • OGC GeoSPARQL

---

## 🎓 Pour les Étudiants & Chercheurs

Cette application démontre :

✅ **Web Sémantique pratique** : RDF, OWL, SPARQL en production  
✅ **Ontologies métier** : Modèle LADM ISO 19152 complet  
✅ **Graph ML** : Graph Neural Networks pour analyse foncière  
✅ **Validation RDF** : SHACL pour contraintes métier  
✅ **Géospatial sémantique** : GeoSPARQL, géométries WKT  
✅ **Architecture moderne** : Flask, NetworkX, RDFlib  

**Utilisable comme base pour :**
- Mémoires de master
- Thèses de doctorat
- Projets industriels
- Formations académiques

---

**Version** : 1.1  
**Status** : ✅ Production  
**Mise à jour** : Avril 2026  
**Prêt pour exposition académique** : OUI ✅

---

## 🚀 Démarrer Maintenant

```bash
# 1. Cloner/Télécharger
cd GestionImmobiliere

# 2. Installer dépendances
pip install -r requirements.txt

# 3. Lancer
python app.py

# 4. Accéder
http://127.0.0.1:5000/dashboard
```

**Bienvenue dans le monde des graphes de connaissances ! 🎉**
