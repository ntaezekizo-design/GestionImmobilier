"""
Routes for language switching and i18n features
"""

from flask import Blueprint, request, redirect, url_for, session, jsonify, g
from flask_babel import get_locale
from gestion_immobiliere.i18n import LANGUAGES, DEFAULT_LANGUAGE

# Create blueprint
i18n_bp = Blueprint('i18n', __name__)


def select_language_from_request():
    """Select language from request parameters"""
    # Check URL parameter
    lang = request.args.get('lang')
    if lang in LANGUAGES:
        session['language'] = lang
        g.language = lang
        return lang
    
    # Check session
    if 'language' in session and session['language'] in LANGUAGES:
        g.language = session['language']
        return session['language']
    
    # Check browser preference
    best_match = request.accept_languages.best_match(LANGUAGES.keys())
    if best_match:
        g.language = best_match
        return best_match
    
    # Default
    g.language = DEFAULT_LANGUAGE
    return DEFAULT_LANGUAGE


@i18n_bp.before_request
def before_request():
    """Select language before each request"""
    select_language_from_request()


@i18n_bp.route('/lang/<lang>')
def set_language(lang):
    """Set language and redirect back to referrer"""
    if lang in LANGUAGES:
        session['language'] = lang
    
    # Redirect to referrer or home
    referrer = request.referrer or url_for('dashboard')
    
    # Remove old lang parameter if exists
    if '?lang=' in referrer:
        referrer = referrer.split('?lang=')[0]
    elif '&lang=' in referrer:
        referrer = referrer.split('&lang=')[0]
    
    # Add lang parameter to URL
    if '?' in referrer:
        referrer += f'&lang={lang}'
    else:
        referrer += f'?lang={lang}'
    
    return redirect(referrer)


@i18n_bp.route('/api/language')
def get_current_language():
    """Get current language info (JSON)"""
    current_lang = session.get('language', DEFAULT_LANGUAGE)
    
    return jsonify({
        'current': current_lang,
        'languages': LANGUAGES,
        'language_name': LANGUAGES.get(current_lang, {}).get('name', current_lang)
    })


@i18n_bp.route('/api/languages')
def list_languages():
    """Get list of all available languages"""
    return jsonify(LANGUAGES)


def register_i18n_routes(app):
    """Register i18n blueprint"""
    app.register_blueprint(i18n_bp)
    
    # Register before_request handler
    @app.before_request
    def before_request():
        select_language_from_request()
