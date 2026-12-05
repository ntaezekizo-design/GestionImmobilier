"""
Application web Flask – Gestion Immobilière et Cadastrale
Point d'entrée principal.

Lancer :  python app.py
Accès  :  http://127.0.0.1:5000
"""

import sys
import os
# Force UTF-8 sur Windows pour éviter les erreurs d'encodage
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    os.environ["PYTHONIOENCODING"] = "utf-8"
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from flask import Flask, redirect, url_for, request as flask_request, abort, render_template
from flask_caching import Cache
from flask_login import current_user
from gestion_immobiliere.i18n import init_babel
from gestion_immobiliere.auth import init_auth
from web.routes import register_routes
from web.routes_saisie import register_saisie_routes
from web.routes_graphes import register_graphes_routes
from web.routes_connaissance import register_connaissance_routes
from web.routes_graphes_nx import register_graphes_nx_routes
from web.routes_gnn import register_gnn_routes
from web.routes_i18n import register_i18n_routes
from web.routes_export import register_export_routes
from web.routes_auth import register_auth_routes

# ── Application ──────────────────────────────────────────────────────────────
app = Flask(
    __name__,
    template_folder="web/templates",
    static_folder="web/static",
)
app.secret_key = "cadastre-ens-eze-2026-sig-bi"

app.config["CACHE_TYPE"]             = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"]  = 300
app.config["BABEL_DEFAULT_LOCALE"]   = "fr"
app.config["BABEL_DEFAULT_TIMEZONE"] = "Africa/Bujumbura"
cache = Cache(app)

# Initialize Flask-Babel for multi-language support
babel = init_babel(app)

# Initialize Flask-Login
init_auth(app)

# ── Enregistrement des routes ─────────────────────────────────────────────────
register_auth_routes(app)       # /auth/login, /auth/logout, etc.
register_routes(app, cache)
register_saisie_routes(app, cache)
register_graphes_routes(app, cache)
register_connaissance_routes(app, cache)
register_graphes_nx_routes(app, cache)
register_gnn_routes(app, cache)
register_i18n_routes(app)
register_export_routes(app)

# ── Protection globale des routes ────────────────────────────────────────────
# Routes entièrement publiques (sans connexion)
ROUTES_PUBLIQUES = {"auth.login", "auth.logout", "static"}

# Routes réservées aux admins
ROUTES_ADMIN = {
    # Saisie de données
    "saisie", "saisie_parcelle", "saisie_titre",
    "saisie_proprietaire", "saisie_mutation", "saisie_acte",
    # Validation & analyse sensible
    "validation", "api_valider",
    "chevauchements",
    "ia",
    "indicateurs",
    # Recharge du graphe
    "admin_recharger",
    # Exports
    "export.export_pdf_parcelle", "export.export_pdf_all_parcelles",
    "export.export_excel_parcelles", "export.export_excel_titres",
    "export.export_excel_proprietaires",
    "export.export_gis_geojson_parcelles", "export.export_gis_shapefile_parcelles",
    "export.export_gis_kml_parcelles", "export.list_export_formats",
}

@app.before_request
def verifier_authentification():
    endpoint = flask_request.endpoint

    # 1. Laisser passer les routes publiques et fichiers statiques
    if not endpoint or endpoint in ROUTES_PUBLIQUES or endpoint.startswith("static"):
        return

    # 2. Rediriger vers login si non connecté
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login", next=flask_request.url))

    # 3. Bloquer les routes admin pour les non-admins
    if endpoint in ROUTES_ADMIN and not current_user.is_admin:
        abort(403)


# ── Gestionnaire d'erreurs ────────────────────────────────────────────────────
@app.errorhandler(403)
def erreur_403(e):
    return render_template("403.html"), 403


@app.errorhandler(404)
def erreur_404(e):
    return render_template("403.html"), 404

if __name__ == "__main__":
    print("\n╔══════════════════════════════════════════════════╗")
    print("║   Gestion Immobilière & Cadastrale – Web App    ║")
    print("║   http://127.0.0.1:5000                         ║")
    print("╚══════════════════════════════════════════════════╝\n")
    # use_reloader=False évite le crash au rechargement automatique
    # En production (Render), utiliser le port de l'environnement
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") != "production"
    app.run(debug=debug, host="0.0.0.0", port=port, use_reloader=False)
