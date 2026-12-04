# 🖥️ Utilisation du Raccourci Bureau v1.1

**SIG Cadastral Burundi v1.1** — Gestion Foncière et Cadastrale  
**Date** : Décembre 2026  
**Localisation** : `C:\Users\SERVICE INFORMATIQUE\Desktop\SIG Cadastral Burundi.lnk`

---

## 📍 Localisation du Raccourci

```
Bureau (Desktop)
├── 📁 Mes Documents
├── 📁 Téléchargements
├── 📁 Images
└── 🔗 SIG Cadastral Burundi.lnk ← NOUVEAU RACCOURCI v1.1
```

**Chemin complet** : `C:\Users\SERVICE INFORMATIQUE\Desktop\SIG Cadastral Burundi.lnk`

---

## 🚀 Lancement Rapide (3 étapes)

### **Étape 1 : Localiser le raccourci**
```
1. Allez sur le Bureau
2. Cherchez l'icône "SIG Cadastral Burundi.lnk"
   - 🌐 Icône globe (gestion foncière)
   - Libellé : "SIG Cadastral Burundi"
```

### **Étape 2 : Double-cliquez**
```
Double-cliquez sur le raccourci
   ↓
Une fenêtre PowerShell s'ouvre
   ↓
Affichage des vérifications :
   ✓ Python trouvé
   ✓ Dépendances vérifiées
   ✓ Démarrage Flask...
```

### **Étape 3 : Attendez**
```
Temps de démarrage : 10-15 secondes

Une fois prêt, le navigateur s'ouvre automatiquement :
   ↓
http://127.0.0.1:5000/dashboard
   ↓
Application prête d'utilisation
```

---

## 📋 Propriétés du Raccourci

| Propriété | Valeur |
|-----------|--------|
| **Nom** | SIG Cadastral Burundi |
| **Cible** | powershell.exe |
| **Arguments** | `-NoProfile -ExecutionPolicy Bypass -File "e:\...\launch.ps1"` |
| **Répertoire de travail** | `e:\Cours ENS EZE\GestionImmobiliere` |
| **Icône** | `web\static\icon.ico` |
| **Description** | Gestion Foncière et Cadastrale v1.1 |
| **Statut** | ✅ Actif |

---

## 🌍 Nouvelles Fonctionnalités v1.1 Accessibles

Le raccourci v1.1 donne accès à :

### **1️⃣ Multi-langue (FR/RN/EN)**
```
Menu principal (haut-droit)
  └─ 🇫🇷 Français (Défaut)
  └─ 🇧🇮 Kirundi (Nouveau)
  └─ 🇬🇧 Anglais (Nouveau)

Toutes les 57 chaînes UI traduites :
  • Titres de page
  • Formulaires
  • Boutons
  • Messages d'erreur
```

**Utilisation** :
```
Menu → Sélecteur langue (dropdown) → Choisir langue
La préférence est sauvegardée 30 jours dans le cookie 'locale'
```

---

### **2️⃣ Exports Multi-formats (PDF/Excel/GIS)**

**Sur chaque page (Parcelles, Titres, Propriétaires)** :
```
Bouton "Export" ↓
├─ 📄 PDF
│  ├─ Certificat cadastral
│  └─ Rapport détaillé
├─ 📊 Excel
│  ├─ Multi-feuilles
│  └─ Formatage présenté
├─ 🗺️ GeoJSON
│  └─ Import SIG (Leaflet, Mapbox, QGIS)
├─ 🗺️ Shapefile (.zip)
│  ├─ Prêt pour ArcGIS
│  └─ Prêt pour QGIS
└─ 🗺️ KML
   └─ Google Earth, Google Maps
```

**Endpoints API** :
```
GET /api/export/formats              → Lister les formats disponibles
POST /api/export/pdf/parcelle/<id>   → Certificat 1 parcelle
POST /api/export/pdf/parcelles/all   → Rapport tous
POST /api/export/excel/parcelles     → Feuille Excel
POST /api/export/gis/geojson/parcelles → GeoJSON
POST /api/export/gis/shapefile/parcelles → Shapefile (.zip)
POST /api/export/gis/kml/parcelles   → KML
```

---

### **3️⃣ Documentation GNN (35+ pages)**

**Accès depuis l'application** :
```
Menu → Connaissances & IA → GNN Guides

Ou fichiers locaux :
├─ docs/gnn/GNN_ARCHITECTURE_GUIDE.md (20 pages)
├─ docs/gnn/GNN_API_REFERENCE.md (15 pages)
├─ docs/gnn/GNN_USER_GUIDE.md (Phase 3C)
└─ docs/gnn/GNN_TESTING_SUITE.md (Phase 4A)
```

**Contenu** :
- 6 capacités GNN expliquées
- Architecture système
- Intégration RDF
- Optimisations performance
- 15+ exemples Python

---

## 🛠️ Dépannage du Raccourci

### **Le raccourci ne s'ouvre pas**

**Cause 1 : Python non trouvé**
```
Symptôme : Erreur "Python n'est pas installe"
Solution :
  1. Télécharger Python 3.9+ : https://www.python.org/downloads/
  2. COCHER "Add Python to PATH" pendant installation
  3. Redémarrer l'ordinateur
  4. Réessayer le raccourci
```

**Cause 2 : Dépendances manquantes**
```
Symptôme : Erreur "Module ... not found"
Solution :
  1. Ouvrir CMD
  2. Naviguer : cd e:\Cours ENS EZE\GestionImmobiliere
  3. Lancer : pip install -r requirements.txt
  4. Attendre 2-5 min
  5. Réessayer le raccourci
```

**Cause 3 : Port 5000 déjà utilisé**
```
Symptôme : Erreur "Address already in use"
Solution :
  1. Fermer l'autre application
  2. Ou modifier le port dans app.py (ligne 42) :
     app.run(debug=True, host="127.0.0.1", port=5001)
  3. Réessayer
```

### **L'application démarre mais pages donnent erreur 500**

```
Symptôme : Pages affichent "Error 500"
Solution :
  1. Vérifier que dossier 'data/' contient les fichiers .ttl
  2. Vérifier dossier 'web/templates/' contient les templates
  3. Regarder la console PowerShell pour les détails d'erreur
  4. Consulter README.md pour configuration avancée
```

---

## 📱 Workflow Type après Lancement

```
1. Raccourci double-cliqué
        ↓
2. PowerShell vérifie dépendances (5-10 sec)
        ↓
3. Flask démarre sur localhost:5000
        ↓
4. Navigateur ouvre http://127.0.0.1:5000/dashboard
        ↓
5. Accueil avec 🌍 Sélecteur langue
        ↓
6. Parcourir :
   • Registre Foncier (Parcelles, Titres, Propriétaires)
   • Analyse (Graphes, GNN, Validation)
   • Connaissances (SPARQL, Ontologie, RDF)
   • Exports (PDF, Excel, GIS)
        ↓
7. Fermer : Ctrl+C dans la console PowerShell
```

---

## 📚 Documentation Complète Disponible

| Fichier | Description |
|---------|-------------|
| **README.md** | Vue d'ensemble générale (145+ pages) |
| **RACCOURCI_DESKTOP.txt** | Info raccourci et features |
| **UTILISATION_RACCOURCI_v1.1.md** | CE FICHIER |
| **docs/gnn/\*.md** | Documentation GNN (35+ pages) |
| **RESUME_EXECUTIF_BURUNDI.md** | Résumé exécutif |
| **create_desktop_shortcut_v1.1.ps1** | Script création/mise à jour raccourci |

---

## ✅ Vérification du Raccourci

Pour vérifier que le raccourci est correct :

```powershell
# Ouvrir PowerShell en tant qu'administrateur

# Lister les propriétés du raccourci
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut( `
    "C:\Users\SERVICE INFORMATIQUE\Desktop\SIG Cadastral Burundi.lnk" `
)
$shortcut | Select-Object TargetPath, Arguments, WorkingDirectory, IconLocation

# Affichage attendu :
# TargetPath : powershell.exe
# Arguments : -NoProfile -ExecutionPolicy Bypass -File "e:\...\launch.ps1"
# WorkingDirectory : e:\Cours ENS EZE\GestionImmobiliere
# IconLocation : web\static\icon.ico
```

---

## 🎯 Mise à Jour du Raccourci

Si vous avez besoin de mettre à jour le raccourci ultérieurement :

```powershell
# Exécuter le script de création
powershell -NoProfile -ExecutionPolicy Bypass `
  -File "e:\Cours ENS EZE\GestionImmobiliere\create_desktop_shortcut_v1.1.ps1"

# Cela créera/remplacera le raccourci avec les dernières paramètres
```

---

## 📞 Support

**Problème avec le raccourci ?**
1. Consulter la section "Dépannage" ci-dessus
2. Lancer l'application manuellement : `python app.py`
3. Vérifier la console pour les erreurs
4. Consulter README.md pour la configuration avancée

**Problème avec l'application ?**
1. Vérifier que Python 3.8+ est installé
2. Vérifier que les dépendances sont installées : `pip install -r requirements.txt`
3. Lancer en mode debug : `python app.py`
4. Consulter les 145+ pages de documentation

---

## 🎓 Ressources

- **ENS EZE** (Ecole Normale Supérieure, Burundi)
- **Année** : 2026
- **Version** : v1.1 (Décembre 2026)
- **Multi-langue** : FR/RN/EN
- **Exports** : 5 formats
- **Documentation** : 145+ pages

---

**🚀 À bientôt sur le Bureau !**

