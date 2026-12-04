#!/usr/bin/env python
"""
Extract translatable strings from templates and Python code
Run this after adding new strings with _() or {{ _(...) }}
"""

import os
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
TRANSLATIONS_DIR = PROJECT_ROOT / "translations"

# Common UI strings to extract
COMMON_STRINGS = {
    'fr': {
        'Dashboard': 'Tableau de Bord',
        'Parcelles': 'Parcelles',
        'Titres Fonciers': 'Titres Fonciers',
        'Propriétaires': 'Propriétaires',
        'Communes': 'Communes',
        'Provinces': 'Provinces',
        'Graphes': 'Graphes',
        'Analyse GNN': 'Analyse GNN',
        'Connaissance': 'Graphe de Connaissances',
        'Validation': 'Validation SHACL',
        'Fraudes': 'Fraudes Détectées',
        'Saisie': 'Saisie Données',
        'Rapports': 'Rapports',
        'Paramètres': 'Paramètres',
        'Déconnexion': 'Déconnexion',
        'Accueil': 'Accueil',
        'À Propos': 'À Propos',
        'Aide': 'Aide',
        'Retour': 'Retour',
        'Enregistrer': 'Enregistrer',
        'Annuler': 'Annuler',
        'Supprimer': 'Supprimer',
        'Modifier': 'Modifier',
        'Ajouter': 'Ajouter',
        'Chercher': 'Chercher',
        'Chargement...': 'Chargement...',
        'Erreur': 'Erreur',
        'Succès': 'Succès',
        'Avertissement': 'Avertissement',
        'Information': 'Information',
        'Oui': 'Oui',
        'Non': 'Non',
    },
    'rn': {
        'Dashboard': 'Dashiboari y\'Amakuru',
        'Parcelles': 'Ibibugu',
        'Titres Fonciers': 'Inyandiko z\'Umwinanzi',
        'Propriétaires': 'Abamwinanzi',
        'Communes': 'Komini',
        'Provinces': 'Intara',
        'Graphes': 'Igifuzo cy\'Ubwiyunge',
        'Analyse GNN': 'Iseseka ry\'Ubwiyunge',
        'Connaissance': 'Igifuzo c\'Ubwiyunge',
        'Validation': 'Kugenzura SHACL',
        'Fraudes': 'Ubuvuzi Bubakwe',
        'Saisie': 'Kugeneza Amakuru',
        'Rapports': 'Raporo',
        'Paramètres': 'Amahitamo',
        'Déconnexion': 'Gusohoka',
        'Accueil': 'Urugo',
        'À Propos': 'Kubyerekeye',
        'Aide': 'Ubwiyunge',
        'Retour': 'Kugaruka',
        'Enregistrer': 'Kubika',
        'Annuler': 'Kubuza',
        'Supprimer': 'Kusunika',
        'Modifier': 'Guhindura',
        'Ajouter': 'Kwiyongereza',
        'Chercher': 'Kubona',
        'Chargement...': 'Kugereka...',
        'Erreur': 'Ikosa',
        'Succès': 'Ibyakuwe',
        'Avertissement': 'Izasigira',
        'Information': 'Amakuru',
        'Oui': 'Ego',
        'Non': 'Oya',
    },
    'en': {
        'Dashboard': 'Dashboard',
        'Parcelles': 'Plots',
        'Titres Fonciers': 'Land Titles',
        'Propriétaires': 'Owners',
        'Communes': 'Districts',
        'Provinces': 'Provinces',
        'Graphes': 'Graphs',
        'Analyse GNN': 'GNN Analysis',
        'Connaissance': 'Knowledge Graph',
        'Validation': 'SHACL Validation',
        'Fraudes': 'Detected Frauds',
        'Saisie': 'Data Entry',
        'Rapports': 'Reports',
        'Paramètres': 'Settings',
        'Déconnexion': 'Logout',
        'Accueil': 'Home',
        'À Propos': 'About',
        'Aide': 'Help',
        'Retour': 'Back',
        'Enregistrer': 'Save',
        'Annuler': 'Cancel',
        'Supprimer': 'Delete',
        'Modifier': 'Edit',
        'Ajouter': 'Add',
        'Chercher': 'Search',
        'Chargement...': 'Loading...',
        'Erreur': 'Error',
        'Succès': 'Success',
        'Avertissement': 'Warning',
        'Information': 'Information',
        'Oui': 'Yes',
        'Non': 'No',
    }
}


def extract_from_templates(template_dir):
    """Extract _() strings from Jinja2 templates"""
    print("\n📄 Extracting from templates...")
    
    strings = set()
    template_path = template_dir
    
    if not template_path.exists():
        print(f"❌ Template directory not found: {template_path}")
        return strings
    
    # Pattern: {{ _('...') }} or {{ _("...") }}
    pattern = r'{{\s*_\((["\'])([^"\']+)\1\)\s*}}'
    
    for template_file in template_path.rglob("*.html"):
        try:
            with open(template_file, 'r', encoding='utf-8') as f:
                content = f.read()
                matches = re.findall(pattern, content)
                for match in matches:
                    strings.add(match[1])
            
            # Also find _('...') patterns
            pattern2 = r'\{{\s*_\(["\']([^"\']+)["\']\)\s*\}}'
            matches2 = re.findall(pattern2, content)
            strings.update(matches2)
            
        except Exception as e:
            print(f"⚠️  Error reading {template_file}: {e}")
    
    print(f"✅ Found {len(strings)} strings in templates")
    return strings


def extract_from_python(code_dir):
    """Extract _() strings from Python code"""
    print("\n🐍 Extracting from Python code...")
    
    strings = set()
    
    # Pattern: _('...') or _("...")
    pattern = r'_\((["\'])([^"\']+)\1\)'
    
    for py_file in code_dir.rglob("*.py"):
        # Skip venv, __pycache__
        if 'venv' in str(py_file) or '__pycache__' in str(py_file):
            continue
        
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
                matches = re.findall(pattern, content)
                for match in matches:
                    strings.add(match[1])
        except Exception as e:
            print(f"⚠️  Error reading {py_file}: {e}")
    
    print(f"✅ Found {len(strings)} strings in Python code")
    return strings


def update_po_file(po_file, strings, lang):
    """Update .po file with extracted strings"""
    print(f"\n📝 Updating {lang} .po file...")
    
    try:
        with open(po_file, 'r', encoding='utf-8') as f:
            po_content = f.read()
        
        # Count existing entries
        existing_count = po_content.count('msgid "')
        
        # Add new strings
        added = 0
        for string in sorted(strings):
            # Check if already exists
            if f'msgid "{string}"' not in po_content:
                # Add entry before closing
                entry = f'\nmsgid "{string}"\nmsgstr ""\n'
                po_content = po_content.rstrip() + entry
                added += 1
        
        with open(po_file, 'w', encoding='utf-8') as f:
            f.write(po_content)
        
        print(f"✅ Updated {lang}: {existing_count} existing, {added} new")
        
    except Exception as e:
        print(f"❌ Error updating {po_file}: {e}")


def main():
    print("=" * 70)
    print("🌍 SIG Cadastral Burundi - Extract Translatable Strings")
    print("=" * 70)
    
    # Extract from templates
    templates_dir = PROJECT_ROOT / "web" / "templates"
    template_strings = extract_from_templates(templates_dir)
    
    # Extract from Python code
    python_strings = extract_from_python(PROJECT_ROOT / "web")
    python_strings.update(extract_from_python(PROJECT_ROOT / "gestion_immobiliere"))
    
    # Combine all
    all_strings = template_strings.union(python_strings)
    
    print(f"\n📊 Total unique strings: {len(all_strings)}")
    
    # Update .po files
    languages = ['fr', 'rn', 'en']
    
    for lang in languages:
        po_file = TRANSLATIONS_DIR / lang / "LC_MESSAGES" / "messages.po"
        
        if po_file.exists():
            update_po_file(po_file, all_strings, lang)
        else:
            print(f"⚠️  PO file not found: {po_file}")
    
    print("\n" + "=" * 70)
    print("✅ Extraction complete!")
    print("=" * 70)
    print("\nNext steps:")
    print("1. Review extracted strings in translations/*/LC_MESSAGES/messages.po")
    print("2. Translate missing strings")
    print("3. Run: python compile_translations.py compile")
    print("=" * 70)


if __name__ == "__main__":
    main()
