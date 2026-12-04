"""
Exécuteur de validation SHACL sur le graphe cadastral.

Utilise pyshacl pour valider le graphe de données (ABox)
contre les shapes SHACL (shacl_shapes.py).

Fournit :
  - rapport de validation détaillé (violations par shape)
  - résumé console (rich ou texte)
  - export du rapport en Turtle et en texte lisible
"""

from pathlib import Path
from datetime import datetime

try:
    import pyshacl
    _SHACL_OK = True
except ImportError:
    _SHACL_OK = False

try:
    from rich.console import Console
    from rich.table   import Table
    from rich.panel   import Panel
    _RICH = True
except ImportError:
    _RICH = False

from ..donnees.graphe import GrapheCadastral
from .shacl_shapes import construire_shapes


class ValidateurSHACL:
    """
    Valide un GrapheCadastral contre les contraintes SHACL cadastrales.

    Usage
    ─────
    >>> v = ValidateurSHACL(gc)
    >>> rapport = v.valider()
    >>> v.afficher_rapport(rapport)
    >>> v.exporter_rapport(rapport, "rapports/shacl.txt")
    """

    def __init__(self, gc: GrapheCadastral):
        self.gc      = gc
        self.g       = gc.g
        self.shapes  = construire_shapes()
        if _RICH:
            self.console = Console()

    # ── Validation principale ─────────────────────────────────────────────────

    def valider(self) -> dict:
        """
        Exécute la validation SHACL.

        Retourne un dict :
        {
          "conforme"    : bool,
          "nb_violations": int,
          "violations"  : [{"message": str, "focus": str, "shape": str, ...}],
          "rapport_ttl" : str (graphe de rapport sérialisé en Turtle),
          "horodatage"  : str,
        }
        """
        if not _SHACL_OK:
            return self._rapport_erreur(
                "pyshacl n'est pas installé. "
                "Exécutez : pip install pyshacl"
            )

        try:
            conforme, rapport_graph, rapport_texte = pyshacl.validate(
                data_graph     = self.g,
                shacl_graph    = self.shapes,
                inference      = "rdfs",   # inférence RDFS activée
                abort_on_first = False,
                allow_infos    = True,
                meta_shacl     = False,
            )
        except Exception as e:
            return self._rapport_erreur(str(e))

        violations = self._extraire_violations(rapport_graph)

        try:
            ttl = rapport_graph.serialize(format="turtle")
        except Exception:
            ttl = ""

        return {
            "conforme"      : conforme,
            "nb_violations" : len(violations),
            "violations"    : violations,
            "rapport_ttl"   : ttl,
            "rapport_texte" : rapport_texte,
            "horodatage"    : datetime.now().isoformat(),
        }

    def _rapport_erreur(self, msg: str) -> dict:
        return {
            "conforme"      : False,
            "nb_violations" : 0,
            "violations"    : [{"message": msg, "focus": "", "shape": "", "severite": "Erreur"}],
            "rapport_ttl"   : "",
            "rapport_texte" : msg,
            "horodatage"    : datetime.now().isoformat(),
        }

    def _extraire_violations(self, rapport_graph) -> list[dict]:
        """Parse le graphe de rapport SHACL et retourne une liste de violations."""
        from rdflib.namespace import RDF
        try:
            SH = __import__("rdflib").Namespace("http://www.w3.org/ns/shacl#")
        except Exception:
            return []

        violations = []
        for result in rapport_graph.subjects(RDF.type, SH.ValidationResult):
            v = {
                "focus"    : "",
                "shape"    : "",
                "path"     : "",
                "message"  : "",
                "severite" : "Violation",
                "valeur"   : "",
            }
            for pred, obj in rapport_graph.predicate_objects(result):
                p = str(pred)
                o = str(obj)
                if p.endswith("focusNode"):
                    v["focus"] = o.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
                elif p.endswith("sourceShape"):
                    v["shape"] = o.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
                elif p.endswith("resultPath"):
                    v["path"] = o.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
                elif p.endswith("resultMessage"):
                    v["message"] = o
                elif p.endswith("resultSeverity"):
                    if "Warning" in o:
                        v["severite"] = "Avertissement"
                    elif "Info" in o:
                        v["severite"] = "Info"
                elif p.endswith("value"):
                    v["valeur"] = o[:80]
            violations.append(v)
        return violations

    # ── Affichage ─────────────────────────────────────────────────────────────

    def afficher_rapport(self, rapport: dict) -> None:
        """Affiche le rapport de validation dans le terminal."""
        if _RICH:
            self._afficher_rich(rapport)
        else:
            self._afficher_texte(rapport)

    def _afficher_rich(self, rapport: dict) -> None:
        console = self.console
        statut  = "✅ CONFORME" if rapport["conforme"] else "❌ NON CONFORME"
        couleur = "green"      if rapport["conforme"] else "red"

        console.print(Panel(
            f"[bold {couleur}]{statut}[/bold {couleur}]\n"
            f"Violations : [bold]{rapport['nb_violations']}[/bold]   "
            f"Horodatage : {rapport['horodatage']}",
            title="[bold]Validation SHACL – Cadastre[/bold]",
            border_style=couleur,
        ))

        if rapport["violations"]:
            table = Table(
                title="Détail des violations",
                show_header=True,
                header_style="bold red",
                border_style="dim",
            )
            table.add_column("Nœud focus",  style="cyan",   max_width=25)
            table.add_column("Shape",        style="yellow", max_width=30)
            table.add_column("Propriété",    style="blue",   max_width=25)
            table.add_column("Sévérité",     style="magenta",max_width=14)
            table.add_column("Message",      max_width=55)

            for v in rapport["violations"]:
                sev   = v["severite"]
                style = "red" if sev == "Violation" else "yellow"
                table.add_row(
                    v["focus"],
                    v["shape"],
                    v["path"],
                    f"[{style}]{sev}[/{style}]",
                    v["message"][:120],
                )
            console.print(table)
        else:
            console.print("[green]Aucune violation détectée. Le graphe est conforme.[/green]")

    def _afficher_texte(self, rapport: dict) -> None:
        statut = "CONFORME" if rapport["conforme"] else "NON CONFORME"
        print(f"\n=== Validation SHACL : {statut} ===")
        print(f"Violations : {rapport['nb_violations']}")
        print(f"Horodatage : {rapport['horodatage']}\n")
        for i, v in enumerate(rapport["violations"], 1):
            print(f"[{i}] {v['severite']} | Nœud: {v['focus']} | "
                  f"Shape: {v['shape']} | Prop: {v['path']}")
            print(f"     Message : {v['message']}")
        if not rapport["violations"]:
            print("Aucune violation. Le graphe est conforme.")

    # ── Export ────────────────────────────────────────────────────────────────

    def exporter_rapport(
        self,
        rapport: dict,
        chemin_txt: str = "rapports/shacl_rapport.txt",
        chemin_ttl: str = "rapports/shacl_rapport.ttl",
    ) -> None:
        """Exporte le rapport en texte lisible et en Turtle."""
        Path(chemin_txt).parent.mkdir(parents=True, exist_ok=True)

        # Texte
        with open(chemin_txt, "w", encoding="utf-8") as f:
            f.write(f"=== Rapport SHACL – {rapport['horodatage']} ===\n")
            f.write(f"Statut    : {'CONFORME' if rapport['conforme'] else 'NON CONFORME'}\n")
            f.write(f"Violations: {rapport['nb_violations']}\n\n")
            for i, v in enumerate(rapport["violations"], 1):
                f.write(f"[{i}] {v['severite']}\n")
                f.write(f"     Nœud focus  : {v['focus']}\n")
                f.write(f"     Shape       : {v['shape']}\n")
                f.write(f"     Propriété   : {v['path']}\n")
                f.write(f"     Message     : {v['message']}\n\n")
            if not rapport["violations"]:
                f.write("Aucune violation détectée.\n")
        print(f"[shacl] Rapport texte → {chemin_txt}")

        # Turtle
        if rapport.get("rapport_ttl"):
            with open(chemin_ttl, "w", encoding="utf-8") as f:
                f.write(rapport["rapport_ttl"])
            print(f"[shacl] Rapport Turtle → {chemin_ttl}")

    # ── Validations ciblées ───────────────────────────────────────────────────

    def verifier_unicite_titres(self) -> list[tuple]:
        """
        Vérifie l'unicité des numéros de titre — implémentation Python pure
        (évite le bug pyparsing HAVING sur Python 3.14).
        Retourne [(numero, nb_doublons), ...].
        """
        from collections import Counter
        from ..ontologie.namespaces import CADASTRE
        from rdflib.namespace import RDF

        numeros = []
        for titre in self.g.subjects(RDF.type, CADASTRE["TitreFoncier"]):
            for num in self.g.objects(titre, CADASTRE["numeroTitre"]):
                numeros.append(str(num))

        counter = Counter(numeros)
        return [(num, count) for num, count in counter.items() if count > 1]

    def verifier_parcelles_sans_titre(self) -> list[tuple]:
        """
        Retourne [(uri, numero)] des parcelles sans titre foncier.
        Implémentation Python pure (évite les requêtes SPARQL complexes).
        """
        from ..ontologie.namespaces import CADASTRE
        from rdflib.namespace import RDF

        sans_titre = []
        for parcelle in self.g.subjects(RDF.type, CADASTRE["Parcelle"]):
            # Vérifie si au moins un titre est lié
            if not any(True for _ in self.g.objects(parcelle, CADASTRE["aPourTitre"])):
                # Récupère le numéro
                num = next(self.g.objects(parcelle, CADASTRE["numeroParcelle"]), "")
                sans_titre.append((str(parcelle), str(num)))

        sans_titre.sort(key=lambda x: x[1])
        return sans_titre
