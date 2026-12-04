"""
WSGI entry point pour le déploiement sur Render.com
"""
import sys
import os

# Configuration UTF-8
os.environ["PYTHONIOENCODING"] = "utf-8"

# Import de l'application Flask
from app import app

# Pour Render.com et autres WSGI servers
if __name__ == "__main__":
    # En production, utiliser le port fourni par Render
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
