#!/usr/bin/env python
"""
Script to manage translations for SIG Cadastral Burundi
Compile .po files to .mo files for Flask-Babel
"""

import os
import sys
from pathlib import Path

try:
    from babel.messages import pofile, mofile
except ImportError:
    print("⚠️  Babel not installed. Run: pip install babel")
    sys.exit(1)

PROJECT_ROOT = Path(__file__).parent
TRANSLATIONS_DIR = PROJECT_ROOT / "translations"

def compile_translations():
    """Compile .po files to .mo files using Babel library"""
    print("🌍 Compiling translations...")
    
    if not TRANSLATIONS_DIR.exists():
        print(f"❌ Translations directory not found: {TRANSLATIONS_DIR}")
        return False
    
    languages = ['fr', 'rn', 'en']
    all_success = True
    
    for lang in languages:
        po_file = TRANSLATIONS_DIR / lang / "LC_MESSAGES" / "messages.po"
        mo_file = TRANSLATIONS_DIR / lang / "LC_MESSAGES" / "messages.mo"
        
        if not po_file.exists():
            print(f"⚠️  PO file not found: {po_file}")
            continue
        
        try:
            # Create directory if needed
            mo_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Compile using Babel
            with open(po_file, 'rb') as f:
                catalog = pofile.read_po(f, locale=lang)
            
            with open(mo_file, 'wb') as f:
                mofile.write_mo(f, catalog)
            
            print(f"✅ Compiled {lang}: {mo_file}")
        except Exception as e:
            print(f"❌ Error compiling {lang}: {e}")
            import traceback
            traceback.print_exc()
            all_success = False
    
    return all_success


def extract_translations():
    """Extract translatable strings from code and templates"""
    print("\n📝 Extracting translatable strings...")
    
    try:
        # Note: This would require pybabel CLI
        # For now, we'll document the manual process
        print("⚠️  To extract strings, run:")
        print("   pybabel extract -F babel.cfg -o messages.pot .")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def init_translations():
    """Initialize translation files for new languages"""
    print("\n🆕 Initializing translations...")
    
    try:
        # Note: This would require pybabel CLI
        print("⚠️  To initialize new language (e.g., Swahili 'sw'), run:")
        print("   pybabel init -i messages.pot -d translations -l sw")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Main function"""
    print("=" * 70)
    print("🌍 SIG Cadastral Burundi - Translation Manager")
    print("=" * 70)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "compile":
            success = compile_translations()
        elif command == "extract":
            success = extract_translations()
        elif command == "init":
            success = init_translations()
        else:
            print(f"❌ Unknown command: {command}")
            print("Available commands: compile, extract, init")
            return False
    else:
        # Default: compile
        success = compile_translations()
    
    print("\n" + "=" * 70)
    if success:
        print("✅ Translation task completed successfully!")
    else:
        print("⚠️  Some tasks may have failed. Check output above.")
    print("=" * 70)
    
    return success


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
