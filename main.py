"""
Système de Gestion Immobilière et Cadastrale
CLI principal – point d'entrée unique.

Usage
─────
  python main.py init
  python main.py sparql --query chevauchements_communes
  python main.py sparql --query historique_parcelle --parcelle P001
  python main.py sparql --lister
  python main.py valider
  python main.py chevauchements [--carte] [--csv]
  python main.py ia [--seuil 0.5] [--html] [--csv]
  python main.py indicateurs [--html] [--json]
  python main.py dashboard
  python main.py export --format turtle|jsonld
"""

import sys
import os
from pathlib import Path

# ── Ajout du dossier racine au PYTHONPATH ────────────────────────────────────
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

try:
    import click
except ImportError:
    print("ERREUR : click n'est pas installé. Exécutez : pip install click")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.panel   import Panel
    _RICH = True
except ImportError:
    _RICH = False

from gestion_immobiliere.donnees.graphe      import GrapheCadastral
from gestion_immobiliere.donnees.population  import peupler_graphe
from gestion_immobiliere.donnees.geonames    import enrichir_geonames
from gestion_immobiliere.sparql.requetes     import MoteurSPARQL
from gestion_immobiliere.sparql.queries      import REQUETES
from gestion_immobiliere.validation.validateur   import ValidateurSHACL
from gestion_immobiliere.validation.shacl_shapes import sauvegarder_shapes
from gestion_immobiliere.raisonnement.detecteur  import DetecteurChevauchements
from gestion_immobiliere.ia.detecteur_fraude     import DetecteurFraude
from gestion_immobiliere.indicateurs.calculateur import CalculateurIndicateurs
from gestion_immobiliere.ontologie.schema        import sauvegarder_ontologie

console = Console() if _RICH else None

CHEMIN_GRAPHE = "data/cadastre.ttl"


# ════════════════════════════════════════════════════════════════════════════
# HELPERS
# ════════════════════════════════════════════════════════════════════════════

def _charger_ou_init() -> GrapheCadastral:
    """Charge le graphe depuis le fichier TTL, ou l'initialise si absent."""
    gc = GrapheCadastral(chemin_ttl=CHEMIN_GRAPHE)
    if Path(CHEMIN_GRAPHE).exists():
        gc.charger()
    else:
        click.echo("[!] Graphe absent – initialisation automatique...")
        peupler_graphe(gc)
        enrichir_geonames(gc)
        gc.sauvegarder()
    return gc


def _banner():
    if _RICH:
        console.print(Panel(
            "[bold cyan]Gestion Immobilière & Cadastrale[/bold cyan]\n"
            "[dim]LADM ISO 19152 · GeoSPARQL · PROV-O · SHACL · IA[/dim]",
            border_style="blue",
        ))
    else:
        print("=" * 55)
        print("  Gestion Immobilière & Cadastrale")
        print("  LADM ISO 19152 · GeoSPARQL · PROV-O · SHACL · IA")
        print("=" * 55)


# ════════════════════════════════════════════════════════════════════════════
# GROUPE PRINCIPAL
# ════════════════════════════════════════════════════════════════════════════

@click.group()
def cli():
    """Système de Gestion Immobilière et Cadastrale (LADM / GeoSPARQL / PROV-O)."""
    _banner()


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : init
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--geonames-api", is_flag=True, default=False,
              help="Utiliser l'API GeoNames en ligne (nécessite compte).")
@click.option("--force", is_flag=True, default=False,
              help="Réinitialise le graphe même s'il existe déjà.")
def init(geonames_api, force):
    """Initialise et peuple le graphe RDF cadastral."""
    if Path(CHEMIN_GRAPHE).exists() and not force:
        click.echo(f"[graphe] Le fichier {CHEMIN_GRAPHE} existe déjà.")
        click.echo("         Utilisez --force pour réinitialiser.")
        return

    click.echo("[init] Création du graphe RDF...")
    gc = GrapheCadastral(chemin_ttl=CHEMIN_GRAPHE)
    peupler_graphe(gc)

    click.echo("[init] Enrichissement GeoNames...")
    enrichir_geonames(gc, utiliser_api=geonames_api)

    gc.sauvegarder()
    gc.sauvegarder(chemin="data/cadastre.jsonld", format="json-ld")

    # Sauvegarder aussi l'ontologie et les shapes SHACL
    Path("data").mkdir(exist_ok=True)
    sauvegarder_ontologie("data/ontologie_cadastre.ttl")
    sauvegarder_shapes("data/shapes_cadastre.ttl")

    gc.afficher_stats()
    click.echo("\n[init] ✅ Graphe initialisé avec succès.")


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : sparql
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--query",    "-q", default=None,
              help="Nom de la requête à exécuter.")
@click.option("--parcelle", "-p", default=None,
              help="ID parcelle pour les requêtes paramétrées (ex: P001).")
@click.option("--proprio",  "-r", default=None,
              help="ID propriétaire (ex: PR001).")
@click.option("--date-debut", default="2015-01-01",
              help="Date début pour mutations_periode (YYYY-MM-DD).")
@click.option("--date-fin",   default="2026-12-31",
              help="Date fin pour mutations_periode (YYYY-MM-DD).")
@click.option("--csv",  is_flag=True, default=False,
              help="Exporter les résultats en CSV.")
@click.option("--lister", is_flag=True, default=False,
              help="Lister toutes les requêtes disponibles.")
def sparql(query, parcelle, proprio, date_debut, date_fin, csv, lister):
    """Exécute des requêtes SPARQL sur le graphe cadastral."""
    gc     = _charger_ou_init()
    moteur = MoteurSPARQL(gc)

    if lister:
        moteur.lister_requetes()
        return

    if not query:
        click.echo("Spécifiez --query NOM. Utilisez --lister pour voir les requêtes.")
        moteur.lister_requetes()
        return

    # Construction des paramètres
    params = {}
    if parcelle:
        from gestion_immobiliere.ontologie.namespaces import PARCELLE as NS_P
        params["parcelle_uri"] = str(NS_P[parcelle]) if not parcelle.startswith("http") else parcelle
    if proprio:
        from gestion_immobiliere.ontologie.namespaces import PROPRIO as NS_PR
        params["proprio_uri"]  = str(NS_PR[proprio])  if not proprio.startswith("http") else proprio
    params["date_debut"] = date_debut
    params["date_fin"]   = date_fin

    click.echo(f"[sparql] Exécution de '{query}'...")
    try:
        resultats = moteur.executer(query, parametres=params if params else None)
    except ValueError as e:
        click.echo(f"[ERREUR] {e}")
        return

    moteur.afficher(resultats, query)

    if csv:
        chemin_csv = f"rapports/sparql_{query}.csv"
        moteur.vers_csv(resultats, chemin_csv)


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : valider
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--export", is_flag=True, default=False,
              help="Exporter le rapport SHACL en fichiers (txt + ttl).")
def valider(export):
    """Valide le graphe RDF avec les contraintes SHACL."""
    gc = _charger_ou_init()
    v  = ValidateurSHACL(gc)

    click.echo("[shacl] Validation en cours...")
    rapport = v.valider()
    v.afficher_rapport(rapport)

    # Vérifications complémentaires
    doublons = v.verifier_unicite_titres()
    if doublons:
        click.echo(f"\n[shacl] ⚠ {len(doublons)} doublon(s) de numéro de titre :")
        for num, nb in doublons:
            click.echo(f"   {num} → {nb} titres")
    else:
        click.echo("[shacl] ✅ Aucun doublon de numéro de titre.")

    sans_titre = v.verifier_parcelles_sans_titre()
    click.echo(f"[shacl] Parcelles sans titre : {len(sans_titre)}")
    for uri, num in sans_titre:
        click.echo(f"   {num}")

    if export:
        v.exporter_rapport(rapport)


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : chevauchements
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--seuil-m2",  default=1.0,   type=float,
              help="Surface minimale d'intersection en m² (défaut: 1.0).")
@click.option("--seuil-pct", default=0.001, type=float,
              help="Pourcentage minimal d'intersection (défaut: 0.001).")
@click.option("--carte", is_flag=True, default=False,
              help="Générer une carte HTML Folium.")
@click.option("--csv",   is_flag=True, default=False,
              help="Exporter en CSV.")
@click.option("--injecter", is_flag=True, default=True,
              help="Injecter les résultats dans le graphe RDF.")
def chevauchements(seuil_m2, seuil_pct, carte, csv, injecter):
    """Détecte les chevauchements géométriques entre parcelles (Shapely + GeoSPARQL)."""
    gc  = _charger_ou_init()
    det = DetecteurChevauchements(gc)

    click.echo("[raisonnement] Détection des chevauchements...")
    chev_list = det.detecter(seuil_m2=seuil_m2, seuil_pct=seuil_pct)
    det.afficher(chev_list)

    if injecter and chev_list:
        det.injecter_dans_graphe(chev_list)
        gc.sauvegarder()

    if csv:
        det.exporter_csv(chev_list)

    if carte:
        det.generer_carte(chev_list)

    return chev_list


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : ia
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--seuil", default=0.5, type=float,
              help="Seuil de score pour afficher une alerte (défaut: 0.5).")
@click.option("--html",  is_flag=True, default=False,
              help="Générer le rapport HTML IA.")
@click.option("--csv",   is_flag=True, default=False,
              help="Exporter les alertes en CSV.")
@click.option("--injecter", is_flag=True, default=True,
              help="Injecter les scores dans le graphe RDF.")
def ia(seuil, html, csv, injecter):
    """Détecte les transactions foncières suspectes (Isolation Forest + règles métier)."""
    gc  = _charger_ou_init()
    det = DetecteurFraude(gc)

    click.echo("[ia] Analyse des mutations foncières...")
    alertes = det.analyser()
    det.afficher(alertes, seuil=seuil)

    if injecter:
        det.injecter_scores(alertes)
        gc.sauvegarder()

    if csv:
        det.exporter_csv(alertes, seuil=0.0)

    if html:
        det.generer_rapport_html(alertes)

    return alertes


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : indicateurs
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--html", is_flag=True, default=False,
              help="Exporter le dashboard HTML.")
@click.option("--json", "json_flag", is_flag=True, default=False,
              help="Exporter les indicateurs en JSON.")
def indicateurs(html, json_flag):
    """Calcule et affiche les KPI et indicateurs de risque cadastral."""
    gc   = _charger_ou_init()
    calc = CalculateurIndicateurs(gc)

    click.echo("[indicateurs] Calcul des indicateurs...")
    ind = calc.calculer()
    calc.afficher(ind)

    if html:
        calc.exporter_html(ind)
    if json_flag:
        calc.exporter_json(ind)


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : dashboard (pipeline complet)
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--reinit", is_flag=True, default=False,
              help="Réinitialiser le graphe avant le dashboard.")
def dashboard(reinit):
    """
    Lance le pipeline complet :
    init → validation SHACL → chevauchements → IA → indicateurs → exports.
    """
    if _RICH:
        console.print("\n[bold blue]► Pipeline complet en cours...[/bold blue]\n")
    else:
        print("\n► Pipeline complet en cours...\n")

    # 1. Graphe
    if reinit or not Path(CHEMIN_GRAPHE).exists():
        gc = GrapheCadastral(chemin_ttl=CHEMIN_GRAPHE)
        peupler_graphe(gc)
        enrichir_geonames(gc)
        gc.sauvegarder()
        sauvegarder_ontologie("data/ontologie_cadastre.ttl")
        sauvegarder_shapes("data/shapes_cadastre.ttl")
    else:
        gc = GrapheCadastral(chemin_ttl=CHEMIN_GRAPHE)
        gc.charger()
    gc.afficher_stats()

    # 2. Validation SHACL
    click.echo("\n[2/5] Validation SHACL...")
    v       = ValidateurSHACL(gc)
    rapport = v.valider()
    v.afficher_rapport(rapport)
    v.exporter_rapport(rapport)

    # 3. Chevauchements géométriques
    click.echo("\n[3/5] Détection des chevauchements...")
    det_chev  = DetecteurChevauchements(gc)
    chev_list = det_chev.detecter()
    det_chev.afficher(chev_list)
    if chev_list:
        det_chev.injecter_dans_graphe(chev_list)
        det_chev.exporter_csv(chev_list)
        det_chev.generer_carte(chev_list)

    # 4. Détection IA
    click.echo("\n[4/5] Analyse IA des transactions...")
    det_ia = DetecteurFraude(gc)
    alertes = det_ia.analyser()
    det_ia.afficher(alertes)
    det_ia.injecter_scores(alertes)
    det_ia.exporter_csv(alertes)
    det_ia.generer_rapport_html(alertes)

    # 5. Indicateurs
    click.echo("\n[5/5] Calcul des indicateurs...")
    calc = CalculateurIndicateurs(gc)
    ind  = calc.calculer(chevauchements=chev_list, alertes_ia=alertes)
    calc.afficher(ind)
    calc.exporter_html(ind)
    calc.exporter_json(ind)

    # Sauvegarde finale du graphe enrichi
    gc.sauvegarder()
    gc.sauvegarder(chemin="data/cadastre.jsonld", format="json-ld")

    if _RICH:
        console.print(Panel(
            "[bold green]✅ Pipeline terminé avec succès ![/bold green]\n\n"
            "Fichiers générés :\n"
            "  data/cadastre.ttl              – Graphe RDF complet\n"
            "  data/cadastre.jsonld           – Export JSON-LD\n"
            "  data/ontologie_cadastre.ttl    – TBox LADM\n"
            "  data/shapes_cadastre.ttl       – Shapes SHACL\n"
            "  rapports/shacl_rapport.txt     – Rapport de validation\n"
            "  rapports/chevauchements.csv    – Chevauchements détectés\n"
            "  rapports/carte_chevauchements.html – Carte géographique\n"
            "  rapports/alertes_fraude.csv    – Alertes IA\n"
            "  rapports/rapport_ia.html       – Rapport IA interactif\n"
            "  rapports/dashboard.html        – Tableau de bord complet\n"
            "  rapports/indicateurs.json      – Indicateurs JSON",
            title="[bold]Pipeline Cadastral[/bold]",
            border_style="green",
        ))
    else:
        print("\n✅ Pipeline terminé. Voir le dossier rapports/")


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : export
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
@click.option("--format", "fmt", default="turtle",
              type=click.Choice(["turtle", "jsonld", "xml", "n3"]),
              help="Format de sérialisation RDF.")
@click.option("--sortie", default=None,
              help="Chemin de sortie (défaut auto selon format).")
def export(fmt, sortie):
    """Exporte le graphe RDF dans le format choisi."""
    gc = _charger_ou_init()
    chemins = {
        "turtle": "data/cadastre.ttl",
        "jsonld": "data/cadastre.jsonld",
        "xml"   : "data/cadastre.rdf",
        "n3"    : "data/cadastre.n3",
    }
    rdflib_fmt = {
        "turtle": "turtle",
        "jsonld": "json-ld",
        "xml"   : "xml",
        "n3"    : "n3",
    }
    dest = sortie or chemins.get(fmt, f"data/cadastre.{fmt}")
    gc.sauvegarder(chemin=dest, format=rdflib_fmt[fmt])


# ════════════════════════════════════════════════════════════════════════════
# COMMANDE : stats
# ════════════════════════════════════════════════════════════════════════════

@cli.command()
def stats():
    """Affiche les statistiques du graphe RDF."""
    gc = _charger_ou_init()
    gc.afficher_stats()

    if _RICH:
        console.print("\n[dim]Requêtes SPARQL disponibles :[/dim]")
    moteur = MoteurSPARQL(gc)
    moteur.lister_requetes()


# ════════════════════════════════════════════════════════════════════════════
# POINT D'ENTRÉE
# ════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    cli()
