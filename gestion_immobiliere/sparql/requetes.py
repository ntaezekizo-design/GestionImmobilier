"""
Moteur d'exécution des requêtes SPARQL sur le graphe cadastral.

Fonctionnalités
───────────────
  - Exécution de requêtes nommées depuis le catalogue queries.py
  - Exécution de requêtes SPARQL ad hoc
  - Substitution de paramètres (URI, dates, valeurs)
  - Formatage des résultats en tableau console (rich) ou DataFrame pandas
  - Export CSV des résultats
"""

import csv
import io
from pathlib import Path
from typing import Any

from rdflib.plugins.sparql import prepareQuery

try:
    from rich.console import Console
    from rich.table  import Table
    _RICH = True
except ImportError:
    _RICH = False

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False

from ..donnees.graphe import GrapheCadastral
from .queries import REQUETES, PREFIXES


class MoteurSPARQL:
    """
    Exécute et présente des requêtes SPARQL sur un GrapheCadastral.

    Usage rapide
    ────────────
    >>> moteur = MoteurSPARQL(gc)
    >>> resultats = moteur.executer("parcelles_sans_titre")
    >>> moteur.afficher(resultats, "parcelles_sans_titre")
    """

    def __init__(self, gc: GrapheCadastral):
        self.gc = gc
        self.g  = gc.g
        if _RICH:
            self.console = Console()

    # ── Exécution ────────────────────────────────────────────────────────────

    def executer(
        self,
        nom_requete: str,
        parametres: dict[str, str] | None = None,
    ) -> list[dict]:
        """
        Exécute une requête nommée du catalogue.

        Paramètres
        ----------
        nom_requete : str
            Clé du catalogue REQUETES (ex. "parcelles_sans_titre").
        parametres : dict, optional
            Dictionnaire {nom_param: valeur} pour les requêtes paramétrées.
            Les valeurs d'URI doivent être fournies sans les chevrons.

        Retourne
        --------
        list[dict] : liste de dicts {variable: valeur} pour chaque ligne.
        """
        if nom_requete not in REQUETES:
            raise ValueError(
                f"Requête inconnue : '{nom_requete}'. "
                f"Disponibles : {list(REQUETES.keys())}"
            )
        meta   = REQUETES[nom_requete]
        sparql = meta["sparql"]

        # Substitution des paramètres
        if parametres:
            for nom, valeur in parametres.items():
                sparql = sparql.replace(f"{{{nom}}}", valeur)

        return self._executer_sparql(sparql)

    def executer_brut(self, sparql: str, parametres: dict | None = None) -> list[dict]:
        """Exécute une requête SPARQL arbitraire."""
        if parametres:
            for nom, valeur in parametres.items():
                sparql = sparql.replace(f"{{{nom}}}", valeur)
        return self._executer_sparql(sparql)

    def _executer_sparql(self, sparql: str) -> list[dict]:
        """Exécution interne et conversion en liste de dicts."""
        try:
            resultats = self.g.query(sparql)
        except Exception as e:
            print(f"[SPARQL] Erreur d'exécution : {e}")
            return []

        lignes = []
        for row in resultats:
            ligne = {}
            for var in resultats.vars:
                val = row[var]
                if val is not None:
                    ligne[str(var)] = str(val)
                else:
                    ligne[str(var)] = ""
            lignes.append(ligne)
        return lignes

    # ── Affichage ────────────────────────────────────────────────────────────

    def afficher(
        self,
        resultats: list[dict],
        nom_requete: str | None = None,
        max_lignes: int = 50,
    ) -> None:
        """Affiche les résultats dans le terminal (rich si disponible)."""
        if not resultats:
            print("[SPARQL] Aucun résultat.")
            return

        titre = ""
        desc  = ""
        if nom_requete and nom_requete in REQUETES:
            titre = REQUETES[nom_requete]["titre"]
            desc  = REQUETES[nom_requete]["description"]

        if _RICH:
            self._afficher_rich(resultats, titre, desc, max_lignes)
        else:
            self._afficher_texte(resultats, titre, max_lignes)

    def _afficher_rich(
        self,
        resultats: list[dict],
        titre: str,
        desc: str,
        max_lignes: int,
    ) -> None:
        console = self.console
        console.print(f"\n[bold cyan]► {titre}[/bold cyan]")
        if desc:
            console.print(f"[italic]{desc}[/italic]")
        console.print(f"[dim]{len(resultats)} ligne(s)[/dim]\n")

        colonnes = list(resultats[0].keys())
        table = Table(show_header=True, header_style="bold magenta",
                      border_style="dim")
        for col in colonnes:
            table.add_column(col, overflow="fold", max_width=40)

        for i, ligne in enumerate(resultats[:max_lignes]):
            vals = []
            for col in colonnes:
                v = ligne.get(col, "")
                # Raccourcir les URI longues
                if v.startswith("http"):
                    v = v.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
                vals.append(v)
            table.add_row(*vals)

        console.print(table)
        if len(resultats) > max_lignes:
            console.print(f"[yellow]… {len(resultats) - max_lignes} ligne(s) supplémentaires[/yellow]")

    def _afficher_texte(
        self,
        resultats: list[dict],
        titre: str,
        max_lignes: int,
    ) -> None:
        print(f"\n=== {titre} ===")
        print(f"{len(resultats)} ligne(s)\n")
        colonnes = list(resultats[0].keys())
        largeurs  = {c: max(len(c), max(len(r.get(c,"")) for r in resultats[:max_lignes]))
                     for c in colonnes}
        entete = " | ".join(c.ljust(largeurs[c]) for c in colonnes)
        sep    = "-+-".join("-" * largeurs[c] for c in colonnes)
        print(entete)
        print(sep)
        for ligne in resultats[:max_lignes]:
            print(" | ".join(ligne.get(c,"").ljust(largeurs[c]) for c in colonnes))
        if len(resultats) > max_lignes:
            print(f"... {len(resultats) - max_lignes} ligne(s) supplémentaires")

    # ── Export ───────────────────────────────────────────────────────────────

    def vers_dataframe(self, resultats: list[dict]):
        """Convertit les résultats en DataFrame pandas."""
        if not _PANDAS:
            raise ImportError("pandas n'est pas installé.")
        return pd.DataFrame(resultats)

    def vers_csv(
        self,
        resultats: list[dict],
        chemin: str,
        separateur: str = ";",
    ) -> None:
        """Exporte les résultats en fichier CSV."""
        if not resultats:
            print("[SPARQL] Aucun résultat à exporter.")
            return
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        colonnes = list(resultats[0].keys())
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=colonnes,
                                    delimiter=separateur)
            writer.writeheader()
            writer.writerows(resultats)
        print(f"[SPARQL] Exporté → {chemin} ({len(resultats)} lignes)")

    # ── Requêtes de haut niveau ───────────────────────────────────────────────

    def paires_parcelles_meme_commune(self) -> list[dict]:
        """
        Retourne toutes les paires de parcelles dans la même commune,
        avec leurs géométries WKT.
        Utilisé par le module de raisonnement géométrique.
        """
        return self.executer("chevauchements_communes")

    def historique_parcelle(self, parcelle_id: str) -> list[dict]:
        """
        Retourne l'historique complet d'une parcelle par son identifiant.

        Paramètres
        ----------
        parcelle_id : str
            Identifiant court, ex. "P001", ou URI complète.
        """
        from ..ontologie.namespaces import PARCELLE as NS_PARCELLE
        if not parcelle_id.startswith("http"):
            uri = str(NS_PARCELLE[parcelle_id])
        else:
            uri = parcelle_id
        return self.executer("historique_parcelle",
                             parametres={"parcelle_uri": uri})

    def mutations_suspectes(self) -> list[dict]:
        """Retourne les mutations avec score d'anomalie > 0.5."""
        return self.executer("mutations_suspectes")

    def parcelles_sans_titre(self) -> list[dict]:
        """Retourne les parcelles sans titre foncier."""
        return self.executer("parcelles_sans_titre")

    def stats_communes(self) -> list[dict]:
        """Statistiques par commune."""
        return self.executer("stats_communes")

    def taux_titrement(self) -> list[dict]:
        """Taux de titrement par commune."""
        return self.executer("taux_titrement")

    def droits_proprietaire(self, proprio_id: str) -> list[dict]:
        """Droits actifs d'un propriétaire."""
        from ..ontologie.namespaces import PROPRIO as NS_PROPRIO
        if not proprio_id.startswith("http"):
            uri = str(NS_PROPRIO[proprio_id])
        else:
            uri = proprio_id
        return self.executer("droits_proprietaire",
                             parametres={"proprio_uri": uri})

    def mutations_periode(self, date_debut: str, date_fin: str) -> list[dict]:
        """Mutations foncières sur une période. Dates au format YYYY-MM-DD."""
        return self.executer("mutations_periode", parametres={
            "date_debut": date_debut,
            "date_fin"  : date_fin,
        })

    def lister_requetes(self) -> None:
        """Affiche le catalogue des requêtes disponibles."""
        if _RICH:
            console = self.console
            table = Table(title="Catalogue des requêtes SPARQL",
                          show_header=True, header_style="bold green")
            table.add_column("Nom",          style="cyan",  min_width=30)
            table.add_column("Titre",         min_width=45)
            table.add_column("Paramètres",    style="yellow")
            for meta in REQUETES.values():
                params = ", ".join(meta.get("parametres", [])) or "—"
                table.add_row(meta["nom"], meta["titre"], params)
            console.print(table)
        else:
            print("\n=== Requêtes SPARQL disponibles ===")
            for meta in REQUETES.values():
                params = ", ".join(meta.get("parametres", [])) or "—"
                print(f"  [{meta['nom']}] {meta['titre']}  (params: {params})")
