"""
Calcul des indicateurs de risque cadastral et de gouvernance foncière.

Indicateurs produits
─────────────────────
KPI fonciers
  1. Taux de titrement global et par commune (%)
  2. Taux de parcelles en chevauchement (%)
  3. Taux de mutations suspectes (%)
  4. Valeur foncière totale par commune (FCFA)
  5. Superficie cadastrée totale (m²)
  6. Nombre moyen de mutations par titre

Risques
  7. Risque de chevauchement (Faible / Modéré / Élevé / Critique)
  8. Risque de fraude foncière (score agrégé)
  9. Risque RGPD / sensibilité données personnelles

Dashboard texte/HTML exportable.
"""

from __future__ import annotations

import json
import csv
from dataclasses import dataclass, field
from pathlib     import Path
from datetime    import datetime
from typing      import Dict, List, Any

try:
    from rich.console import Console
    from rich.table   import Table
    from rich.panel   import Panel
    from rich.columns import Columns
    from rich         import box
    _RICH = True
except ImportError:
    _RICH = False

from ..donnees.graphe import GrapheCadastral


# ════════════════════════════════════════════════════════════════════════════
# STRUCTURES
# ════════════════════════════════════════════════════════════════════════════

@dataclass
class IndicateursCommune:
    nom             : str
    code            : str
    nb_parcelles    : int   = 0
    nb_titrées      : int   = 0
    taux_titrement  : float = 0.0   # %
    superficie_m2   : float = 0.0
    valeur_fcfa     : float = 0.0
    nb_mutations    : int   = 0
    nb_chevauchements: int  = 0
    risque_chev     : str   = "Faible"

@dataclass
class IndicateursGlobaux:
    horodatage          : str  = ""
    nb_parcelles        : int  = 0
    nb_titrées          : int  = 0
    taux_titrement_global: float= 0.0
    nb_sans_titre       : int  = 0
    nb_proprietaires    : int  = 0
    nb_mutations        : int  = 0
    nb_mutations_suspectes: int= 0
    taux_fraude         : float= 0.0
    nb_chevauchements   : int  = 0
    taux_chevauchements : float= 0.0
    superficie_totale_m2: float= 0.0
    valeur_totale_fcfa  : float= 0.0
    valeur_moyenne_fcfa : float= 0.0
    nb_communes         : int  = 0
    nb_actes            : int  = 0
    nb_droits           : int  = 0
    risque_global       : str  = "Faible"
    risque_rgpd         : str  = "Modéré"
    communes            : List[IndicateursCommune] = field(default_factory=list)
    alertes_rgpd        : List[str] = field(default_factory=list)


# ════════════════════════════════════════════════════════════════════════════
# CALCULATEUR
# ════════════════════════════════════════════════════════════════════════════

class CalculateurIndicateurs:
    """
    Calcule et présente les indicateurs de risque cadastral.

    Usage
    ─────
    >>> calc = CalculateurIndicateurs(gc)
    >>> ind  = calc.calculer(chevauchements=chevauchements, alertes_ia=alertes)
    >>> calc.afficher(ind)
    >>> calc.exporter_html(ind, "rapports/dashboard.html")
    """

    def __init__(self, gc: GrapheCadastral):
        self.gc = gc
        self.g  = gc.g
        if _RICH:
            self.console = Console()

    # ── Calcul principal ──────────────────────────────────────────────────────

    def calculer(
        self,
        chevauchements: list | None = None,
        alertes_ia    : list | None = None,
    ) -> IndicateursGlobaux:
        """
        Calcule tous les indicateurs en interrogeant le graphe RDF.

        Paramètres
        ----------
        chevauchements : list[Chevauchement], optional
            Résultats du module de raisonnement géométrique.
        alertes_ia : list[AlerteFraude], optional
            Résultats du module de détection IA.
        """
        ind = IndicateursGlobaux(horodatage=datetime.now().isoformat())

        self._calc_base(ind)
        self._calc_communes(ind)
        self._calc_mutations(ind, alertes_ia)
        self._calc_chevauchements(ind, chevauchements)
        self._calc_risque_global(ind)
        self._calc_risque_rgpd(ind)

        return ind

    # ── Sous-calculateurs ─────────────────────────────────────────────────────

    def _q(self, sparql: str) -> list:
        """Exécute une requête SPARQL et retourne les lignes (compatible rdflib 7.x)."""
        from ..sparql.queries import PREFIXES
        try:
            result = self.g.query(PREFIXES + sparql)
            rows = []
            for row in result:
                rows.append(row)
            return rows
        except Exception as e:
            print(f"[indicateurs] Erreur SPARQL : {e}")
            return []

    def _safe_float(self, val) -> float:
        """Convertit une valeur rdflib en float, 0.0 si None ou NotBound."""
        if val is None:
            return 0.0
        s = str(val)
        if s in ("", "None") or "NotBound" in s:
            return 0.0
        try:
            return float(s)
        except (ValueError, TypeError):
            return 0.0

    def _safe_int(self, val) -> int:
        """Convertit une valeur rdflib en int, 0 si None ou NotBound."""
        if val is None:
            return 0
        s = str(val)
        if s in ("", "None") or "NotBound" in s:
            return 0
        try:
            return int(float(s))
        except (ValueError, TypeError):
            return 0

    def _calc_base(self, ind: IndicateursGlobaux) -> None:
        """Comptages de base depuis le graphe."""
        from rdflib.namespace import RDF
        from ..ontologie.namespaces import CADASTRE

        def count(cls_uri):
            return sum(1 for _ in self.g.subjects(RDF.type, CADASTRE[cls_uri]))

        ind.nb_parcelles     = count("Parcelle")
        ind.nb_proprietaires = count("PersonnePhysique") + count("PersonneMorale")
        ind.nb_actes         = count("ActeNotarie")
        ind.nb_droits        = count("Droit")

        # Parcelles titrées (comptage direct sans agrégat)
        titrées = set()
        from ..ontologie.namespaces import CADASTRE as C
        for p in self.g.subjects(RDF.type, C["Parcelle"]):
            if any(True for _ in self.g.objects(p, C["aPourTitre"])):
                titrées.add(p)
        ind.nb_titrées       = len(titrées)
        ind.nb_sans_titre    = max(0, ind.nb_parcelles - ind.nb_titrées)
        ind.taux_titrement_global = (
            round(ind.nb_titrées / ind.nb_parcelles * 100, 2)
            if ind.nb_parcelles > 0 else 0.0
        )

        # Superficie totale (itération directe)
        from ..ontologie.namespaces import CADASTRE as C2
        sup_total = 0.0
        for s in self.g.objects(None, C2["superficie"]):
            try:
                sup_total += float(str(s))
            except Exception:
                pass
        ind.superficie_totale_m2 = sup_total

        # Valeur totale + moyenne (itération directe)
        vals = []
        for v in self.g.objects(None, C2["valeurEstimee"]):
            try:
                vals.append(float(str(v)))
            except Exception:
                pass
        ind.valeur_totale_fcfa  = sum(vals)
        ind.valeur_moyenne_fcfa = sum(vals) / len(vals) if vals else 0.0

        # Nombre de communes (type Commune seulement, pas Province)
        ind.nb_communes = count("Commune")

    def _calc_communes(self, ind: IndicateursGlobaux) -> None:
        """Indicateurs par commune (itération RDF directe, sans agrégat SPARQL)."""
        from rdflib.namespace import RDF
        from ..ontologie.namespaces import CADASTRE as C, COMMUNE

        for c_uri in self.g.subjects(RDF.type, C["Commune"]):
            nom_vals  = list(self.g.objects(c_uri, C["nomCommune"]))
            code_vals = list(self.g.objects(c_uri, C["codeCommune"]))
            if not nom_vals:
                continue
            ic = IndicateursCommune(
                nom  = str(nom_vals[0]),
                code = str(code_vals[0]) if code_vals else "",
            )

            # Parcelles de cette commune
            parcelles_c = list(self.g.subjects(C["estSitueDans"], c_uri))
            ic.nb_parcelles = len(parcelles_c)

            for p in parcelles_c:
                # Superficie
                for s in self.g.objects(p, C["superficie"]):
                    try:
                        ic.superficie_m2 += float(str(s))
                    except Exception:
                        pass
                # Titrées + valeur
                for t in self.g.objects(p, C["aPourTitre"]):
                    ic.nb_titrées += 1
                    for v in self.g.objects(t, C["valeurEstimee"]):
                        try:
                            ic.valeur_fcfa += float(str(v))
                        except Exception:
                            pass
                    # Mutations
                    for m in self.g.objects(t, C["aMutation"]):
                        ic.nb_mutations += 1

            ic.taux_titrement = (
                round(ic.nb_titrées / ic.nb_parcelles * 100, 2)
                if ic.nb_parcelles > 0 else 0.0
            )
            ind.communes.append(ic)

        # Tri par nom
        ind.communes.sort(key=lambda x: x.nom)

    def _calc_mutations(
        self, ind: IndicateursGlobaux, alertes_ia: list | None
    ) -> None:
        from rdflib.namespace import RDF
        from ..ontologie.namespaces import CADASTRE as C
        ind.nb_mutations = sum(1 for _ in self.g.subjects(RDF.type, C["MutationFonciere"]))

        if alertes_ia:
            ind.nb_mutations_suspectes = sum(
                1 for a in alertes_ia if a.niveau != "Normal"
            )
        else:
            # Fallback : compte les mutations avec score > 0.5 dans le graphe
            r2 = self._q("""
                SELECT (COUNT(?m) AS ?n) WHERE {
                    ?m rdf:type              cadastre:MutationFonciere ;
                       cadastre:scoreAnomalie ?s .
                    FILTER (xsd:decimal(?s) > 0.5)
                }""")
            ind.nb_mutations_suspectes = int(str(r2[0][0])) if r2 and r2[0][0] else 0

        ind.taux_fraude = (
            round(ind.nb_mutations_suspectes / ind.nb_mutations * 100, 2)
            if ind.nb_mutations > 0 else 0.0
        )

    def _calc_chevauchements(
        self, ind: IndicateursGlobaux, chevauchements: list | None
    ) -> None:
        if chevauchements is not None:
            ind.nb_chevauchements = len(chevauchements)
            # Mise à jour par commune
            for ic in ind.communes:
                nb_c = sum(
                    1 for c in chevauchements
                    if ic.nom.lower() in c.nom_commune.lower()
                )
                ic.nb_chevauchements = nb_c
                if nb_c == 0:
                    ic.risque_chev = "Faible"
                elif nb_c <= 2:
                    ic.risque_chev = "Modéré"
                elif nb_c <= 5:
                    ic.risque_chev = "Élevé"
                else:
                    ic.risque_chev = "Critique"
        else:
            # Fallback : compte les triplets sfOverlaps
            from ..ontologie.namespaces import GEO
            ind.nb_chevauchements = sum(
                1 for _ in self.g.triples((None, GEO["sfOverlaps"], None))
            ) // 2  # symétrique

        total_parc = ind.nb_parcelles
        # Parcelles impliquées dans au moins un chevauchement
        parc_impliquees = ind.nb_chevauchements * 2  # approximation
        ind.taux_chevauchements = (
            round(min(100.0, parc_impliquees / total_parc * 100), 2)
            if total_parc > 0 else 0.0
        )

    def _calc_risque_global(self, ind: IndicateursGlobaux) -> None:
        """Calcule le niveau de risque global agrégé."""
        score = 0
        # Taux de titrement : plus c'est bas, plus le risque est élevé
        if ind.taux_titrement_global < 50:
            score += 3
        elif ind.taux_titrement_global < 75:
            score += 2
        elif ind.taux_titrement_global < 90:
            score += 1

        # Taux de fraude
        if ind.taux_fraude > 20:
            score += 3
        elif ind.taux_fraude > 10:
            score += 2
        elif ind.taux_fraude > 5:
            score += 1

        # Chevauchements
        if ind.nb_chevauchements > 10:
            score += 3
        elif ind.nb_chevauchements > 5:
            score += 2
        elif ind.nb_chevauchements > 0:
            score += 1

        if score >= 7:
            ind.risque_global = "Critique"
        elif score >= 4:
            ind.risque_global = "Élevé"
        elif score >= 2:
            ind.risque_global = "Modéré"
        else:
            ind.risque_global = "Faible"

    def _calc_risque_rgpd(self, ind: IndicateursGlobaux) -> None:
        """
        Évalue la sensibilité des données personnelles stockées dans le graphe.
        Données sensibles RGPD : date de naissance, CIN, téléphone, adresse.
        """
        from ..ontologie.namespaces import CADASTRE
        alertes = []

        # Compter les données sensibles présentes
        nb_ddn = sum(1 for _ in self.g.triples((None, CADASTRE["dateNaissanceProprietaire"], None)))
        nb_cin = sum(1 for _ in self.g.triples((None, CADASTRE["cinProprietaire"], None)))
        nb_tel = sum(1 for _ in self.g.triples((None, CADASTRE["telephoneProprietaire"], None)))
        nb_adr = sum(1 for _ in self.g.triples((None, CADASTRE["adresseProprietaire"], None)))

        if nb_ddn > 0:
            alertes.append(
                f"{nb_ddn} date(s) de naissance stockées en clair "
                f"(données sensibles Art. 9 RGPD – chiffrement recommandé)"
            )
        if nb_cin > 0:
            alertes.append(
                f"{nb_cin} numéro(s) CIN/RCCM présents "
                f"(identifiants officiels – accès restreint requis)"
            )
        if nb_tel > 0:
            alertes.append(
                f"{nb_tel} numéro(s) de téléphone stockés "
                f"(données personnelles – consentement requis)"
            )
        if nb_adr > 0:
            alertes.append(
                f"{nb_adr} adresse(s) postale(s) enregistrées "
                f"(données personnelles – durée de conservation à définir)"
            )

        ind.alertes_rgpd = alertes
        nb_issues = len(alertes)
        if nb_issues >= 4:
            ind.risque_rgpd = "Critique"
        elif nb_issues >= 3:
            ind.risque_rgpd = "Élevé"
        elif nb_issues >= 2:
            ind.risque_rgpd = "Modéré"
        else:
            ind.risque_rgpd = "Faible"

    # ── Affichage ─────────────────────────────────────────────────────────────

    def afficher(self, ind: IndicateursGlobaux) -> None:
        if _RICH:
            self._afficher_rich(ind)
        else:
            self._afficher_texte(ind)

    def _afficher_rich(self, ind: IndicateursGlobaux) -> None:
        c = self.console
        coul_risque = {
            "Faible": "green", "Modéré": "yellow",
            "Élevé": "orange3", "Critique": "red"
        }

        c.print(Panel(
            f"[bold]Tableau de bord – Gestion Foncière et Cadastrale[/bold]\n"
            f"Horodatage : {ind.horodatage}",
            border_style="blue",
        ))

        # KPI globaux
        kpi_table = Table(title="KPI Globaux", box=box.ROUNDED,
                          show_header=True, header_style="bold blue")
        kpi_table.add_column("Indicateur",    min_width=35)
        kpi_table.add_column("Valeur",         justify="right", min_width=20)

        kpi_table.add_row("Parcelles totales",            str(ind.nb_parcelles))
        kpi_table.add_row("  dont titrées",               str(ind.nb_titrées))
        kpi_table.add_row("  dont sans titre",
                          f"[yellow]{ind.nb_sans_titre}[/yellow]")
        kpi_table.add_row("Taux de titrement global",
                          f"[bold]{ind.taux_titrement_global:.1f} %[/bold]")
        kpi_table.add_row("Superficie cadastrée totale",
                          f"{ind.superficie_totale_m2:,.0f} m²")
        kpi_table.add_row("Valeur foncière totale",
                          f"{ind.valeur_totale_fcfa:,.0f} FCFA")
        kpi_table.add_row("Valeur foncière moyenne",
                          f"{ind.valeur_moyenne_fcfa:,.0f} FCFA")
        kpi_table.add_row("Propriétaires enregistrés",   str(ind.nb_proprietaires))
        kpi_table.add_row("Actes notariés",               str(ind.nb_actes))
        kpi_table.add_row("Mutations foncières",          str(ind.nb_mutations))
        kpi_table.add_row("  dont suspectes (IA)",
                          f"[red]{ind.nb_mutations_suspectes}[/red]  "
                          f"({ind.taux_fraude:.1f} %)")
        kpi_table.add_row("Chevauchements détectés",
                          f"[yellow]{ind.nb_chevauchements}[/yellow]  "
                          f"({ind.taux_chevauchements:.1f} % des parcelles)")
        cr = coul_risque.get(ind.risque_global, "white")
        kpi_table.add_row("Risque global",
                          f"[bold {cr}]{ind.risque_global}[/bold {cr}]")
        cr2 = coul_risque.get(ind.risque_rgpd, "white")
        kpi_table.add_row("Risque RGPD",
                          f"[{cr2}]{ind.risque_rgpd}[/{cr2}]")
        c.print(kpi_table)

        # Par commune
        if ind.communes:
            com_table = Table(title="Indicateurs par commune", box=box.SIMPLE,
                              show_header=True, header_style="bold cyan")
            com_table.add_column("Commune",         min_width=14)
            com_table.add_column("Parcelles",        justify="right")
            com_table.add_column("Titrées",          justify="right")
            com_table.add_column("Taux (%)",         justify="right")
            com_table.add_column("Superficie m²",    justify="right")
            com_table.add_column("Valeur FCFA",      justify="right")
            com_table.add_column("Mutations",        justify="right")
            com_table.add_column("Chev.",            justify="right")
            com_table.add_column("Risque Chev.",     justify="center")

            for ic in ind.communes:
                cr3 = coul_risque.get(ic.risque_chev, "white")
                taux_coul = "green" if ic.taux_titrement >= 80 else \
                            "yellow" if ic.taux_titrement >= 50 else "red"
                com_table.add_row(
                    ic.nom,
                    str(ic.nb_parcelles),
                    str(ic.nb_titrées),
                    f"[{taux_coul}]{ic.taux_titrement:.1f}[/{taux_coul}]",
                    f"{ic.superficie_m2:,.0f}",
                    f"{ic.valeur_fcfa:,.0f}",
                    str(ic.nb_mutations),
                    str(ic.nb_chevauchements),
                    f"[{cr3}]{ic.risque_chev}[/{cr3}]",
                )
            c.print(com_table)

        # Alertes RGPD
        if ind.alertes_rgpd:
            c.print(Panel(
                "\n".join(f"  ⚠ {a}" for a in ind.alertes_rgpd),
                title=f"[bold yellow]Sensibilité RGPD – Risque : {ind.risque_rgpd}[/bold yellow]",
                border_style="yellow",
            ))

    def _afficher_texte(self, ind: IndicateursGlobaux) -> None:
        print(f"\n{'='*60}")
        print(f" TABLEAU DE BORD CADASTRAL – {ind.horodatage}")
        print(f"{'='*60}")
        print(f"  Parcelles            : {ind.nb_parcelles} (titrées: {ind.nb_titrées})")
        print(f"  Taux de titrement    : {ind.taux_titrement_global:.1f} %")
        print(f"  Superficie totale    : {ind.superficie_totale_m2:,.0f} m²")
        print(f"  Valeur totale        : {ind.valeur_totale_fcfa:,.0f} FCFA")
        print(f"  Mutations            : {ind.nb_mutations} (suspectes: {ind.nb_mutations_suspectes})")
        print(f"  Chevauchements       : {ind.nb_chevauchements}")
        print(f"  Risque global        : {ind.risque_global}")
        print(f"  Risque RGPD          : {ind.risque_rgpd}")
        for a in ind.alertes_rgpd:
            print(f"    ⚠ {a}")

    # ── Exports ───────────────────────────────────────────────────────────────

    def exporter_json(
        self, ind: IndicateursGlobaux, chemin: str = "rapports/indicateurs.json"
    ) -> None:
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        data = {
            "horodatage"             : ind.horodatage,
            "nb_parcelles"           : ind.nb_parcelles,
            "nb_titrées"             : ind.nb_titrées,
            "nb_sans_titre"          : ind.nb_sans_titre,
            "taux_titrement_global"  : ind.taux_titrement_global,
            "superficie_totale_m2"   : ind.superficie_totale_m2,
            "valeur_totale_fcfa"     : ind.valeur_totale_fcfa,
            "valeur_moyenne_fcfa"    : ind.valeur_moyenne_fcfa,
            "nb_proprietaires"       : ind.nb_proprietaires,
            "nb_mutations"           : ind.nb_mutations,
            "nb_mutations_suspectes" : ind.nb_mutations_suspectes,
            "taux_fraude"            : ind.taux_fraude,
            "nb_chevauchements"      : ind.nb_chevauchements,
            "taux_chevauchements"    : ind.taux_chevauchements,
            "risque_global"          : ind.risque_global,
            "risque_rgpd"            : ind.risque_rgpd,
            "alertes_rgpd"           : ind.alertes_rgpd,
            "communes"               : [
                {
                    "nom"             : ic.nom,
                    "code"            : ic.code,
                    "nb_parcelles"    : ic.nb_parcelles,
                    "nb_titrées"      : ic.nb_titrées,
                    "taux_titrement"  : ic.taux_titrement,
                    "superficie_m2"   : ic.superficie_m2,
                    "valeur_fcfa"     : ic.valeur_fcfa,
                    "nb_mutations"    : ic.nb_mutations,
                    "nb_chevauchements": ic.nb_chevauchements,
                    "risque_chev"     : ic.risque_chev,
                }
                for ic in ind.communes
            ],
        }
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[indicateurs] JSON → {chemin}")

    def exporter_html(
        self, ind: IndicateursGlobaux, chemin: str = "rapports/dashboard.html"
    ) -> None:
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)

        coul_risque = {
            "Faible"  : "#27ae60",
            "Modéré"  : "#f39c12",
            "Élevé"   : "#e67e22",
            "Critique": "#e74c3c",
        }

        def badge(risque):
            coul = coul_risque.get(risque, "#95a5a6")
            return (f'<span style="background:{coul};color:white;'
                    f'padding:3px 10px;border-radius:12px;font-weight:bold">'
                    f'{risque}</span>')

        # Lignes communes
        rows_comm = ""
        for ic in ind.communes:
            taux_coul = "#27ae60" if ic.taux_titrement >= 80 \
                else "#f39c12" if ic.taux_titrement >= 50 else "#e74c3c"
            rows_comm += f"""
            <tr>
              <td><b>{ic.nom}</b> <small style="color:#888">{ic.code}</small></td>
              <td style="text-align:right">{ic.nb_parcelles}</td>
              <td style="text-align:right">{ic.nb_titrées}</td>
              <td style="text-align:right;color:{taux_coul};font-weight:bold">
                {ic.taux_titrement:.1f} %</td>
              <td style="text-align:right">{ic.superficie_m2:,.0f}</td>
              <td style="text-align:right">{ic.valeur_fcfa:,.0f}</td>
              <td style="text-align:right">{ic.nb_mutations}</td>
              <td style="text-align:right">{ic.nb_chevauchements}</td>
              <td style="text-align:center">{badge(ic.risque_chev)}</td>
            </tr>"""

        # Alertes RGPD
        alertes_html = "".join(
            f'<li>⚠ {a}</li>' for a in ind.alertes_rgpd
        ) or "<li>Aucune alerte.</li>"

        # Données graphiques
        comm_noms  = [ic.nom for ic in ind.communes]
        comm_taux  = [ic.taux_titrement for ic in ind.communes]
        comm_vals  = [ic.valeur_fcfa / 1_000_000 for ic in ind.communes]  # millions FCFA

        html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tableau de Bord – Gestion Foncière et Cadastrale</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:'Segoe UI',Arial,sans-serif;background:#f0f2f5;color:#2c3e50}}
    header{{background:#2c3e50;color:white;padding:20px 30px}}
    header h1{{font-size:1.6em}} header p{{opacity:.7;font-size:.9em}}
    .container{{padding:25px 30px}}
    .kpi-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:15px;margin:20px 0}}
    .kpi-card{{background:white;border-radius:10px;padding:18px;box-shadow:0 2px 8px rgba(0,0,0,.08);text-align:center}}
    .kpi-card .val{{font-size:1.9em;font-weight:700;margin:6px 0}}
    .kpi-card .lbl{{font-size:.82em;color:#7f8c8d;text-transform:uppercase;letter-spacing:.5px}}
    .charts{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:20px 0}}
    .chart-box{{background:white;border-radius:10px;padding:20px;box-shadow:0 2px 8px rgba(0,0,0,.08)}}
    table{{width:100%;border-collapse:collapse;background:white;border-radius:10px;
           overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.08);margin:20px 0}}
    th{{background:#2c3e50;color:white;padding:12px;text-align:left;font-size:.88em}}
    td{{padding:10px 12px;border-bottom:1px solid #f0f0f0;font-size:.88em}}
    .rgpd{{background:white;border-radius:10px;padding:20px;
           border-left:5px solid #f39c12;box-shadow:0 2px 8px rgba(0,0,0,.08);margin:20px 0}}
    .rgpd h3{{color:#e67e22;margin-bottom:10px}} .rgpd ul{{padding-left:20px;line-height:2}}
    footer{{text-align:center;padding:20px;color:#7f8c8d;font-size:.82em}}
  </style>
</head>
<body>
<header>
  <h1>🏛 Tableau de Bord – Gestion Foncière et Cadastrale</h1>
  <p>Modèle LADM (ISO 19152) · GeoSPARQL · PROV-O &nbsp;|&nbsp; {ind.horodatage}</p>
</header>

<div class="container">

  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="lbl">Parcelles</div>
      <div class="val">{ind.nb_parcelles}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Taux de titrement</div>
      <div class="val" style="color:{'#27ae60' if ind.taux_titrement_global>=75 else '#e74c3c'}">{ind.taux_titrement_global:.1f}%</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Sans titre</div>
      <div class="val" style="color:#e74c3c">{ind.nb_sans_titre}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Mutations</div>
      <div class="val">{ind.nb_mutations}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Suspectes (IA)</div>
      <div class="val" style="color:#e74c3c">{ind.nb_mutations_suspectes}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Chevauchements</div>
      <div class="val" style="color:#e67e22">{ind.nb_chevauchements}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Risque global</div>
      <div class="val">{badge(ind.risque_global)}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Risque RGPD</div>
      <div class="val">{badge(ind.risque_rgpd)}</div>
    </div>
    <div class="kpi-card">
      <div class="lbl">Valeur totale</div>
      <div class="val" style="font-size:1.1em">{ind.valeur_totale_fcfa/1_000_000:.0f}M<br><small>FCFA</small></div>
    </div>
  </div>

  <div class="charts">
    <div class="chart-box">
      <h3>Taux de titrement par commune (%)</h3>
      <canvas id="chartTaux"></canvas>
    </div>
    <div class="chart-box">
      <h3>Valeur foncière par commune (M FCFA)</h3>
      <canvas id="chartVal"></canvas>
    </div>
  </div>

  <h2 style="margin:20px 0 10px">Indicateurs par commune</h2>
  <table>
    <tr>
      <th>Commune</th><th>Parcelles</th><th>Titrées</th><th>Taux %</th>
      <th>Superficie m²</th><th>Valeur FCFA</th><th>Mutations</th>
      <th>Chev.</th><th>Risque Chev.</th>
    </tr>
    {rows_comm}
  </table>

  <div class="rgpd">
    <h3>⚠ Sensibilité RGPD – Risque : {ind.risque_rgpd}</h3>
    <ul>{alertes_html}</ul>
  </div>

</div>

<footer>Système de Gestion Immobilière et Cadastrale · ENS EZE · LADM ISO 19152</footer>

<script>
const noms  = {json.dumps(comm_noms,  ensure_ascii=False)};
const taux  = {json.dumps(comm_taux)};
const vals  = {json.dumps(comm_vals)};
const pal   = ['#3498db','#2ecc71','#e74c3c','#f39c12','#9b59b6'];

new Chart(document.getElementById('chartTaux'),{{
  type:'bar',
  data:{{labels:noms,datasets:[{{label:'Taux de titrement %',data:taux,
    backgroundColor:taux.map(t=>t>=80?'#27ae60':t>=50?'#f39c12':'#e74c3c')}}]}},
  options:{{scales:{{y:{{beginAtZero:true,max:100}}}},plugins:{{legend:{{position:'bottom'}}}}}}
}});

new Chart(document.getElementById('chartVal'),{{
  type:'doughnut',
  data:{{labels:noms,datasets:[{{label:'Valeur M FCFA',data:vals,backgroundColor:pal}}]}},
  options:{{plugins:{{legend:{{position:'bottom'}}}}}}
}});
</script>
</body>
</html>"""
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[indicateurs] Dashboard HTML → {chemin}")
