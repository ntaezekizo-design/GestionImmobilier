"""
Module d'authentification – SIG Cadastral Burundi
Gère les utilisateurs, rôles (admin / user) et la protection des routes.
"""

import json
from pathlib import Path
from functools import wraps

from flask import redirect, url_for, flash, abort
from flask_login import LoginManager, UserMixin, current_user
from werkzeug.security import check_password_hash, generate_password_hash

# ── Chemin vers la base utilisateurs ─────────────────────────────────────────
USERS_FILE = Path(__file__).parent.parent / "data" / "users.json"

# ── Login Manager ─────────────────────────────────────────────────────────────
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Veuillez vous connecter pour accéder à cette page."
login_manager.login_message_category = "warning"


# ── Modèle Utilisateur ────────────────────────────────────────────────────────
class User(UserMixin):
    def __init__(self, data: dict):
        self.id           = data["id"]
        self.username     = data["username"]
        self.email        = data.get("email", "")
        self.password_hash = data["password_hash"]
        self.role         = data.get("role", "user")       # "admin" ou "user"
        self.nom_complet  = data.get("nom_complet", self.username)
        self.actif        = data.get("actif", True)

    @property
    def is_active(self):
        return self.actif

    @property
    def is_admin(self):
        return self.role == "admin"

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id":           self.id,
            "username":     self.username,
            "email":        self.email,
            "password_hash": self.password_hash,
            "role":         self.role,
            "nom_complet":  self.nom_complet,
            "actif":        self.actif,
        }


# ── Fonctions CRUD sur users.json ─────────────────────────────────────────────
def _load_users() -> list[dict]:
    if not USERS_FILE.exists():
        return []
    with open(USERS_FILE, encoding="utf-8") as f:
        return json.load(f).get("users", [])


def _save_users(users: list[dict]):
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump({"users": users}, f, ensure_ascii=False, indent=2)


def get_all_users() -> list[User]:
    return [User(u) for u in _load_users()]


def get_user_by_id(user_id: str):
    for u in _load_users():
        if u["id"] == str(user_id):
            return User(u)
    return None


def get_user_by_username(username: str):
    for u in _load_users():
        if u["username"].lower() == username.lower():
            return User(u)
    return None


def get_user_by_email(email: str):
    for u in _load_users():
        if u["email"].lower() == email.lower():
            return User(u)
    return None


def create_user(username: str, email: str, password: str,
                nom_complet: str = "", role: str = "user") -> tuple[bool, str]:
    """Crée un nouvel utilisateur. Retourne (succès, message)."""
    users = _load_users()

    # Vérifier unicité
    for u in users:
        if u["username"].lower() == username.lower():
            return False, "Ce nom d'utilisateur est déjà pris."
        if u["email"].lower() == email.lower():
            return False, "Cette adresse email est déjà utilisée."

    new_id = str(max((int(u["id"]) for u in users), default=0) + 1)
    users.append({
        "id":           new_id,
        "username":     username,
        "email":        email,
        "password_hash": generate_password_hash(password),
        "role":         role,
        "nom_complet":  nom_complet or username,
        "actif":        True,
        "date_creation": __import__("datetime").date.today().isoformat(),
    })
    _save_users(users)
    return True, "Utilisateur créé avec succès."


def delete_user(user_id: str) -> tuple[bool, str]:
    users = _load_users()
    new_list = [u for u in users if u["id"] != str(user_id)]
    if len(new_list) == len(users):
        return False, "Utilisateur introuvable."
    _save_users(new_list)
    return True, "Utilisateur supprimé."


def toggle_user_active(user_id: str) -> tuple[bool, str]:
    users = _load_users()
    for u in users:
        if u["id"] == str(user_id):
            u["actif"] = not u["actif"]
            _save_users(users)
            status = "activé" if u["actif"] else "désactivé"
            return True, f"Utilisateur {status}."
    return False, "Utilisateur introuvable."


def change_user_role(user_id: str, new_role: str) -> tuple[bool, str]:
    if new_role not in ("admin", "user"):
        return False, "Rôle invalide."
    users = _load_users()
    for u in users:
        if u["id"] == str(user_id):
            u["role"] = new_role
            _save_users(users)
            return True, f"Rôle changé en « {new_role} »."
    return False, "Utilisateur introuvable."


# ── Flask-Login loader ────────────────────────────────────────────────────────
@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)


# ── Décorateurs de protection ─────────────────────────────────────────────────
def admin_required(f):
    """Route réservée aux administrateurs."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Connexion requise.", "warning")
            return redirect(url_for("auth.login"))
        if not current_user.is_admin:
            flash("Accès refusé. Droits administrateur requis.", "danger")
            abort(403)
        return f(*args, **kwargs)
    return decorated


# ── Initialisation ────────────────────────────────────────────────────────────
def init_auth(app):
    """Attache Flask-Login à l'application Flask."""
    login_manager.init_app(app)
    return login_manager
