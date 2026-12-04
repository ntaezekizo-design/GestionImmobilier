# 🌍 Guide Internationalization (i18n)
## SIG Cadastral Burundi - Multi-language Support

**Langues supportées** :
- 🇫🇷 Français (fr) - Défaut
- 🇧🇮 Kirundi/Ikinyarwanda (rn)
- 🇬🇧 English (en)

---

## 📋 TABLE DES MATIÈRES

1. [Installation & Setup](#installation)
2. [Utilisation dans Templates](#templates)
3. [Utilisation dans Code Python](#python)
4. [Gestion des Traductions](#translations)
5. [Workflow Complet](#workflow)

---

## <a name="installation"></a>🚀 Installation & Setup

### 1. Installer les dépendances

```bash
pip install Flask-Babel==4.0.0 babel==2.14.0
```

### 2. Vérifier la configuration

Fichier `app.py` doit contenir :
```python
from gestion_immobiliere.i18n import init_babel

app.config["BABEL_DEFAULT_LOCALE"] = "fr"
app.config["BABEL_DEFAULT_TIMEZONE"] = "Africa/Bujumbura"

babel = init_babel(app)
```

### 3. Structure des répertoires

```
GestionImmobiliere/
├── translations/
│   ├── fr/LC_MESSAGES/
│   │   ├── messages.po     # Traductions Français
│   │   └── messages.mo     # Compilé
│   ├── rn/LC_MESSAGES/
│   │   ├── messages.po     # Traductions Kirundi
│   │   └── messages.mo     # Compilé
│   └── en/LC_MESSAGES/
│       ├── messages.po     # Traductions Anglais
│       └── messages.mo     # Compilé
├── babel.cfg               # Config extraction
├── compile_translations.py # Script compilation
└── web/templates/
    ├── language_selector.html  # Sélecteur langue
    └── base.html               # Template principal
```

---

## <a name="templates"></a>📄 Utilisation dans Templates Jinja2

### Syntaxe de base

```html
<!-- Simple string -->
<h1>{{ _('Bienvenue') }}</h1>

<!-- String with variable -->
<p>{{ _('Nombre de parcelles : %(count)s', count=100) }}</p>

<!-- Pluralization -->
<p>{{ _n('parcelle', 'parcelles', count) }}</p>

<!-- Date formatting -->
<p>{{ format_date_i18n(date_obj) }}</p>

<!-- Currency formatting -->
<p>{{ format_currency_i18n(1000) }}</p>  <!-- Output: 1 000 FBu -->
```

### Exemple complet dans template

```html
{% extends "base.html" %}

{% block title %}{{ _('Tableau de Bord') }}{% endblock %}

{% block content %}
<div class="container">
  <h1>{{ _('Gestion Cadastrale') }}</h1>
  
  <div class="stats">
    <div class="stat-card">
      <div class="label">{{ _('Parcelles') }}</div>
      <div class="value">{{ parcelles_count }}</div>
    </div>
    
    <div class="stat-card">
      <div class="label">{{ _('Titres Fonciers') }}</div>
      <div class="value">{{ titres_count }}</div>
    </div>
    
    <div class="stat-card">
      <div class="label">{{ _('Propriétaires') }}</div>
      <div class="value">{{ proprio_count }}</div>
    </div>
  </div>
  
  <!-- Language info -->
  <p>{{ _('Langue actuelle') }}: <strong>{{ LANGUAGES[get_locale()].name }}</strong></p>
  
  <!-- Pluralization example -->
  <p>
    {% if parcelles_count == 1 %}
      {{ _n('Une parcelle', '%(num)d parcelles', parcelles_count) }}
    {% else %}
      {{ _n('Une parcelle', '%(num)d parcelles', parcelles_count) % {'num': parcelles_count} }}
    {% endif %}
  </p>
</div>
{% endblock %}
```

### Afficher le sélecteur de langue

```html
<!-- Dans le topbar ou header -->
{% include "language_selector.html" %}
```

---

## <a name="python"></a>🐍 Utilisation dans Code Python

### Dans les routes Flask

```python
from flask import render_template_string
from flask_babel import gettext as _
from web.i18n_helpers import _n, format_currency_i18n

@app.route('/dashboard')
def dashboard():
    parcelles = get_parcelles()
    
    # Translate in Python
    title = _('Tableau de Bord')
    message = _('Nombre de parcelles : %(count)d', count=len(parcelles))
    
    # Pluralization
    plural_msg = _n('parcelle', 'parcelles', len(parcelles))
    
    # Currency
    total_value = format_currency_i18n(sum(p.valeur for p in parcelles))
    
    return render_template('dashboard.html',
        title=title,
        message=message,
        parcelles=parcelles,
        total_value=total_value
    )
```

### Dans les modèles (Python)

```python
from flask_babel import gettext as _
from gestion_immobiliere.donnees.graphe import GrapheCadastral

class Parcelle:
    def __init__(self, id, usage):
        self.id = id
        self.usage = usage
    
    def get_usage_label(self):
        """Get translated usage label"""
        usage_map = {
            'residentiel': _('Résidentiel'),
            'agricole': _('Agricole'),
            'commercial': _('Commercial'),
        }
        return usage_map.get(self.usage.lower(), self.usage)
```

### Dans les fichiers de données

```python
from web.i18n_helpers import translate_cadastre_data

# Translate data before returning to template
data = {
    'usage': 'Résidentiel',
    'statut': 'Actif',
    'valeur': 500000
}

translated_data = translate_cadastre_data(data)
# Result: usage translates to current language
```

---

## <a name="translations"></a>🔄 Gestion des Traductions

### 1. Extraire les strings translatable

```bash
# Extract from code and templates
python compile_translations.py extract
```

Crée `messages.pot` (template)

### 2. Initialiser les fichiers .po

```bash
# Initialize for new language (e.g., Swahili)
pybabel init -i messages.pot -d translations -l sw
```

### 3. Mettre à jour les traductions existantes

```bash
# Update French translation
pybabel update -i messages.pot -d translations -l fr

# Update Kirundi
pybabel update -i messages.pot -d translations -l rn

# Update English
pybabel update -i messages.pot -d translations -l en
```

### 4. Compiler les traductions

```bash
# Compile all languages
python compile_translations.py compile

# Or manually
pybabel compile -f -i translations/fr/LC_MESSAGES/messages.po -o translations/fr/LC_MESSAGES/messages.mo
```

---

## <a name="workflow"></a>🔄 Workflow Complet

### Ajouter une nouvelle string translatable

**Étape 1** : Ajouter la string dans le code

```html
<!-- Template -->
<button>{{ _('Télécharger PDF') }}</button>
```

```python
# Python code
message = _('Fichier créé avec succès')
```

**Étape 2** : Extraire

```bash
python compile_translations.py extract
```

**Étape 3** : Mettre à jour les fichiers .po

```bash
pybabel update -i messages.pot -d translations -l fr
pybabel update -i messages.pot -d translations -l rn
pybabel update -i messages.pot -d translations -l en
```

**Étape 4** : Traduire dans les fichiers .po

Ouvrir `translations/rn/LC_MESSAGES/messages.po` et ajouter :

```po
msgid "Télécharger PDF"
msgstr "Kurodonga PDF"

msgid "Fichier créé avec succès"
msgstr "Inyandiko yateguwe neza"
```

**Étape 5** : Compiler

```bash
python compile_translations.py compile
```

**Étape 6** : Tester

Allez à `/?lang=rn` pour voir en Kirundi

---

## 🧪 Testing Multi-language

### URLs de test

```
http://127.0.0.1:5000/?lang=fr    # Français (défaut)
http://127.0.0.1:5000/?lang=rn    # Kirundi
http://127.0.0.1:5000/?lang=en    # English
```

### Vérifier les traductions

```bash
# List all strings in a language
msgfmt -c -v translations/rn/LC_MESSAGES/messages.po

# Check coverage
msgfmt --statistics translations/rn/LC_MESSAGES/messages.po
```

---

## 📚 Format des fichiers .po

Structure d'un fichier .po :

```po
# Comment
msgid "String en Français"
msgstr "Traduction"

# Avec contexte
msgctxt "noun"
msgid "file"
msgstr "fichier"

# Pluralization
msgid "Un parcelle"
msgid_plural "%d parcelles"
msgstr[0] "Un igihugu"
msgstr[1] "%d ibibugu"
```

---

## 🌍 Ressources Kirundi

### Glossaire Cadastral (Français → Kirundi)

```
Parcelle          → Igihugu
Titre Foncier     → Inyandiko y'Umwinanzi
Propriétaire      → Umwinanzi
Mutation          → Guhindura Umwinanzi
Communes          → Komini
Province          → Intara
Superficie        → Ubunini bw'Igihugu
Valeur            → Agaciro
CIN               → Namba y'Umwenekandarigihugu
Enregistrement    → Iyandikwa
Statut            → Uko Ari / Kimwe
Actif             → Irimo Gukora
Inactif           → Itakira Gukora
Chevauchement     → Kutagana Neza
Validation        → Kugenzura
Fraude            → Ubuvuzi
```

---

## ⚙️ Configuration Avancée

### Changer la langue par défaut

Éditer `gestion_immobiliere/i18n.py` :

```python
DEFAULT_LANGUAGE = 'rn'  # Kirundi par défaut
```

### Ajouter un timezone personnalisé

```python
# app.py
app.config["BABEL_DEFAULT_TIMEZONE"] = "Africa/Kigali"  # or any pytz timezone
```

### Désactiver une langue

```python
LANGUAGES = {
    'fr': {'name': 'Français', ...},
    # 'rn': ...,  # Commented out
    'en': {'name': 'English', ...},
}
```

---

## 🚨 Troubleshooting

### Traductions ne s'affichent pas

```bash
# 1. Vérifier les fichiers .mo existent
ls translations/*/LC_MESSAGES/messages.mo

# 2. Recompiler
python compile_translations.py compile

# 3. Redémarrer l'app
python app.py
```

### Erreur : "Babel not found"

```bash
pip install Flask-Babel==4.0.0
```

### Strings non-extraites

Vérifier qu'elles utilisent `_()` ou `{{ _(...) }}` dans Jinja2

---

## 📖 Références

- [Flask-Babel Documentation](https://flask-babel.pocoo.org/)
- [Babel Documentation](https://babel.pocoo.org/)
- [GNU Gettext Format](https://www.gnu.org/software/gettext/manual/gettext.html#PO-Files)
- [PyTZ Timezones](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)

---

## ✅ Checklist Implementation

- [ ] Flask-Babel installed
- [ ] `gestion_immobiliere/i18n.py` created
- [ ] `babel.cfg` configuration file created
- [ ] Translation files `.po` created for fr, rn, en
- [ ] Translation files compiled to `.mo`
- [ ] Language selector in templates
- [ ] `_()` added to all translatable strings
- [ ] Routes updated with i18n context
- [ ] Test language switching (?lang=rn)
- [ ] Deploy and verify on production

---

© 2026 — ENS EZE | SIG Cadastral Burundi | Multilingual Support v1.1
