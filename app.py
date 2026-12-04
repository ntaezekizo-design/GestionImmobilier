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

from flask import Flask
from flask_caching import Cache
from gestion_immobiliere.i18n import init_babel
from web.routes import register_routes
from web.routes_saisie import register_saisie_routes
from web.routes_graphes import register_graphes_routes
from web.routes_connaissance import register_connaissance_routes
from web.routes_graphes_nx import register_graphes_nx_routes
from web.routes_gnn import register_gnn_routes
from web.routes_i18n import register_i18n_routes
from web.routes_export import register_export_routes

# ── Application ──────────────────────────────────────────────────────────────
app = Flask(
    __name__,
    template_folder="web/templates",
    static_folder="web/static",
)
app.secret_key = "cadastre-ens-eze-2026"

app.config["CACHE_TYPE"]             = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"]  = 300
app.config["BABEL_DEFAULT_LOCALE"]   = "fr"
app.config["BABEL_DEFAULT_TIMEZONE"] = "Africa/Bujumbura"
cache = Cache(app)

# Initialize Flask-Babel for multi-language support
babel = init_babel(app)

register_routes(app, cache)
register_saisie_routes(app, cache)
register_graphes_routes(app, cache)
register_connaissance_routes(app, cache)
register_graphes_nx_routes(app, cache)
register_gnn_routes(app, cache)
register_i18n_routes(app)
register_export_routes(app)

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
