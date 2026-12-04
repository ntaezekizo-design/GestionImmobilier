"""
i18n Helper functions for Flask routes
Utilities for translating strings in Python code
"""

from flask_babel import gettext, ngettext, format_date, format_datetime, format_currency
from flask import request, session
from gestion_immobiliere.i18n import LANGUAGES, DEFAULT_LANGUAGE, get_current_language

def get_current_locale():
    """Get current locale code (fr, rn, en)"""
    return get_current_language()


def get_all_languages():
    """Get all available languages with metadata"""
    return LANGUAGES


def _(message):
    """Shortcut for gettext()"""
    return gettext(message)


def _n(singular, plural, n):
    """Shortcut for ngettext() - pluralization"""
    return ngettext(singular, plural, n)


def format_date_i18n(date_obj, format='medium'):
    """Format date according to current locale"""
    return format_date(date_obj, format=format, locale=get_current_locale())


def format_datetime_i18n(dt_obj, format='medium'):
    """Format datetime according to current locale"""
    return format_datetime(dt_obj, format=format, locale=get_current_locale())


def format_currency_i18n(amount, currency='BIF'):
    """Format currency according to current locale (Burundi Francs by default)"""
    return format_currency(amount, currency, locale=get_current_locale())


def translate_cadastre_data(data_dict):
    """
    Translate cadastral data labels
    Example: {'usage': 'Résidentiel'} → {'usage': gettext('Résidentiel')}
    """
    # Map of common cadastral values to translation keys
    translation_map = {
        'usage': {
            'résidentiel': _('Résidentiel'),
            'agricole': _('Agricole'),
            'commercial': _('Commercial'),
            'industriel': _('Industriel'),
            'mixte': _('Mixte'),
        },
        'statut': {
            'actif': _('Actif'),
            'inactif': _('Inactif'),
            'transféré': _('Transféré'),
            'suspendu': _('Suspendu'),
        }
    }
    
    translated = {}
    for key, value in data_dict.items():
        if key in translation_map and isinstance(value, str):
            value_lower = value.lower()
            if value_lower in translation_map[key]:
                translated[key] = translation_map[key][value_lower]
            else:
                translated[key] = value
        else:
            translated[key] = value
    
    return translated


def get_language_name(lang_code):
    """Get human-readable language name"""
    lang_info = LANGUAGES.get(lang_code, {})
    return lang_info.get('name', lang_code)


def get_language_flag(lang_code):
    """Get flag emoji for language"""
    lang_info = LANGUAGES.get(lang_code, {})
    return lang_info.get('flag', '🏳️')


def context_i18n(context=None):
    """
    Add i18n context to Flask template rendering
    Returns dict with common i18n utilities for templates
    """
    if context is None:
        context = {}
    
    context.update({
        '_': gettext,
        '_n': ngettext,
        'get_locale': get_current_locale,
        'LANGUAGES': LANGUAGES,
        'current_language': get_current_locale(),
        'format_date_i18n': format_date_i18n,
        'format_datetime_i18n': format_datetime_i18n,
        'format_currency_i18n': format_currency_i18n,
    })
    
    return context
