"""
Internationalization (i18n) Configuration
Multi-language support: French (fr), Kirundi (rn), English (en)
"""

from flask import session, request
import logging

# Flask-Babel is optional — degrade gracefully if not installed
try:
    from flask_babel import Babel, gettext, ngettext, format_currency
    BABEL_AVAILABLE = True
except ImportError:
    BABEL_AVAILABLE = False
    # Provide no-op stubs so the rest of the code runs fine
    def gettext(s):   return s
    def ngettext(s, p, n): return s if n == 1 else p
    def format_currency(amount, *a, **kw): return str(amount)

logger = logging.getLogger(__name__)

# Supported languages
LANGUAGES = {
    'fr': {'name': 'Français', 'flag': '🇫🇷', 'native': 'Français'},
    'rn': {'name': 'Kirundi', 'flag': '🇧🇮', 'native': 'Ikinyarwanda'},
    'en': {'name': 'English', 'flag': '🇬🇧', 'native': 'English'}
}

DEFAULT_LANGUAGE = 'fr'
TIMEZONE = 'Africa/Bujumbura'


def get_locale():
    """Select the best language based on user preference or browser.
    Compatible with Flask-Babel 4.x (locale_selector parameter).
    """
    # Check session for user-selected language
    if 'language' in session:
        lang = session['language']
        if lang in LANGUAGES:
            return lang
    
    # Fall back to Accept-Language header
    return request.accept_languages.best_match(LANGUAGES.keys()) or DEFAULT_LANGUAGE


def init_babel(app):
    """Initialize Flask-Babel for the application.
    Uses Flask-Babel 4.x API: locale_selector passed to Babel().
    Falls back silently if flask_babel is not installed.
    """
    if BABEL_AVAILABLE:
        babel = Babel(app,
                      default_locale=DEFAULT_LANGUAGE,
                      default_timezone=TIMEZONE,
                      locale_selector=get_locale)
    else:
        logger.warning("flask_babel not installed — multi-language disabled, using French only.")
        babel = None

    @app.context_processor
    def inject_locale():
        """Inject get_locale and url_lang into every Jinja2 template context."""
        from flask import request as _req
        from urllib.parse import urlparse, urlencode, parse_qs, urlunparse

        def url_lang(lang_code):
            """Retourne l'URL courante avec le paramètre lang remplacé/ajouté.
            Fonctionne pour toutes les routes, y compris celles avec des params (ex: /graphes/nx/<nom>).
            """
            parsed = urlparse(_req.url)
            params = parse_qs(parsed.query, keep_blank_values=True)
            params['lang'] = [lang_code]
            # Aplatir le dict (parse_qs retourne des listes)
            flat = {k: v[0] for k, v in params.items()}
            new_query = urlencode(flat)
            new_url = urlunparse((
                parsed.scheme, parsed.netloc, parsed.path,
                parsed.params, new_query, ''
            ))
            return new_url

        return dict(get_locale=get_locale, url_lang=url_lang)

    return babel


def get_current_language():
    """Get current active language"""
    return session.get('language', DEFAULT_LANGUAGE)


def get_language_name(lang_code):
    """Get human-readable name for language"""
    return LANGUAGES.get(lang_code, {}).get('name', 'Unknown')


def format_burundi_currency(amount):
    """Format currency for Burundi (FBu - Francs Burundais)"""
    return format_currency(amount, 'BIF', locale=get_current_language())


# Translation string constants (for use in Python code)
CADASTRE_STRINGS = {
    'fr': {
        'parcelle': 'Parcelle',
        'titre_foncier': 'Titre Foncier',
        'proprietaire': 'Propriétaire',
        'commune': 'Commune',
        'province': 'Province',
        'superficie': 'Superficie',
        'valeur': 'Valeur',
        'mutation': 'Mutation',
        'usage': 'Usage',
        'date_enregistrement': 'Date d\'enregistrement',
        'statut': 'Statut',
        'actif': 'Actif',
        'transfere': 'Transféré',
        'CIN': 'Numéro CIN',
        'telephone': 'Téléphone',
        'email': 'Email',
    },
    'rn': {
        'parcelle': 'Igihugu',
        'titre_foncier': 'Inyandiko y\'Umwinanzi',
        'proprietaire': 'Umwinanzi',
        'commune': 'Komini',
        'province': 'Intara',
        'superficie': 'Ubunini bw\'Igihugu',
        'valeur': 'Agaciro',
        'mutation': 'Guhindura Umwinanzi',
        'usage': 'Ikintu cyakagenerwacu',
        'date_enregistrement': 'Itariki ry\'iyandikwa',
        'statut': 'Uko Ari',
        'actif': 'Irimo Gukora',
        'transfere': 'Waheruza',
        'CIN': 'Namba y\'UmwKenegihugu',
        'telephone': 'Telefoni',
        'email': 'Imeli',
    },
    'en': {
        'parcelle': 'Plot',
        'titre_foncier': 'Land Title',
        'proprietaire': 'Owner',
        'commune': 'District',
        'province': 'Province',
        'superficie': 'Area',
        'valeur': 'Value',
        'mutation': 'Mutation',
        'usage': 'Land Use',
        'date_enregistrement': 'Registration Date',
        'statut': 'Status',
        'actif': 'Active',
        'transfere': 'Transferred',
        'CIN': 'ID Number',
        'telephone': 'Phone',
        'email': 'Email',
    }
}


def get_cadastre_term(term_key):
    """Get cadastral term in current language"""
    lang = get_current_language()
    return CADASTRE_STRINGS.get(lang, CADASTRE_STRINGS['fr']).get(term_key, term_key)
