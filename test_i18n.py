#!/usr/bin/env python
"""
Test Flask-Babel i18n functionality
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from app import app
from gestion_immobiliere.i18n import LANGUAGES, get_current_language
from flask_babel import gettext as _

def test_i18n():
    """Test internationalization setup"""
    
    print("=" * 70)
    print("🌍 Testing SIG Cadastral Burundi i18n")
    print("=" * 70)
    
    # Test app context
    with app.app_context():
        print("\n1️⃣ Language Configuration")
        print("-" * 70)
        print(f"Supported languages: {list(LANGUAGES.keys())}")
        for lang_code, lang_info in LANGUAGES.items():
            print(f"  {lang_info['flag']} {lang_code}: {lang_info['name']}")
        
        print("\n2️⃣ Default Language")
        print("-" * 70)
        default_lang = app.config.get('BABEL_DEFAULT_LOCALE', 'fr')
        print(f"Default locale: {default_lang}")
        print(f"Default timezone: {app.config.get('BABEL_DEFAULT_TIMEZONE', 'UTC')}")
        
        print("\n3️⃣ Translation Files")
        print("-" * 70)
        translations_dir = Path(__file__).parent / "translations"
        for lang in LANGUAGES.keys():
            mo_file = translations_dir / lang / "LC_MESSAGES" / "messages.mo"
            po_file = translations_dir / lang / "LC_MESSAGES" / "messages.po"
            
            mo_exists = "✅" if mo_file.exists() else "❌"
            po_exists = "✅" if po_file.exists() else "❌"
            
            print(f"  {lang}:")
            print(f"    .po file: {po_exists} {po_file}")
            print(f"    .mo file: {mo_exists} {mo_file}")
        
        print("\n4️⃣ Test Translations (French context)")
        print("-" * 70)
        test_strings = [
            'Dashboard',
            'Parcelles',
            'Titres Fonciers',
            'Propriétaires',
            'Chercher',
            'Enregistrer'
        ]
        
        for string in test_strings:
            translated = _(string)
            print(f"  '{string}' → '{translated}'")
    
    print("\n5️⃣ Routes Available")
    print("-" * 70)
    print("  GET /lang/<lang>           - Switch language")
    print("  GET /api/language          - Get current language (JSON)")
    print("  GET /api/languages         - List all languages (JSON)")
    print("  GET /?lang=rn              - Use ?lang=XX parameter in any route")
    
    print("\n6️⃣ Testing Flask Test Client")
    print("-" * 70)
    client = app.test_client()
    
    # Test language endpoint
    response = client.get('/api/languages')
    if response.status_code == 200:
        print(f"  ✅ /api/languages: {response.status_code}")
        print(f"     Data: {response.get_json()}")
    else:
        print(f"  ❌ /api/languages: {response.status_code}")
    
    # Test current language endpoint
    response = client.get('/api/language')
    if response.status_code == 200:
        print(f"  ✅ /api/language: {response.status_code}")
        data = response.get_json()
        print(f"     Current: {data.get('current')}")
    else:
        print(f"  ❌ /api/language: {response.status_code}")
    
    print("\n" + "=" * 70)
    print("✅ i18n Test Complete!")
    print("=" * 70)
    print("\nNext: Run the app with:")
    print("  python app.py")
    print("\nThen visit:")
    print("  http://127.0.0.1:5000/?lang=fr    (Français)")
    print("  http://127.0.0.1:5000/?lang=rn    (Kirundi)")
    print("  http://127.0.0.1:5000/?lang=en    (English)")
    print("=" * 70)


if __name__ == "__main__":
    test_i18n()
