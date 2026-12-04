# 🚀 SIG Cadastral Burundi — Lancer l'Application

## ✅ Raccourci Desktop

Un **raccourci** a été créé sur votre desktop : **`SIG Cadastral Burundi.lnk`**

**Double-cliquez simplement sur ce raccourci** pour :
1. Vérifier Python et les dépendances
2. Lancer le serveur Flask automatiquement
3. Ouvrir l'application dans votre navigateur par défaut

---

## 📋 Prérequis

- **Python 3.8+** installé et dans le `PATH`
- **Dépendances** (installées automatiquement si nécessaire)

---

## 🛠️ Lancement manuel

### Option 1 : Double-cliquer le raccourci
```
Desktop → SIG Cadastral Burundi.lnk
```

### Option 2 : Lancer depuis PowerShell
```powershell
cd "e:\Cours ENS EZE\GestionImmobiliere"
.\launch.ps1
```

### Option 3 : Lancer depuis CMD
```cmd
cd "e:\Cours ENS EZE\GestionImmobiliere"
launch.bat
```

### Option 4 : Lancer Python directement
```bash
cd "e:\Cours ENS EZE\GestionImmobiliere"
python app.py
```

Puis ouvrir le navigateur sur : **http://127.0.0.1:5000**

---

## 🌐 Accès

Après le lancement :

| Page | URL |
|------|-----|
| **Accueil** | http://127.0.0.1:5000 |
| **Dashboard** | http://127.0.0.1:5000/dashboard |
| **Parcelles** | http://127.0.0.1:5000/parcelles |
| **Titres fonciers** | http://127.0.0.1:5000/titres |
| **Graphes** | http://127.0.0.1:5000/graphes |

---

## 🛑 Arrêter l'application

Dans la fenêtre de commande :
```
Ctrl + C
```

---

## 📦 Structure de l'application

```
GestionImmobiliere/
├── app.py                      ← Point d'entrée Flask
├── launch.bat                  ← Lanceur CMD (windows)
├── launch.ps1                  ← Lanceur PowerShell (windows)
├── setup_shortcut.ps1          ← Setup du raccourci
├── icon.ico                    ← Icône du raccourci
│
├── web/                        ← Interface web
│   ├── routes.py              ← Routes principales
│   ├── templates/             ← Templates HTML
│   │   ├── base.html          ← Layout principal
│   │   ├── dashboard.html     ← Dashboard
│   │   └── ...
│   └── static/                ← CSS, JS, images
│       ├── css/app.css        ← Styles globaux
│       └── js/app.js          ← JavaScript
│
├── gestion_immobiliere/       ← Logique métier
│   ├── donnees/               ← Chargement données
│   ├── graphes/               ← Génération graphes NetworkX
│   ├── ia/                    ← Détection fraude (Isolation Forest)
│   ├── indicateurs/           ← Calcul indicateurs
│   ├── ontologie/             ← Ontologie LADM OWL
│   ├── raisonnement/          ← Raisonnement SHACL
│   ├── sparql/                ← Requêtes SPARQL
│   └── validation/            ← Validation SHACL
│
├── data/                      ← Données RDF/Turtle
│   ├── cadastre.ttl           ← Base RDF
│   └── ontologie_cadastre.ttl ← Ontologie LADM
│
└── requirements.txt           ← Dépendances Python
```

---

## 🔧 Dépannage

### Python non trouvé
**Solution :** Installez Python 3.8+ depuis [python.org](https://www.python.org) et assurez-vous qu'il est dans le `PATH`.

### Port 5000 déjà utilisé
**Solution :** Fermez l'application précédente ou modifiez le port dans `app.py` :
```python
if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5001)  # Utiliser 5001
```

### Dépendances manquantes
**Solution :** Installez manuellement :
```bash
pip install -r requirements.txt
```

---

## 📚 Documentation

- **LADM ISO 19152** : Modèle Administratif des Terres
- **GeoSPARQL** : Requêtes géospatiales RDF
- **PROV-O** : Modèle de provenance
- **SHACL** : Validation de graphes RDF

---

## 👤 Développement

**ENS EZE — Burundi 2026**

Système de gestion immobilière et cadastrale pour la République du Burundi.
