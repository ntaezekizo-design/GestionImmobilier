"""
Routes d'authentification – SIG Cadastral Burundi
Login, Logout, Profil, Gestion des utilisateurs (admin)
"""

from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request, abort
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)

from gestion_immobiliere.auth import (
    get_user_by_username, get_user_by_email,
    get_all_users, create_user, delete_user,
    toggle_user_active, change_user_role, admin_required
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# ── LOGIN ─────────────────────────────────────────────────────────────────────
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        identifiant = request.form.get("identifiant", "").strip()
        password    = request.form.get("password", "")
        remember    = bool(request.form.get("remember"))

        # Chercher par username ou email
        user = get_user_by_username(identifiant) or get_user_by_email(identifiant)

        if user is None or not user.check_password(password):
            flash("Identifiant ou mot de passe incorrect.", "danger")
            return render_template("auth/login.html")

        if not user.is_active:
            flash("Ce compte est désactivé. Contactez l'administrateur.", "warning")
            return render_template("auth/login.html")

        login_user(user, remember=remember)
        flash(f"Bienvenue, {user.nom_complet} !", "success")

        next_page = request.args.get("next")
        return redirect(next_page or url_for("dashboard"))

    return render_template("auth/login.html")


# ── LOGOUT ────────────────────────────────────────────────────────────────────
@auth_bp.route("/logout")
@login_required
def logout():
    nom = current_user.nom_complet
    logout_user()
    flash(f"Au revoir, {nom}. À bientôt !", "info")
    return redirect(url_for("auth.login"))


# ── PROFIL ────────────────────────────────────────────────────────────────────
@auth_bp.route("/profil")
@login_required
def profil():
    return render_template("auth/profil.html")


# ── GESTION UTILISATEURS (ADMIN) ──────────────────────────────────────────────
@auth_bp.route("/utilisateurs")
@admin_required
def utilisateurs():
    users = get_all_users()
    return render_template("auth/utilisateurs.html", users=users)


@auth_bp.route("/utilisateurs/ajouter", methods=["GET", "POST"])
@admin_required
def ajouter_utilisateur():
    if request.method == "POST":
        username    = request.form.get("username", "").strip()
        email       = request.form.get("email", "").strip()
        password    = request.form.get("password", "")
        nom_complet = request.form.get("nom_complet", "").strip()
        role        = request.form.get("role", "user")

        if not username or not email or not password:
            flash("Tous les champs obligatoires doivent être remplis.", "danger")
            return render_template("auth/ajouter_utilisateur.html")

        ok, msg = create_user(username, email, password, nom_complet, role)
        flash(msg, "success" if ok else "danger")
        if ok:
            return redirect(url_for("auth.utilisateurs"))

    return render_template("auth/ajouter_utilisateur.html")


@auth_bp.route("/utilisateurs/<user_id>/supprimer", methods=["POST"])
@admin_required
def supprimer_utilisateur(user_id):
    if user_id == current_user.id:
        flash("Vous ne pouvez pas supprimer votre propre compte.", "danger")
        return redirect(url_for("auth.utilisateurs"))
    ok, msg = delete_user(user_id)
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("auth.utilisateurs"))


@auth_bp.route("/utilisateurs/<user_id>/toggle", methods=["POST"])
@admin_required
def toggle_utilisateur(user_id):
    if user_id == current_user.id:
        flash("Vous ne pouvez pas désactiver votre propre compte.", "danger")
        return redirect(url_for("auth.utilisateurs"))
    ok, msg = toggle_user_active(user_id)
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("auth.utilisateurs"))


@auth_bp.route("/utilisateurs/<user_id>/role", methods=["POST"])
@admin_required
def changer_role(user_id):
    new_role = request.form.get("role", "user")
    ok, msg  = change_user_role(user_id, new_role)
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("auth.utilisateurs"))


# ── Enregistrement du blueprint ───────────────────────────────────────────────
def register_auth_routes(app):
    app.register_blueprint(auth_bp)
