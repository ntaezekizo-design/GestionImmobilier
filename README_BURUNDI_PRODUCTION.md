# 🗺️ SIG Cadastral Burundi v1.1
## Système de Gestion Foncière et Cadastrale

**Version** : 1.1 | **Status** : 🔴 **PROTOTYPE ACADÉMIQUE** (Non-Production) | **Date** : Décembre 2026

---

## ⚠️ AVERTISSEMENT CRITIQUE

```
🚨 ATTENTION - VERSION PROTOTYPE 🚨
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Cette application v1.1 est une PROTOTYPE ACADÉMIQUE et ne doit PAS être
utilisée en production gouvernementale sans résoudre les lacunes critiques :

❌ PAS D'AUTHENTIFICATION  → Risque accès non-autorisé
❌ PAS DE CHIFFREMENT       → Données en clair sur le réseau
❌ DONNÉES EN FICHIERS      → Risque perte complète en cas crash
❌ PAS D'AUDIT TRAIL        → Pas de traçabilité / conformité impossible
❌ PAS DE SAUVEGARDE        → Aucune récupération possible
❌ FRANÇAIS SEULEMENT       → Exclut les Kirundi speakers
❌ PAS D'HTTPS              → Communications non sécurisées

⚠️ POUR DÉPLOIEMENT BURUNDI :
   → Consultez DIAGNOSTIC_COMPLET.md (feuille de route détaillée)
   → Allouer 18 semaines + ~100k USD pour phases 1-3 (sécurité)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 📋 Table des Matières

1. [Vue d'Ensemble](#vue-densemble)
2. [Status Fonctionnalités](#status-fonctionnalités)
3. [Fonctionnalités Implémentées](#fonctionnalités-implémentées)
4. [Fonctionnalités Manquantes](#fonctionnalités-manquantes)
5. [Architecture Technique](#architecture-technique)
6. [Installation & Lancement Rapide](#installation--lancement-rapide)
7. [Standards & Conformité](#standards--conformité)
8. [Feuille de Route Production](#feuille-de-route-production)

---

## 🎯 Vue d'Ensemble

Le **SIG Cadastral Burundi** est une application web de **gestion immobilière et cadastrale** basée sur :
- ✅ **Graphes de connaissances RDF/OWL** (Web sémantique)
- ✅ **Norme ISO 19152 LADM** (Modèle administratif des terres)
- ✅ **Graph Neural Networks (GNN)** (Détection fraudes)
- ✅ **SPARQL 1.1** (Requêtes sémantiques)
- ✅ **SHACL** (Validation RDF)
- ✅ **GeoSPARQL** (Requêtes géospatiales)
- ✅ **PROV-O** (Traçabilité provenance)

L'application permet de :
✅ Gérer parcelles, titres fonciers, propriétaires  
✅ Analyser les relations foncières (graphes de connaissances)  
✅ Détecter fraudes cadastrales (IA/GNN)  
✅ Générer rapports intelligents  
✅ Visualiser graphes sémantiques  
✅ Valider intégrité données (SHACL)  
✅ Tracer provenance mutations (PROV-O)  

---

## 📊 Status Fonctionnalités

### ✅ IMPLÉMENTÉES (v1.1)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|--|--|--|
| **Core** | Gestion parcelles | ✅ | CRUD basique |
| **Core** | Gestion titres fonciers | ✅ | Propriétaires, droits |
| **Core** | Gestion propriétaires | ✅ | CIN, contact |
| **Semantic** | Graphe RDF/OWL | ✅ | ISO 19152 complet |
| **Queries** | SPARQL 1.1 endpoint | ✅ | Explorer + API JSON |
| **Validation** | SHACL shapes | ✅ | Contraintes RDF |
| **Provenance** | PROV-O tracking | ✅ | Mutations tracées |
| **GIS** | GeoSPARQL | ✅ | Chevauchements détectés |
| **IA** | GNN Analysis | ✅ | 6 capacités (centralité, communautés, links, classification, anomalies, embeddings) |
| **Visualisation** | Graphes NetworkX | ✅ | Propriété, complets |
| **UI** | Dashboard | ✅ | KPIs, statistiques |
| **UI** | Sidebar collapsible | ✅ | Icons + tooltips |
| **UI** | Responsive design | ✅ | Mobile-friendly |

### ❌ MANQUANTES (Critiques pour Production)

| Domaine | Fonctionnalité | Effort | Criticité |
|---------|--|--|--|
| **Sécurité** | Authentification RBAC | 2 sem | 🔴 CRITIQUE |
| **Sécurité** | HTTPS + TLS 1.3 | 1 sem | 🔴 CRITIQUE |
| **Sécurité** | Chiffrement au repos (CIN, DOB) | 1 sem | 🔴 CRITIQUE |
| **Données** | PostgreSQL persistence | 3 sem | 🔴 CRITIQUE |
| **Opérations** | Audit trail complet | 2 sem | 🟠 ÉLEVÉ |
| **Opérations** | Backup/recovery automation | 2 sem | 🔴 CRITIQUE |
| **Opérations** | Monitoring (Prometheus/Grafana) | 2 sem | 🟠 ÉLEVÉ |
| **i18n** | Multi-langue (Kirundi/English) | 3 sem | 🟠 ÉLEVÉ |
| **Exports** | PDF certificat cadastral | 2 sem | 🟠 ÉLEVÉ |
| **Exports** | Excel bulk export | 2 sem | 🟠 ÉLEVÉ |
| **Exports** | GIS Shapefile/GeoJSON | 1 sem | 🟡 MOYEN |
| **Features** | Multi-propriétaire | 1 sem | 🟡 MOYEN |
| **Features** | Gestion héritage | 2 sem | 🟡 MOYEN |
| **Features** | Calculs fiscaux | 2 sem | 🟡 MOYEN |
| **Features** | Notifications email | 1 sem | 🟡 MOYEN |
| **Features** | PWA + offline sync | 2-3 sem | 🟡 MOYEN |

**Total effort pour Production** : ~35 semaines (phases 1-3 prioritaires)

---

## ✅ Fonctionnalités Implémentées

### 1. Gestion Données Cadastrales
```
📍 Parcelles
   ├─ Liste complète avec commune
   ├─ Détail (superficie, usage, valeur)
   ├─ Visualisation parcelle
   ├─ Propriétaire associé
   └─ Mutations historiques

📄 Titres Fonciers
   ├─ Numéro d'enregistrement
   ├─ Propriétaires
   ├─ Droits associés
   ├─ Date d'enregistrement
   └─ Statut (actif/transféré)

👥 Propriétaires
   ├─ CIN (numéro identification)
   ├─ Nom/prénom
   ├─ Contact (email/phone)
   ├─ Type (personne/entreprise)
   └─ Communes responsabilité
```

### 2. Graphes de Connaissances (RDF/OWL)
```
🧠 SPARQL Explorer
   ├─ Interface requêtes SPARQL 1.1
   ├─ 100+ requêtes pré-écrites
   ├─ Résultats JSON/XML/CSV
   ├─ Graphique résultats
   └─ Export données

📚 Ontologie Cadastrale (LADM ISO 19152)
   ├─ Classes RDF (Parcelle, Titre, Propriétaire, Droit, Mutation)
   ├─ Relations prédicats
   ├─ Propriétés (superficie, valeur, date)
   ├─ Contraintes OWL
   └─ Namespaces (cadastre, ladm, geo, prov)

🔗 Graphe RDF Visualisé
   ├─ Noeuds (parcelles, propriétaires)
   ├─ Arêtes (relations sémantiques)
   ├─ Coloration type entité
   ├─ Interactive (zoom, pan)
   └─ Statistiques nœuds/arêtes
```

### 3. Validation & Contraintes (SHACL)
```
✅ Validation SHACL
   ├─ Conformité ISO 19152
   ├─ Contraintes:
   │  ├─ Parcelle: superficie > 0
   │  ├─ Titre: 1+ propriétaire
   │  ├─ Propriétaire: CIN requis
   │  ├─ Mutation: date < maintenant
   │  └─ Droit: type enum {propriété, usufruit, ...}
   ├─ Rapport validation (violations)
   └─ Fix suggestions
```

### 4. Détection Fraudes (IA/GNN)
```
🧠 Graph Neural Networks (6 capacités)

1. ANALYSE DE CENTRALITÉ
   ├─ PageRank (propriétaires importants)
   ├─ Betweenness (intermédiaires réseau)
   ├─ Closeness (connectivité locale)
   ├─ Degree (nombre relations)
   └─ Visualisation top nodes

2. DÉTECTION COMMUNAUTÉS
   ├─ Louvain algorithm
   ├─ Regroupement propriétaires liés
   ├─ Densité communautés
   └─ Visualisation clusters

3. PRÉDICTION LIENS
   ├─ Jaccard similarity
   ├─ Liens probables (non détectés)
   ├─ Score confiance
   └─ Alertes "nouveau lien"

4. CLASSIFICATION NŒUDS
   ├─ Type prédiction (parcelle/titre/proprio)
   ├─ Usage land (résidentiel/agricole/etc)
   ├─ Accélération apprentissage
   └─ Confidence scores

5. DÉTECTION ANOMALIES
   ├─ Z-score détection
   ├─ Outliers (parcelles exceptionnelles)
   ├─ Fraude cadastrale (chevauchements suspectes)
   ├─ Alertes automiques
   └─ Rapport risques

6. NODE EMBEDDINGS
   ├─ Node2Vec representation
   ├─ Dimension réduction
   ├─ Visualisation 2D (t-SNE)
   └─ Clustering non-supervisé
```

### 5. Chevauchements Détectés
```
⚠️ Topologie Parcelles
   ├─ Chevauchements détectés (GeoSPARQL)
   ├─ Intersections zones
   ├─ Conflits propriété
   ├─ Carte visualisation
   └─ Export CSV alertes
```

### 6. Analytics & Rapports
```
📊 Dashboard
   ├─ KPI (nb parcelles, titres, proprio)
   ├─ Taux titrement par commune
   ├─ Valeur foncière moyenne
   ├─ Mutations derniers 30j
   ├─ Chevauchements détectés
   ├─ Alertes fraude
   └─ Indicateurs cadastraux

📈 Graphes Statistiques
   ├─ Titrement par commune (courbe)
   ├─ Valeur foncière région (bar chart)
   ├─ Mutations dans le temps (line chart)
   ├─ Usage répartition (pie chart)
   ├─ Réseau propriétaires (force graph)
   └─ GNN résultats
```

---

## ❌ Fonctionnalités Manquantes (Production Critical)

### 🔴 CRITIQUE (Doit être fait avant production)

**1. Authentification & RBAC**
```
Manquant :
  ❌ Système login (username/password)
  ❌ Rôles (ADMIN/OFFICER/MANAGER/AUDITOR/VIEWER)
  ❌ Permissions par route
  ❌ Multi-factor authentication (2FA)
  ❌ Session management
  ❌ LDAP/Active Directory integration

Risque : N'importe qui accède données cadastrales
Effort : 2 semaines
```

**2. Persistence Database (PostgreSQL)**
```
Manquant :
  ❌ Données en fichiers .ttl (risque perte)
  ❌ Pas de support multi-users concurrents
  ❌ Pas de transactions ACID
  ❌ Pas de versioning
  ❌ Pas de recovery mechanism

Impact : 100 utilisateurs simultanés impossible
Effort : 3 semaines
```

**3. HTTPS + Chiffrement**
```
Manquant :
  ❌ HTTPS/TLS 1.3+ (HTTP uniquement actuellement)
  ❌ Certificats SSL
  ❌ Chiffrement en transit (données en clair)
  ❌ Chiffrement au repos (CIN, DOB, phone)
  ❌ Gestion secrets (hardcodé actuellement)

Impact : Interception données sur réseau possible
Effort : 1 semaine (setup) + 1 semaine (encryption)
```

**4. Backup & Disaster Recovery**
```
Manquant :
  ❌ Sauvegarde automatisée
  ❌ Réplication off-site
  ❌ Test restauration
  ❌ Failover mechanism
  ❌ RTO/RPO définies

Impact : Perte de cadastre complet (irréversible)
Effort : 2 semaines
```

### 🟠 ÉLEVÉ (Important pour opération)

**5. Audit Trail (Traçabilité)**
```
Manquant :
  ❌ Logging qui a modifié quoi/quand
  ❌ Immutable audit log
  ❌ Rapports conformité
  ❌ Accountability par utilisateur

Impact : Pas de conformité légale
Effort : 2 semaines
```

**6. Multi-langue (Kirundi)**
```
Manquant :
  ❌ Interface seulement en français
  ❌ Pas de système i18n (Flask-Babel)
  ❌ Kirundi 0% traduit
  ❌ English 0% traduit

Impact : Exclut Kirundi-speaking land officers
Effort : 3 semaines (setup + traduction)
```

**7. PDF/Excel Export**
```
Manquant :
  ❌ Certificat cadastral PDF officiel
  ❌ Signature numérique
  ❌ Excel bulk export
  ❌ GIS Shapefile export
  ❌ GeoJSON export

Impact : Impossible générer documents officiels
Effort : 2 semaines (PDF) + 1 semaine (Excel/GIS)
```

**8. Monitoring & Performance**
```
Manquant :
  ❌ Prometheus metrics
  ❌ Grafana dashboards
  ❌ Alerting (taux erreur, latence)
  ❌ Log aggregation (ELK Stack)
  ❌ Performance benchmarks

Impact : Invisible en production (crash non détecté)
Effort : 2 semaines
```

### 🟡 MOYEN (Amélioration fonctionnelle)

- **Multi-propriétaire** (héritage, co-propriété) : 1-2 sem
- **Gestion impôts** (calculs fiscaux, collections) : 2 sem
- **Notifications email** (alertes mutations, rapports) : 1 sem
- **PWA + offline** (mobile field workers) : 2-3 sem
- **API documentation** (OpenAPI/Swagger) : 1 sem

---

## 🏗️ Architecture Technique

### Stack Applicative
```
FRONTEND
├─ HTML5 + Bootstrap 5 (responsive)
├─ JavaScript ES6+ (vanilla)
├─ Cytoscape.js (graph visualization)
├─ Leaflet (map rendering)
└─ Chart.js (statistics)

BACKEND
├─ Python 3.9+
├─ Flask (micro-framework web)
├─ RDFlib (graphe RDF/OWL)
├─ NetworkX (graph analysis + GNN)
├─ GeoPandas (géospatial)
└─ Pandas (data manipulation)

RDF BACKEND
├─ RDF Turtle format (data/cadastre.ttl)
├─ SPARQL 1.1 endpoint
├─ SHACL validation engine
└─ GeoSPARQL support

DATA
├─ Fichiers .ttl (prototype)
├─ PostgreSQL (recommandé prod)
├─ LADM ISO 19152 (data model)
└─ GeoJSON geometries
```

### Dossiers Clés
```
e:\Cours ENS EZE\GestionImmobiliere\
├── app.py                              # Point d'entrée Flask
├── data/
│   ├── cadastre.ttl                    # ABox (instances)
│   ├── ontologie_cadastre.ttl          # TBox (schema)
│   ├── shapes_cadastre.ttl             # SHACL validation rules
│   └── cadastre.jsonld                 # JSON-LD export
├── gestion_immobiliere/
│   ├── donnees/
│   │   ├── graphe.py                   # Classe GrapheCadastral
│   │   ├── population.py               # Données test
│   │   └── geonames.py                 # Enrichissement géographie
│   ├── gnn_analysis.py                 # GNN 6 capacités
│   ├── ia/detecteur_fraude.py          # Détection fraudes
│   ├── indicateurs/calculateur.py      # KPIs
│   ├── ontologie/schema.py             # Définitions OWL
│   ├── sparql/queries.py               # Requêtes SPARQL
│   ├── validation/validateur.py        # SHACL validation
│   └── raisonnement/detecteur.py       # Logique
├── web/
│   ├── routes.py                       # Routes principales
│   ├── routes_gnn.py                   # Routes GNN
│   ├── routes_saisie.py                # Saisie données
│   ├── routes_graphes.py               # Graphes statistiques
│   ├── routes_connaissance.py          # Web sémantique
│   ├── routes_graphes_nx.py            # NetworkX graphes
│   ├── templates/                      # Jinja2 templates
│   │   ├── base.html                   # Layout principal
│   │   ├── dashboard.html              # Accueil
│   │   ├── parcelles.html              # Liste parcelles
│   │   ├── titres.html                 # Titres fonciers
│   │   ├── sparql/                     # SPARQL explorer
│   │   ├── connaissance/               # Web sémantique
│   │   ├── graphes/                    # Visualisation
│   │   └── gnn/                        # GNN analysis
│   ├── static/
│   │   ├── css/app.css                 # Styling (collapsible sidebar)
│   │   └── js/app.js                   # JavaScript (GNN, sidebar toggle)
│   └── graphe_singleton.py             # Cache graphe en mémoire
├── README.md                           # Docs principal
├── EXPOSITION_ACADEMIQUE.md            # Documentation académique
├── DIAGNOSTIC_COMPLET.md               # ⭐ Feuille de route production
└── requirements.txt                    # Dépendances Python
```

### Dépendances
```python
# Backend
Flask==2.3.3
Flask-Caching==2.0.2
rdflib==7.0.0
rdflib-jsonld==0.6.1
networkx==3.1
geospatial libraries (shapely, fiona)
pandas==2.0.3
numpy==1.24.3

# Frontend
Bootstrap 5 (via CDN)
Cytoscape.js (graph viz)
Leaflet (mapping)
Chart.js (charting)
D3.js (optional advanced viz)
```

---

## 🚀 Installation & Lancement Rapide

### Prérequis
```
✅ Windows 10/11 ou Linux/Mac
✅ Python 3.9+ installé
✅ pip (Python package manager)
✅ Git (optionnel)
```

### Étape 1 : Installation Python

**Windows** :
1. Télécharger depuis https://www.python.org/downloads/
2. ⚠️ **COCHER** "Add Python to PATH" pendant installation
3. Redémarrer ordinateur
4. Vérifier : `python --version` dans CMD

**Linux/Mac** :
```bash
# Ubuntu/Debian
sudo apt install python3.9 python3-pip

# macOS (avec Homebrew)
brew install python@3.9
```

### Étape 2 : Cloner ou Télécharger le Projet
```bash
# Option A : Git clone
git clone <repo_url>
cd GestionImmobiliere

# Option B : Télécharger ZIP et extraire
# Puis : cd e:\Cours ENS EZE\GestionImmobiliere
```

### Étape 3 : Installer Dépendances
```bash
# Créer venv (optionnel mais recommandé)
python -m venv venv

# Activer venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Installer dépendances
pip install -r requirements.txt
```

### Étape 4 : Lancer l'Application

**Option 1 : Raccourci Desktop (Windows)**
```
Double-cliquez → SIG Cadastral Burundi.lnk
```

**Option 2 : CMD/PowerShell**
```bash
python app.py

# Output attendu :
# ╔══════════════════════════════════════════════════╗
# ║   Gestion Immobilière & Cadastrale – Web App    ║
# ║   http://127.0.0.1:5000                         ║
# ╚══════════════════════════════════════════════════╝
```

**Option 3 : Lanceurs fournis**
```bash
# Windows CMD
launch.bat

# PowerShell
./launch.ps1
```

### Étape 5 : Accéder l'Application
```
Ouvrir navigateur → http://127.0.0.1:5000
ou clic automatique si lancement par raccourci
```

### Pages Principales
```
🏠 Dashboard         → http://127.0.0.1:5000/dashboard
📍 Parcelles         → http://127.0.0.1:5000/parcelles
📄 Titres fonciers   → http://127.0.0.1:5000/titres
👥 Propriétaires     → http://127.0.0.1:5000/proprietaires
🔍 SPARQL Explorer   → http://127.0.0.1:5000/sparql
📚 Ontologie         → http://127.0.0.1:5000/connaissance/ontologie
🧠 GNN Analysis      → http://127.0.0.1:5000/gnn
📈 Graphes           → http://127.0.0.1:5000/graphes
```

---

## 📚 Standards & Conformité

### W3C Web Sémantique
```
✅ RDF 1.1 (Resource Description Framework)
   └─ Format sérialisation : Turtle, JSON-LD

✅ OWL 2 (Web Ontology Language)
   └─ Classes, properties, constraints, reasoning

✅ SPARQL 1.1 (Semantic Protocol And RDF Query Language)
   └─ SELECT, CONSTRUCT, DESCRIBE, ASK queries

✅ SHACL (Shapes Constraint Language)
   └─ Validation RDF, contraintes

✅ PROV-O (Provenance Ontology)
   └─ Traçabilité mutations, provenance données

✅ GeoSPARQL (OGC Geospatial Extension)
   └─ Requêtes géospatiales (intersection, buffer, etc.)
```

### Normes Cadastrales
```
✅ ISO 19152 LADM (Land Administration Domain Model)
   ├─ LA_SpatialUnit (parcelle)
   ├─ LA_BAUnit (titre/droit foncier)
   ├─ LA_Party (acteur/propriétaire)
   ├─ LA_RRR (Rights, Restrictions, Responsibilities)
   └─ LA_AdministrativeSource (documents)

✅ ISO 19139 (Geospatial Metadata)
   └─ Métadonnées spatiales

✅ ISO 4217 (Codes monétaires)
   └─ BIF (Franc Burundais)
```

### Interopérabilité
```
✅ OGC GeoJSON         → Export parcelles/communes
✅ OGC WKT/WKB         → Représentation géométries
✅ OGC Shapefile       → Compatible QGIS/ArcGIS
✅ OGC GeoPackage      → (future)
✅ Linked Data Open    → RDF publié sur web
✅ Namespaces W3C      → Dublin Core, FOAF, VCARD
```

---

## 🛣️ Feuille de Route Production

### **Phase 1 : SÉCURITÉ & CONFORMITÉ** (8 semaines) 🔴
Priorité absolue avant tout déploiement gouvernemental

```
Semaine 1-2  : Authentification RBAC
                └─ Flask-Login + PostgreSQL users
Semaine 2-3  : HTTPS + TLS 1.3
                └─ Let's Encrypt certificates
Semaine 3-4  : Audit Trail complet
                └─ Logging userId/action/timestamp
Semaine 4-5  : Encryption au repos
                └─ AES-256 (CIN, DOB, phone)
Semaine 5-6  : CSRF/CORS + Input validation
Semaine 6-7  : Backup & Recovery automation
                └─ Daily backup + point-in-time restore
Semaine 7-8  : Disaster Recovery Plan
                └─ Hot standby + failover
```

**Livrables** : App sécurisée, traçable, persistent

---

### **Phase 2 : OPÉRATIONS & MULTI-LANGUE** (6 semaines) 🟠
Rendre opérationnel et multi-langue

```
Semaine 1-2  : Internationalization (i18n)
                └─ Flask-Babel, gettext setup
Semaine 2-3  : Traduction Kirundi + English
                └─ 500+ UI strings + errors
Semaine 3-4  : Monitoring (Prometheus/Grafana)
                └─ Metrics, dashboards, alerting
Semaine 4-5  : Role-based access control (RBAC)
                └─ Routes + data-level permissions
Semaine 5-6  : Documentation (API + Admin guide)
                └─ OpenAPI/Swagger, troubleshooting
```

**Livrables** : App multi-langue, monitorée, documentée

---

### **Phase 3 : EXPORTS & RAPPORTS** (4 semaines) 🟠
Certificats officiels et reports

```
Semaine 1-2  : PDF Certificat cadastral
                └─ Format officiel + signature numérique
Semaine 2-3  : Excel bulk export
                └─ Toutes parcelles/rapports statistiques
Semaine 3-4  : GIS export
                └─ Shapefile + GeoJSON compatible QGIS
```

**Livrables** : Certificats officiels, exports GIS

---

### **Phase 4+ : ENHANCEMENT** (future) 🟡
Options avancées

```
PWA + Offline        (2-3 sem)  → Mobile workers sans internet
Email Notifications  (1-2 sem)  → Alertes mutations/rapports
Tax Engine           (2-3 sem)  → Calculs impôts, collections
Mobile Native App    (6+ sem)   → Android/iOS
Advanced Analytics   (2+ sem)   → BI dashboards
```

---

## 📞 Support & Contact

**Institution** : ENS EZE (Ecole Normale Supérieure, Burundi)
**Année** : 2026
**Documentation** : 
  - README.md (ce fichier)
  - EXPOSITION_ACADEMIQUE.md (théorie + examples)
  - **DIAGNOSTIC_COMPLET.md** ⭐ (feuille de route production)

**Maintenance Gouvernement** : À définir
**Budget Production** : ~100k USD (phases 1-3)
**Effort** : ~18 semaines équipe 2-3 développeurs

---

## 📄 Licence

Projet académique ENS EZE 2026 — Burundi Land Information System

---

## 🎓 Remerciements

- **Superviseurs** : ENS EZE Faculty
- **Standards** : W3C, OGC, ISO, LADM experts
- **Framework** : Flask, RDFlib, NetworkX, Bootstrap communities

---

**Dernière mise à jour** : Décembre 2026
**Prochaine version** : v2.0 (sécurité + multilangue, 2027)
