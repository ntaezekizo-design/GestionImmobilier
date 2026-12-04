# 🚀 Guide de Déploiement sur Render.com

## Hébergement Gratuit de SIG Cadastral Burundi v1.1

Ce guide vous explique comment déployer l'application sur **Render.com** (hébergement gratuit).

---

## ✅ Prérequis

- ✅ Compte GitHub (déjà fait)
- ✅ Projet poussé sur GitHub : https://github.com/ntaezekizo-design/GestionImmobilier
- 🆕 Compte Render.com (gratuit) : https://render.com

---

## 📝 Étapes de Déploiement

### 1️⃣ Créer un compte Render.com

1. Allez sur https://render.com
2. Cliquez sur **"Get Started"** ou **"Sign Up"**
3. Choisissez **"Sign Up with GitHub"** (recommandé)
4. Autorisez Render à accéder à votre compte GitHub

### 2️⃣ Créer un nouveau Web Service

1. Sur le dashboard Render, cliquez **"New +"** → **"Web Service"**
2. Connectez votre repository GitHub :
   - Si c'est la première fois : cliquez **"Configure account"** pour autoriser Render
   - Sélectionnez **"GestionImmobilier"** dans la liste

### 3️⃣ Configuration du Service

Remplissez les champs suivants :

| Champ | Valeur |
|-------|--------|
| **Name** | `sig-cadastral-burundi` (ou votre choix) |
| **Region** | `Frankfurt (EU Central)` ou le plus proche |
| **Branch** | `main` |
| **Root Directory** | _(laisser vide)_ |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 120 wsgi:app` |

### 4️⃣ Choisir le Plan

- Sélectionnez **"Free"** (0$/mois)
- ⚠️ **Limitations du plan gratuit** :
  - 750 heures/mois (suffisant pour 1 projet)
  - L'application s'endort après 15 min d'inactivité
  - Premier chargement lent (10-15s) après inactivité
  - 512 MB RAM

### 5️⃣ Variables d'Environnement (optionnel)

Cliquez sur **"Advanced"** et ajoutez :

| Key | Value |
|-----|-------|
| `PYTHON_VERSION` | `3.11.0` |
| `PYTHONIOENCODING` | `utf-8` |
| `FLASK_ENV` | `production` |

### 6️⃣ Déployer !

1. Cliquez **"Create Web Service"**
2. Render va :
   - ✅ Cloner votre repository GitHub
   - ✅ Installer les dépendances (2-3 minutes)
   - ✅ Démarrer l'application
3. Attendez que le statut devienne **"Live"** (vert)

---

## 🌐 Accéder à Votre Application

Une fois déployée, votre application sera accessible à :

```
https://sig-cadastral-burundi.onrender.com
```

(Le nom dépend de ce que vous avez choisi à l'étape 3)

---

## 🔄 Mises à Jour Automatiques

Render se synchronise automatiquement avec GitHub :

1. Faites vos modifications localement
2. Commitez et poussez sur GitHub :
   ```bash
   git add .
   git commit -m "Mise à jour de l'application"
   git push origin main
   ```
3. Render détecte le changement et redéploie automatiquement ! 🎉

---

## ⚙️ Configuration Avancée (optionnel)

### Utiliser render.yaml

Le fichier `render.yaml` à la racine du projet contient toute la configuration.
Render peut le détecter automatiquement pour un déploiement en un clic.

### Domaine Personnalisé

Sur le plan gratuit, vous pouvez :
- Utiliser un sous-domaine personnalisé : `votre-nom.onrender.com`
- Ajouter un domaine custom (nécessite plan payant)

---

## 🐛 Dépannage

### L'application ne démarre pas

1. Vérifiez les **logs** dans le dashboard Render
2. Vérifiez que `gunicorn` est dans `requirements.txt`
3. Vérifiez que `wsgi.py` est présent

### Erreur 502 Bad Gateway

- L'application prend du temps à démarrer (normal sur plan gratuit)
- Attendez 15-30 secondes et réessayez

### L'application s'endort

- C'est normal sur le plan gratuit après 15 min d'inactivité
- Utilisez un service comme **UptimeRobot** (gratuit) pour la maintenir active

---

## 📊 Limitations à Connaître

| Aspect | Plan Gratuit | Solution |
|--------|--------------|----------|
| Mise en veille | Après 15 min | UptimeRobot pour ping automatique |
| RAM | 512 MB | Optimiser le code / passer au plan payant |
| Builds | 90 secondes max | Code déjà optimisé ✅ |
| Données | Éphémères | Utiliser une base de données externe |

⚠️ **Important** : Sur le plan gratuit, les fichiers uploadés (rapports, etc.) sont perdus lors du redémarrage. 
Pour persister les données, utilisez :
- AWS S3 (gratuit jusqu'à 5GB)
- Cloudinary (images/documents)
- PostgreSQL externe (ElephantSQL gratuit)

---

## 🎯 Prochaines Étapes

1. ✅ Déployer sur Render.com
2. 🔗 Partager l'URL de votre application
3. 📱 Tester depuis mobile/tablette
4. 🌍 Utiliser pour des démos en ligne

---

## 📞 Support

- **Documentation Render** : https://render.com/docs
- **GitHub Repo** : https://github.com/ntaezekizo-design/GestionImmobilier
- **Plan Free Limits** : https://render.com/docs/free

---

**Créé le** : 4 décembre 2026  
**Version** : 1.0  
**Application** : SIG Cadastral Burundi v1.1
