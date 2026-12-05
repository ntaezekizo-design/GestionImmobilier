"""
Détection de transactions foncières suspectes par apprentissage automatique.

Algorithmes utilisés
─────────────────────
1. Isolation Forest  (détection d'anomalies non supervisée)
   - Features : prix, ratio prix/valeur, fréquence mutations/titre,
     délai entre mutations, type de mutation encodé.

2. Z-score (détection statistique univariée des prix aberrants)

3. Règles métier complémentaires :
   - Prix ≤ 1 % de la valeur estimée → suspect
   - Plus de 3 mutations sur un même titre en < 90 jours → suspect
   - Mutation donation avec prix > 0 → incohérence

Résultats réinjectés dans le graphe RDF via cadastre:scoreAnomalie.
"""

from __future__ import annotations

import csv
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any

import numpy as np

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    _SKLEARN = True
except ImportError:
    _SKLEARN = False

try:
    from scipy import stats as scipy_stats
    _SCIPY = True
except ImportError:
    _SCIPY = False

try:
    from rich.console import Console
    from rich.table   import Table
    from rich.panel   import Panel
    _RICH = True
except ImportError:
    _RICH = False

from rdflib import URIRef, Literal
from rdflib.namespace import XSD

from ..donnees.graphe import GrapheCadastral
from ..ontologie.namespaces import CADASTRE, ACTIVITE


# ════════════════════════════════════════════════════════════════════════════
# STRUCTURES DE DONNÉES
# ════════════════════════════════════════════════════════════════════════════

@dataclass
class AlerteFraude:
    """Représente une alerte de transaction suspecte."""
    mutation_id      : str
    type_mutation    : str
    date_mutation    : str
    prix_mutation    : float
    valeur_estimee   : float
    ratio_prix_valeur: float          # prix / valeur_estimee
    score_isolation  : float          # score Isolation Forest [0-1]
    score_zscore     : float          # z-score du prix
    score_regles     : float          # score règles métier [0-1]
    score_final      : float          # score agrégé [0-1]
    vendeur          : str
    acheteur         : str
    numero_titre     : str
    raisons          : List[str] = field(default_factory=list)
    niveau           : str = "Normal" # Normal / Suspect / Critique


# ════════════════════════════════════════════════════════════════════════════
# DÉTECTEUR PRINCIPAL
# ════════════════════════════════════════════════════════════════════════════

class DetecteurFraude:
    """
    Analyse les mutations foncières et détecte les transactions suspectes.

    Usage
    ─────
    >>> det = DetecteurFraude(gc)
    >>> alertes = det.analyser()
    >>> det.afficher(alertes)
    >>> det.injecter_scores(alertes)
    """

    SEUIL_SUSPECT  = 0.5
    SEUIL_CRITIQUE = 0.75

    def __init__(self, gc: GrapheCadastral):
        self.gc = gc
        self.g  = gc.g
        if _RICH:
            self.console = Console()

    # ── Pipeline principal ────────────────────────────────────────────────────

    def analyser(self) -> List[AlerteFraude]:
        """
        Exécute l'analyse complète et retourne les alertes triées par score.
        """
        # 1. Extraction des données depuis le graphe
        mutations = self._extraire_mutations()
        if not mutations:
            print("[ia] Aucune mutation trouvée dans le graphe.")
            return []

        print(f"[ia] {len(mutations)} mutations extraites pour analyse.")

        # 2. Features engineering
        features, meta = self._construire_features(mutations)

        # 3. Scores
        scores_iso  = self._score_isolation_forest(features)
        scores_zsco = self._score_zscore(features)
        scores_regl_full = self._score_regles_metier(mutations)

        # 4. Score final agrégé (pondéré)
        alertes = []
        for i, m in enumerate(mutations):
            s_iso  = scores_iso[i]  if scores_iso  else 0.0
            s_z    = scores_zsco[i] if scores_zsco else 0.0

            # Dépaqueter le tuple (score, r4, r5, r6)
            regl_tuple = scores_regl_full[i]
            s_r    = regl_tuple[0]
            r4, r5, r6 = regl_tuple[1], regl_tuple[2], regl_tuple[3]

            # Pondération : Isolation Forest 40%, Z-score 30%, Règles 30%
            score_final = round(0.40 * s_iso + 0.30 * s_z + 0.30 * s_r, 4)

            raisons = self._expliquer(m, s_iso, s_z, s_r, r4, r5, r6)
            niveau  = self._niveau(score_final)

            alerte = AlerteFraude(
                mutation_id      = m["mutation_id"],
                type_mutation    = m["type_mutation"],
                date_mutation    = m["date_mutation"],
                prix_mutation    = m["prix"],
                valeur_estimee   = m["valeur_estimee"],
                ratio_prix_valeur= m["ratio_prix_valeur"],
                score_isolation  = round(s_iso, 4),
                score_zscore     = round(s_z, 4),
                score_regles     = round(s_r, 4),
                score_final      = score_final,
                vendeur          = m["nom_vendeur"],
                acheteur         = m["nom_acheteur"],
                numero_titre     = m["numero_titre"],
                raisons          = raisons,
                niveau           = niveau,
            )
            alertes.append(alerte)

        alertes.sort(key=lambda a: -a.score_final)
        suspects = [a for a in alertes if a.niveau != "Normal"]
        print(f"[ia] {len(suspects)} alerte(s) : "
              f"{sum(1 for a in alertes if a.niveau=='Critique')} critique(s), "
              f"{sum(1 for a in alertes if a.niveau=='Suspect')} suspect(s).")
        return alertes

    # ── Extraction depuis le graphe ───────────────────────────────────────────

    def _extraire_mutations(self) -> List[Dict]:
        from ..sparql.queries import PREFIXES
        query = PREFIXES + """
        SELECT ?mut ?type ?date ?prix ?titre ?numTitre ?valeur
               ?vendeur ?nomVendeur ?acheteur ?nomAcheteur
        WHERE {
            ?mut rdf:type              cadastre:MutationFonciere ;
                 cadastre:typeMutation  ?type ;
                 cadastre:dateMutation  ?date ;
                 cadastre:prixMutation  ?prix ;
                 cadastre:aMutation     ?titre ;
                 cadastre:vendeurMutation  ?vendeur ;
                 cadastre:acheteurMutation ?acheteur .
            ?titre   cadastre:numeroTitre   ?numTitre ;
                     cadastre:valeurEstimee  ?valeur .
            ?vendeur  cadastre:nomProprietaire ?nomVendeur .
            ?acheteur cadastre:nomProprietaire ?nomAcheteur .
        }
        ORDER BY ?titre ?date
        """
        rows = []
        try:
            for r in self.g.query(query):
                prix = float(str(r[3])) if r[3] else 0.0
                valeur = float(str(r[6])) if r[6] else 0.0
                ratio = prix / valeur if valeur > 0 else 0.0
                rows.append({
                    "mutation_id"     : str(r[0]),
                    "type_mutation"   : str(r[1]),
                    "date_mutation"   : str(r[2]),
                    "prix"            : prix,
                    "titre_uri"       : str(r[4]),
                    "numero_titre"    : str(r[5]),
                    "valeur_estimee"  : valeur,
                    "ratio_prix_valeur": ratio,
                    "vendeur_uri"     : str(r[7]),
                    "nom_vendeur"     : str(r[8]),
                    "acheteur_uri"    : str(r[9]),
                    "nom_acheteur"    : str(r[10]),
                })
        except Exception as e:
            print(f"[ia] Erreur extraction : {e}")
        return rows

    # ── Feature engineering ───────────────────────────────────────────────────

    def _construire_features(self, mutations: List[Dict]):
        """
        Construit la matrice de features pour le modèle ML.

        Features :
          0 : log(prix + 1)
          1 : ratio prix / valeur estimée
          2 : fréquence de mutation sur ce titre (nb mutations / titre)
          3 : type de mutation encodé (Vente=1, Donation=0, Héritage=0.5, autre=0.3)
          4 : z-score du prix sur l'ensemble
        """
        # Comptage mutations par titre
        freq: Dict[str, int] = {}
        for m in mutations:
            freq[m["titre_uri"]] = freq.get(m["titre_uri"], 0) + 1

        type_enc = {"Vente": 1.0, "Donation": 0.0, "Héritage": 0.5,
                    "Échange": 0.7, "Echange": 0.7}

        prix_arr = np.array([m["prix"] for m in mutations], dtype=float)
        prix_mean = prix_arr.mean() if len(prix_arr) > 1 else 1.0
        prix_std  = prix_arr.std()  if len(prix_arr) > 1 else 1.0
        if prix_std == 0:
            prix_std = 1.0

        features = []
        meta = []
        for m in mutations:
            log_prix  = np.log1p(m["prix"])
            ratio     = m["ratio_prix_valeur"]
            freq_tit  = freq.get(m["titre_uri"], 1) / max(freq.values())
            enc_type  = type_enc.get(m["type_mutation"], 0.3)
            z_prix    = abs((m["prix"] - prix_mean) / prix_std)

            features.append([log_prix, ratio, freq_tit, enc_type, z_prix])
            meta.append({"freq": freq.get(m["titre_uri"], 1)})

        return np.array(features, dtype=float), meta

    # ── Scores ────────────────────────────────────────────────────────────────

    def _score_isolation_forest(self, features: np.ndarray) -> List[float]:
        """Score Isolation Forest normalisé entre 0 et 1 (1 = très anomal)."""
        if not _SKLEARN or len(features) < 5:
            return [0.0] * len(features)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                scaler = StandardScaler()
                X = scaler.fit_transform(features)
                model = IsolationForest(
                    n_estimators=200,
                    contamination=0.10,  # 10 % — estimation réaliste pour données cadastrales
                    random_state=42,
                    max_features=1.0,
                )
                model.fit(X)
                # score_samples retourne des valeurs négatives (plus négatif = plus anomal)
                raw = model.score_samples(X)
                # Normalisation [0,1] : 0=normal, 1=anomal
                min_r, max_r = raw.min(), raw.max()
                if max_r == min_r:
                    return [0.0] * len(features)
                normalized = 1.0 - (raw - min_r) / (max_r - min_r)
                return normalized.tolist()
        except Exception as e:
            print(f"[ia] Isolation Forest erreur : {e}")
            return [0.0] * len(features)

    def _score_zscore(self, features: np.ndarray) -> List[float]:
        """
        Z-score normalisé sur le prix (feature 0 = log_prix).
        Score = min(1, |z| / 3)  → 1 si z ≥ 3 écarts-types.
        """
        if not _SCIPY or len(features) < 3:
            # Fallback manuel
            vals = features[:, 0]
            mean, std = vals.mean(), vals.std()
            if std == 0:
                return [0.0] * len(features)
            return [min(1.0, abs(v - mean) / (3 * std)) for v in vals]
        try:
            vals  = features[:, 0]
            zs    = np.abs(scipy_stats.zscore(vals))
            return [float(min(1.0, z / 3.0)) for z in zs]
        except Exception:
            return [0.0] * len(features)

    def _score_regles_metier(self, mutations: List[Dict]) -> List[float]:
        """
        Règles métier cadastrales.
        Chaque règle déclenchée ajoute un score partiel.
        Score final clampé à [0, 1].
        """
        # Compter mutations par titre et par fenêtre de 90 jours
        from datetime import date as Date, timedelta

        titre_dates: Dict[str, list] = {}
        for m in mutations:
            titre_dates.setdefault(m["titre_uri"], []).append(m["date_mutation"])

        scores = []
        for m in mutations:
            s = 0.0
            raisons_debug = []

            # Règle 1 : prix ≤ 1 % de la valeur estimée pour une vente
            if (m["type_mutation"] == "Vente"
                    and m["valeur_estimee"] > 0
                    and m["prix"] > 0
                    and m["ratio_prix_valeur"] < 0.01):
                s += 0.5
                raisons_debug.append("prix < 1% valeur")

            # Règle 2 : prix = 0 pour une vente
            if m["type_mutation"] == "Vente" and m["prix"] == 0:
                s += 0.4

            # Règle 3 : donation avec prix > 0
            if m["type_mutation"] == "Donation" and m["prix"] > 0:
                s += 0.3

            # Règle 4 : fréquence élevée (> 2 mutations sur même titre en 90 j)
            dates_titre = titre_dates.get(m["titre_uri"], [])
            r4_triggered = False
            if len(dates_titre) > 2:
                try:
                    dt_ref = Date.fromisoformat(m["date_mutation"])
                    proches = sum(
                        1 for dt_str in dates_titre
                        if abs((Date.fromisoformat(dt_str) - dt_ref).days) <= 90
                    )
                    if proches >= 3:
                        s += 0.35
                        r4_triggered = True
                except Exception:
                    pass

            # Règle 5 : même vendeur et acheteur sur mutations successives
            # (flip rapide = revente à quelqu'un qui revend)
            same_parties = sum(
                1 for other in mutations
                if other["titre_uri"] == m["titre_uri"]
                and other["mutation_id"] != m["mutation_id"]
                and (other["acheteur_uri"] == m["vendeur_uri"]
                     or other["vendeur_uri"] == m["acheteur_uri"])
            )
            r5_triggered = False
            if same_parties >= 2:
                s += 0.25
                r5_triggered = True

            # Règle 6 : prix anormalement élevé (> 500 M FCFA pour une transaction)
            r6_triggered = False
            if m["prix"] > 500_000_000:
                s += 0.3
                r6_triggered = True

            scores.append((min(1.0, s), r4_triggered, r5_triggered, r6_triggered))
        return scores

    # ── Explication ───────────────────────────────────────────────────────────

    def _expliquer(
        self, m: Dict,
        s_iso: float, s_z: float, s_r: float,
        r4: bool = False, r5: bool = False, r6: bool = False,
    ) -> List[str]:
        raisons = []
        if s_iso > 0.6:
            raisons.append(f"Score Isolation Forest élevé ({s_iso:.2f})")
        if s_z > 0.6:
            raisons.append(f"Prix statistiquement aberrant (z-score normalisé {s_z:.2f})")
        if m["type_mutation"] == "Vente" and m["valeur_estimee"] > 0:
            if m["ratio_prix_valeur"] < 0.01:
                raisons.append(
                    f"Prix ({m['prix']:,.0f} FCFA) < 1% de la valeur estimée "
                    f"({m['valeur_estimee']:,.0f} FCFA)"
                )
        if m["type_mutation"] == "Donation" and m["prix"] > 0:
            raisons.append("Donation avec prix non nul (incohérence juridique)")
        if m["type_mutation"] == "Vente" and m["prix"] == 0:
            raisons.append("Vente déclarée à prix zéro")
        if r4:
            raisons.append("Fréquence anormale : ≥ 3 mutations sur ce titre en 90 jours (flip rapide)")
        if r5:
            raisons.append("Transfert circulaire détecté : mêmes parties sur mutations successives")
        if r6:
            raisons.append(f"Prix très élevé ({m['prix']:,.0f} FCFA > 500 M) — surveillance renforcée")
        return raisons if raisons else ["Profil statistiquement atypique (aucune règle spécifique déclenchée)"]

    def _niveau(self, score: float) -> str:
        if score >= self.SEUIL_CRITIQUE:
            return "Critique"
        if score >= self.SEUIL_SUSPECT:
            return "Suspect"
        return "Normal"

    # ── Injection RDF ─────────────────────────────────────────────────────────

    def injecter_scores(self, alertes: List[AlerteFraude]) -> int:
        """Met à jour cadastre:scoreAnomalie dans le graphe pour chaque mutation."""
        g = self.g
        n = 0
        for a in alertes:
            uri = URIRef(a.mutation_id)
            # Supprime l'ancien score
            g.remove((uri, CADASTRE["scoreAnomalie"], None))
            g.add((uri, CADASTRE["scoreAnomalie"],
                   Literal(str(a.score_final), datatype=XSD.decimal)))
            n += 1
        print(f"[ia] {n} score(s) injecté(s) dans le graphe RDF.")
        return n

    # ── Affichage ─────────────────────────────────────────────────────────────

    def afficher(
        self,
        alertes: List[AlerteFraude],
        seuil: float | None = None,
    ) -> None:
        """Affiche uniquement les alertes dont le score dépasse le seuil."""
        seuil   = seuil or self.SEUIL_SUSPECT
        filtres = [a for a in alertes if a.score_final >= seuil]

        if _RICH:
            self._afficher_rich(alertes, filtres)
        else:
            self._afficher_texte(filtres)

    def _afficher_rich(
        self, toutes: List[AlerteFraude], filtres: List[AlerteFraude]
    ) -> None:
        c = self.console
        nb_crit = sum(1 for a in toutes if a.niveau == "Critique")
        nb_sus  = sum(1 for a in toutes if a.niveau == "Suspect")

        c.print(Panel(
            f"[bold]Mutations analysées : {len(toutes)}[/bold]\n"
            f"🔴 Critique : [bold red]{nb_crit}[/bold red]   "
            f"🟠 Suspect  : [bold yellow]{nb_sus}[/bold yellow]   "
            f"🟢 Normal   : {len(toutes) - nb_crit - nb_sus}",
            title="[bold]Détection IA – Transactions Suspectes[/bold]",
            border_style="red" if nb_crit else "yellow" if nb_sus else "green",
        ))

        if not filtres:
            c.print("[green]Aucune alerte au-dessus du seuil.[/green]")
            return

        table = Table(show_header=True, header_style="bold red", border_style="dim")
        table.add_column("Niveau",    width=10)
        table.add_column("Score",     justify="right", width=7)
        table.add_column("Mutation",  width=12)
        table.add_column("Titre",     width=20)
        table.add_column("Type",      width=10)
        table.add_column("Date",      width=12)
        table.add_column("Prix FCFA", justify="right", width=16)
        table.add_column("Val. FCFA", justify="right", width=16)
        table.add_column("Raisons",   width=50)

        couleurs = {"Critique": "red", "Suspect": "yellow", "Normal": "green"}
        for a in filtres:
            coul = couleurs.get(a.niveau, "white")
            mid  = a.mutation_id.rsplit("/", 1)[-1]
            table.add_row(
                f"[{coul}]{a.niveau}[/{coul}]",
                f"[{coul}]{a.score_final:.3f}[/{coul}]",
                mid,
                a.numero_titre,
                a.type_mutation,
                a.date_mutation,
                f"{a.prix_mutation:,.0f}",
                f"{a.valeur_estimee:,.0f}",
                " | ".join(a.raisons)[:80],
            )
        c.print(table)

    def _afficher_texte(self, filtres: List[AlerteFraude]) -> None:
        print(f"\n=== {len(filtres)} alerte(s) de fraude ===")
        for a in filtres:
            print(f"[{a.niveau}] score={a.score_final:.3f} | {a.mutation_id.rsplit('/',1)[-1]}"
                  f" | {a.numero_titre} | {a.type_mutation} | {a.date_mutation}"
                  f" | prix={a.prix_mutation:,.0f} FCFA")
            for r in a.raisons:
                print(f"   → {r}")

    # ── Export ────────────────────────────────────────────────────────────────

    def exporter_csv(
        self,
        alertes: List[AlerteFraude],
        chemin: str = "rapports/alertes_fraude.csv",
        seuil: float = 0.0,
    ) -> None:
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        champs = [
            "niveau", "score_final", "score_isolation", "score_zscore",
            "score_regles", "mutation_id", "numero_titre", "type_mutation",
            "date_mutation", "prix_mutation", "valeur_estimee",
            "ratio_prix_valeur", "vendeur", "acheteur", "raisons",
        ]
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=champs, delimiter=";",
                                    extrasaction="ignore")
            writer.writeheader()
            for a in alertes:
                if a.score_final >= seuil:
                    writer.writerow({
                        "niveau"           : a.niveau,
                        "score_final"      : a.score_final,
                        "score_isolation"  : a.score_isolation,
                        "score_zscore"     : a.score_zscore,
                        "score_regles"     : a.score_regles,
                        "mutation_id"      : a.mutation_id.rsplit("/", 1)[-1],
                        "numero_titre"     : a.numero_titre,
                        "type_mutation"    : a.type_mutation,
                        "date_mutation"    : a.date_mutation,
                        "prix_mutation"    : a.prix_mutation,
                        "valeur_estimee"   : a.valeur_estimee,
                        "ratio_prix_valeur": round(a.ratio_prix_valeur, 6),
                        "vendeur"          : a.vendeur,
                        "acheteur"         : a.acheteur,
                        "raisons"          : " | ".join(a.raisons),
                    })
        print(f"[ia] Alertes exportées → {chemin}")

    def generer_rapport_html(
        self,
        alertes: List[AlerteFraude],
        chemin: str = "rapports/rapport_ia.html",
    ) -> None:
        """Génère un rapport HTML avec histogramme des scores."""
        Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        suspects = [a for a in alertes if a.niveau != "Normal"]
        lignes_html = ""
        for a in suspects:
            coul = "#e74c3c" if a.niveau == "Critique" else "#e67e22"
            lignes_html += f"""
            <tr>
              <td style="color:{coul};font-weight:bold">{a.niveau}</td>
              <td>{a.score_final:.4f}</td>
              <td>{a.mutation_id.rsplit('/',1)[-1]}</td>
              <td>{a.numero_titre}</td>
              <td>{a.type_mutation}</td>
              <td>{a.date_mutation}</td>
              <td style="text-align:right">{a.prix_mutation:,.0f}</td>
              <td style="text-align:right">{a.valeur_estimee:,.0f}</td>
              <td>{' | '.join(a.raisons)}</td>
            </tr>"""

        # Distribution des scores
        scores_str = ", ".join(f"{a.score_final:.4f}" for a in alertes)

        html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <title>Rapport IA – Détection de Fraude Cadastrale</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 30px; background: #f5f5f5; }}
    h1 {{ color: #2c3e50; }}
    .kpi {{ display: flex; gap: 20px; margin: 20px 0; }}
    .kpi-box {{ background: white; border-radius: 8px; padding: 20px 30px;
                box-shadow: 0 2px 6px rgba(0,0,0,.1); text-align: center; }}
    .kpi-box .val {{ font-size: 2em; font-weight: bold; }}
    .crit {{ color: #e74c3c; }} .susp {{ color: #e67e22; }} .norm {{ color: #27ae60; }}
    table {{ width: 100%; border-collapse: collapse; background: white;
             box-shadow: 0 2px 6px rgba(0,0,0,.1); }}
    th {{ background: #2c3e50; color: white; padding: 10px; text-align: left; }}
    td {{ padding: 8px 10px; border-bottom: 1px solid #eee; font-size: .9em; }}
    tr:hover {{ background: #f9f9f9; }}
    canvas {{ max-width: 600px; margin: 20px 0; }}
  </style>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
  <h1>🔍 Rapport IA – Détection de Transactions Foncières Suspectes</h1>
  <p>Modèles : <b>Isolation Forest</b> + Z-score + Règles métier cadastrales</p>

  <div class="kpi">
    <div class="kpi-box"><div class="val">{len(alertes)}</div>Mutations analysées</div>
    <div class="kpi-box"><div class="val crit">{sum(1 for a in alertes if a.niveau=='Critique')}</div>Critiques</div>
    <div class="kpi-box"><div class="val susp">{sum(1 for a in alertes if a.niveau=='Suspect')}</div>Suspectes</div>
    <div class="kpi-box"><div class="val norm">{sum(1 for a in alertes if a.niveau=='Normal')}</div>Normales</div>
  </div>

  <canvas id="hist"></canvas>
  <script>
    const scores = [{scores_str}];
    const bins = Array.from({{length:10}},(_,i)=>i/10);
    const counts = bins.map(b => scores.filter(s=>s>=b && s<b+0.1).length);
    new Chart(document.getElementById('hist'), {{
      type:'bar',
      data:{{
        labels: bins.map(b=>`${{(b).toFixed(1)}}–${{(b+0.1).toFixed(1)}}`),
        datasets:[{{label:'Distribution des scores d'anomalie',
          data:counts,
          backgroundColor:bins.map(b=>b>=0.75?'#e74c3c':b>=0.5?'#e67e22':'#27ae60')}}]
      }},
      options:{{plugins:{{legend:{{position:'bottom'}}}},scales:{{y:{{beginAtZero:true}}}}}}
    }});
  </script>

  <h2>Alertes détectées ({len(suspects)})</h2>
  <table>
    <tr>
      <th>Niveau</th><th>Score</th><th>ID Mutation</th><th>Titre</th>
      <th>Type</th><th>Date</th><th>Prix (FCFA)</th><th>Valeur (FCFA)</th><th>Raisons</th>
    </tr>
    {lignes_html}
  </table>
</body>
</html>"""
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[ia] Rapport HTML → {chemin}")
