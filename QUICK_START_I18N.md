# 🌍 Quick Start - Multi-Language Support
## SIG Cadastral Burundi v1.1

**Status** : ✅ **Multi-language support is now active!**

Languages supported:
- 🇫🇷 **Français** (French) - Default
- 🇧🇮 **Ikinyarwanda** (Kirundi) - Burundi National Language
- 🇬🇧 **English** (English) - International Access

---

## 🚀 Getting Started

### 1. Start the Application

```bash
python app.py
```

### 2. Access in Different Languages

| Language | URL |
|----------|-----|
| Français | `http://127.0.0.1:5000/?lang=fr` |
| Ikinyarwanda | `http://127.0.0.1:5000/?lang=rn` |
| English | `http://127.0.0.1:5000/?lang=en` |

### 3. Switch Languages via UI

Look for the **language selector** (flag icon) in the topbar/navbar. Click to choose your language.

---

## 📋 What's Translated

✅ **Implemented** (45+ common UI strings):
- Navigation menu items (Dashboard, Parcelles, Titres, etc.)
- Buttons (Save, Cancel, Delete, Edit, Add, Search)
- Status messages (Loading, Error, Success, Warning)
- Common labels (Date, Status, Value, Area, Owner)
- Form labels

⏳ **Partial** (Specific features will need translation):
- Dynamic content (data-driven strings)
- Error messages from backend
- Report titles and labels

---

## 📝 Adding New Translatable Strings

### In Templates (Jinja2)

```html
<!-- Wrap strings with _() function -->
<h1>{{ _('Welcome') }}</h1>
<button>{{ _('Save') }}</button>
<p>{{ _('No data available') }}</p>
```

### In Python Code

```python
from flask_babel import gettext as _

message = _('File saved successfully')
alert = _('An error occurred')
```

### Then Extract & Translate

```bash
# 1. Extract new strings
python extract_translations.py

# 2. Edit translation files
# translations/rn/LC_MESSAGES/messages.po  (add Kirundi)
# translations/en/LC_MESSAGES/messages.po  (add English)

# 3. Compile translations
python compile_translations.py compile
```

---

## 🔄 Workflow Example

### Add "Export PDF" to templates

**File: `web/templates/dashboard.html`**
```html
<button class="btn btn-primary">{{ _('Export PDF') }}</button>
```

### Extract

```bash
python extract_translations.py
# Output: "Found X strings in templates..."
```

### Add translations

**Edit: `translations/rn/LC_MESSAGES/messages.po`**
```po
msgid "Export PDF"
msgstr "Kurodonga PDF"
```

**Edit: `translations/en/LC_MESSAGES/messages.po`**
```po
msgid "Export PDF"
msgstr "Download PDF"
```

### Compile

```bash
python compile_translations.py compile
```

### Test

Visit `http://127.0.0.1:5000/?lang=rn` and see "Kurodonga PDF"

---

## 🧭 Routes & APIs

### Language Selection Routes

```
GET /lang/<lang>              Switch to language and redirect
                              Example: /lang/rn → Kirundi

GET /?lang=rn                 Parameter-based switching
                              Works on any page

GET /api/languages            Get all available languages (JSON)

GET /api/language             Get current language info (JSON)
```

### Example JSON Response

```bash
$ curl http://127.0.0.1:5000/api/language
{
  "current": "fr",
  "language_name": "Français",
  "languages": {
    "fr": {"flag": "🇫🇷", "name": "Français"},
    "rn": {"flag": "🇧🇮", "name": "Kirundi"},
    "en": {"flag": "🇬🇧", "name": "English"}
  }
}
```

---

## 📂 File Structure

```
GestionImmobiliere/
├── translations/
│   ├── fr/LC_MESSAGES/
│   │   ├── messages.po       # French strings
│   │   └── messages.mo       # Compiled (binary)
│   ├── rn/LC_MESSAGES/
│   │   ├── messages.po       # Kirundi strings
│   │   └── messages.mo
│   └── en/LC_MESSAGES/
│       ├── messages.po       # English strings
│       └── messages.mo
├── babel.cfg                 # Babel configuration
├── gestion_immobiliere/
│   └── i18n.py              # i18n setup
├── web/
│   ├── routes_i18n.py       # Language routes
│   ├── i18n_helpers.py      # Helper functions
│   └── templates/
│       └── language_selector.html  # Language picker
└── compile_translations.py   # Compile .po → .mo
└── extract_translations.py   # Extract strings
```

---

## 🎯 Language Glossary

### Common Cadastral Terms

| English | Français | Ikinyarwanda |
|---------|----------|--------------|
| Plot | Parcelle | Igihugu |
| Land Title | Titre Foncier | Inyandiko y'Umwinanzi |
| Owner | Propriétaire | Umwinanzi |
| District | Commune | Komini |
| Province | Province | Intara |
| Area | Superficie | Ubunini bw'Igihugu |
| Value | Valeur | Agaciro |
| Mutation | Mutation | Guhindura Umwinanzi |
| Validation | Validation | Kugenzura |
| Fraud | Fraude | Ubuvuzi |

---

## 🧪 Testing

### Test Script

```bash
python test_i18n.py
```

Output:
```
✅ Language Configuration: fr, rn, en
✅ Translation Files: 3 .po, 3 .mo
✅ Routes: /lang/<lang>, /api/language, /api/languages
✅ Sample Translations: Dashboard, Parcelles, etc.
```

### Manual Testing

1. Visit `http://127.0.0.1:5000/?lang=fr` → See French
2. Visit `http://127.0.0.1:5000/?lang=rn` → See Kirundi
3. Click language selector in navbar
4. Refresh page → Language persists (saved in session)

---

## 🐛 Troubleshooting

### Translations Not Showing

```bash
# 1. Recompile
python compile_translations.py compile

# 2. Restart app
python app.py

# 3. Clear browser cache (Ctrl+Shift+Delete)
```

### New Strings Not Appearing

```bash
# 1. Extract
python extract_translations.py

# 2. Update translation files
# Edit translations/*/LC_MESSAGES/messages.po

# 3. Compile
python compile_translations.py compile

# 4. Restart app
```

### "Template not found" after adding i18n

Make sure all templates include `lang` parameter:

```html
<!-- Wrong -->
<a href="{{ url_for('dashboard') }}">Home</a>

<!-- Right -->
<a href="{{ url_for('dashboard', _external=False) }}?lang={{ get_locale() }}">Home</a>

<!-- Or use language_selector component -->
{% include "language_selector.html" %}
```

---

## 📚 More Information

- **Full Guide**: `I18N_USAGE_GUIDE.md`
- **i18n Module**: `gestion_immobiliere/i18n.py`
- **Route Handlers**: `web/routes_i18n.py`
- **Helper Functions**: `web/i18n_helpers.py`
- **Language Selector**: `web/templates/language_selector.html`

---

## ✅ Checklist for Production

- [ ] All UI strings wrapped with `_()` or `{{ _(...) }}`
- [ ] Extract strings: `python extract_translations.py`
- [ ] Translate all strings in `translations/*/LC_MESSAGES/messages.po`
- [ ] Compile translations: `python compile_translations.py compile`
- [ ] Test all 3 languages: `/?lang=fr`, `/?lang=rn`, `/?lang=en`
- [ ] Language selector visible in navbar
- [ ] Session persistence working (language saved across pages)
- [ ] Datetime/currency formatting in correct locale
- [ ] Deploy with updated translation files

---

**Version**: 1.1  
**Last Updated**: December 2026  
**Status**: ✅ Ready for Production

Enjoy multi-language support! 🌍
