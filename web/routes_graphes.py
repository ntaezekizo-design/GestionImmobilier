"""
Routes Flask pour les graphes et visualisations statistiques.

Graphes disponibles :
  1. Taux de titrement par commune (barres)
  2. Valeur foncière par province (donut + barres)
  3. Évolution des mutations dans le temps (courbe)
  4. Répartition des usages des parcelles (donut)
  5. Répartition des types de mutations (barres horizontales)
  6. Réseau de propriété : propriétaires ↔ titres (graphe de nœuds)
  7. Radar des indicateurs de risque par province
  8. Distribution des prix de mutation (histogramme)
  9. Chevauchements : surface et gravité (bulles)
 10. Historique PROV-O d'une parcelle (timeline)
"""

import json
from collections import defaultdict
from flask import render_template, request

from .graphe_singleton import get_graphe
from gestion_immobiliere.indicateurs.calculateur import CalculateurIndicateurs
from gestion_immobiliere.raisonnement.detecteur  import DetecteurChevauchements


def register_graphes_routes(app, cache):

    # ── Portail des graphes ──────────────────────────────────────────────────
    @app.route("/graphes")
    def graphes():
        return render_template("graphes/portail.html")

    # ════════════════════════════════════════════════════════════════════════
    # 1. TAUX DE TITREMENT PAR COMMUNE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/titrement")
    @cache.cached(timeout=180)
    def graphe_titrement():
        gc   = get_graphe()
        calc = CalculateurIndicateurs(gc)
        ind  = calc.calculer()

        # Tri par taux croissant pour lecture facile
        communes = sorted(ind.communes, key=lambda c: c.taux_titrement)
        data = {
            "noms"   : [c.nom for c in communes],
            "taux"   : [c.taux_titrement for c in communes],
            "titrées": [c.nb_titrées for c in communes],
            "total"  : [c.nb_parcelles for c in communes],
            "couleurs": [
                "#198754" if c.taux_titrement >= 80 else
                "#ffc107" if c.taux_titrement >= 50 else
                "#dc3545"
                for c in communes
            ],
        }
        return render_template(
            "graphes/titrement.html",
            data=json.dumps(data, ensure_ascii=False),
            taux_global=ind.taux_titrement_global,
            nb_sans_titre=ind.nb_sans_titre,
            nb_total=ind.nb_parcelles,
        )

    # ════════════════════════════════════════════════════════════════════════
    # 2. VALEUR FONCIÈRE PAR COMMUNE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/valeur")
    @cache.cached(timeout=180)
    def graphe_valeur():
        gc   = get_graphe()
        calc = CalculateurIndicateurs(gc)
        ind  = calc.calculer()

        communes = sorted(ind.communes, key=lambda c: -c.valeur_fcfa)
        palette  = ["#0d6efd","#198754","#ffc107","#fd7e14","#dc3545",
                    "#6610f2","#20c997","#0dcaf0","#6c757d","#343a40"]

        data = {
            "noms"   : [c.nom for c in communes],
            "vals_m" : [round(c.valeur_fcfa / 1_000_000, 2) for c in communes],
            "vals_par_parc": [
                round(c.valeur_fcfa / c.nb_parcelles / 1_000_000, 2)
                if c.nb_parcelles > 0 else 0
                for c in communes
            ],
            "couleurs": palette[:len(communes)],
        }
        return render_template(
            "graphes/valeur.html",
            data=json.dumps(data, ensure_ascii=False),
            valeur_totale=ind.valeur_totale_fcfa,
            valeur_moyenne=ind.valeur_moyenne_fcfa,
        )

    # ════════════════════════════════════════════════════════════════════════
    # 3. ÉVOLUTION DES MUTATIONS DANS LE TEMPS
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/mutations_temps")
    @cache.cached(timeout=180)
    def graphe_mutations_temps():
        gc = get_graphe()
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = list(gc.g.query(PREFIXES + """
            SELECT ?date ?type ?prix WHERE {
                ?m rdf:type              cadastre:MutationFonciere ;
                   cadastre:dateMutation  ?date ;
                   cadastre:typeMutation  ?type ;
                   cadastre:prixMutation  ?prix .
            } ORDER BY ?date
        """))

        # Agrégation par année
        par_annee   = defaultdict(int)
        prix_annee  = defaultdict(float)
        types_count = defaultdict(int)

        for row in rows:
            try:
                annee = str(row[0])[:4]
                par_annee[annee]  += 1
                prix_annee[annee] += float(str(row[2])) if row[2] else 0
                types_count[str(row[1])] += 1
            except Exception:
                pass

        annees = sorted(par_annee.keys())
        data = {
            "annees"      : annees,
            "nb_mutations": [par_annee[a] for a in annees],
            "prix_m"      : [round(prix_annee[a] / 1_000_000, 1) for a in annees],
            "types_labels": list(types_count.keys()),
            "types_counts": list(types_count.values()),
        }
        return render_template(
            "graphes/mutations_temps.html",
            data=json.dumps(data, ensure_ascii=False),
            total_mutations=len(rows),
        )

    # ════════════════════════════════════════════════════════════════════════
    # 4. RÉPARTITION DES USAGES
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/usages")
    @cache.cached(timeout=180)
    def graphe_usages():
        gc = get_graphe()
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = list(gc.g.query(PREFIXES + """
            SELECT ?usage (COUNT(?p) AS ?n)
                   (SUM(xsd:decimal(?sup)) AS ?surf)
            WHERE {
                ?p rdf:type             cadastre:Parcelle ;
                   cadastre:usageParcelle ?usage ;
                   cadastre:superficie    ?sup .
            } GROUP BY ?usage ORDER BY DESC(?n)
        """))

        usages = []
        counts = []
        surfs  = []
        for row in rows:
            try:
                u = str(row[0])
                n = int(str(row[1])) if row[1] else 0
                s = float(str(row[2])) if row[2] else 0.0
                if n > 0:
                    usages.append(u)
                    counts.append(n)
                    surfs.append(round(s, 0))
            except Exception:
                pass

        palette = ["#0d6efd","#198754","#ffc107","#fd7e14",
                   "#dc3545","#6610f2","#20c997"]
        data = {
            "usages"  : usages,
            "counts"  : counts,
            "surfs"   : surfs,
            "couleurs": palette[:len(usages)],
        }
        return render_template(
            "graphes/usages.html",
            data=json.dumps(data, ensure_ascii=False),
        )

    # ════════════════════════════════════════════════════════════════════════
    # 5. RÉSEAU DE PROPRIÉTÉ (graphe de nœuds)
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/reseau")
    @cache.cached(timeout=180)
    def graphe_reseau():
        gc = get_graphe()
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = list(gc.g.query(PREFIXES + """
            SELECT ?proprio ?nomProprio ?titre ?numTitre ?parcelle ?numParc
            WHERE {
                ?titre  rdf:type                 cadastre:TitreFoncier ;
                        cadastre:numeroTitre       ?numTitre ;
                        cadastre:aPourProprietaire ?proprio .
                ?proprio cadastre:nomProprietaire ?nomProprio .
                OPTIONAL {
                    ?parcelle cadastre:aPourTitre    ?titre ;
                              cadastre:numeroParcelle ?numParc .
                }
            }
        """))

        nodes = {}   # id -> {id, label, group, size}
        edges = []   # {from, to}

        for row in rows:
            pid   = str(row[0]).rsplit("/", 1)[-1]
            pnom  = str(row[1])[:25]
            tid   = str(row[2]).rsplit("/", 1)[-1]
            tnum  = str(row[3])
            parc  = str(row[4]).rsplit("/", 1)[-1] if row[4] else None
            pnum  = str(row[5]) if row[5] else None

            # Nœud propriétaire
            if pid not in nodes:
                nodes[pid] = {"id": pid, "label": pnom,
                              "group": "proprietaire", "size": 20}
            # Nœud titre
            if tid not in nodes:
                nodes[tid] = {"id": tid, "label": tnum,
                              "group": "titre", "size": 14}
            edges.append({"from": pid, "to": tid})

            # Nœud parcelle
            if parc and parc not in nodes:
                nodes[parc] = {"id": parc, "label": pnum or parc,
                               "group": "parcelle", "size": 10}
            if parc:
                edges.append({"from": tid, "to": parc})

        # Mutations : liens entre propriétaires
        mut_rows = list(gc.g.query(PREFIXES + """
            SELECT ?vendeur ?nomV ?acheteur ?nomA ?date WHERE {
                ?m rdf:type              cadastre:MutationFonciere ;
                   cadastre:vendeurMutation  ?vendeur ;
                   cadastre:acheteurMutation ?acheteur ;
                   cadastre:dateMutation     ?date .
                ?vendeur  cadastre:nomProprietaire ?nomV .
                ?acheteur cadastre:nomProprietaire ?nomA .
            }
        """))
        for row in mut_rows:
            vid = str(row[0]).rsplit("/", 1)[-1]
            aid = str(row[2]).rsplit("/", 1)[-1]
            if vid in nodes and aid in nodes:
                edges.append({"from": vid, "to": aid,
                              "label": str(row[4])[:10],
                              "group": "mutation"})

        data = {
            "nodes": list(nodes.values()),
            "edges": edges,
        }
        return render_template(
            "graphes/reseau.html",
            data=json.dumps(data, ensure_ascii=False),
            nb_noeuds=len(nodes),
            nb_liens=len(edges),
        )

    # ════════════════════════════════════════════════════════════════════════
    # 6. DISTRIBUTION DES PRIX DE MUTATION
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/prix")
    @cache.cached(timeout=180)
    def graphe_prix():
        gc = get_graphe()
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = list(gc.g.query(PREFIXES + """
            SELECT ?prix ?type ?date ?score WHERE {
                ?m rdf:type              cadastre:MutationFonciere ;
                   cadastre:prixMutation  ?prix ;
                   cadastre:typeMutation  ?type ;
                   cadastre:dateMutation  ?date ;
                   cadastre:scoreAnomalie ?score .
            } ORDER BY ?date
        """))

        mutations = []
        for row in rows:
            try:
                prix  = float(str(row[0]))
                typ   = str(row[1])
                date  = str(row[2])
                score = float(str(row[3])) if row[3] else 0.0
                if prix > 0:
                    mutations.append({
                        "prix"  : prix,
                        "prix_m": round(prix / 1_000_000, 2),
                        "type"  : typ,
                        "date"  : date,
                        "score" : score,
                        "susp"  : score >= 0.5,
                    })
            except Exception:
                pass

        # Statistiques
        prix_vals = [m["prix"] for m in mutations]
        moy  = sum(prix_vals) / len(prix_vals) if prix_vals else 0
        maxi = max(prix_vals) if prix_vals else 0
        mini = min(prix_vals) if prix_vals else 0

        data = {
            "mutations": mutations,
            "moy_m"    : round(moy / 1_000_000, 2),
            "max_m"    : round(maxi / 1_000_000, 2),
            "min_m"    : round(mini / 1_000_000, 2),
        }
        return render_template(
            "graphes/prix.html",
            data=json.dumps(data, ensure_ascii=False),
            nb_mutations=len(mutations),
            moy_fbu=moy,
        )

    # ════════════════════════════════════════════════════════════════════════
    # 7. RADAR DES RISQUES PAR PROVINCE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/risques")
    @cache.cached(timeout=180)
    def graphe_risques():
        gc   = get_graphe()
        calc = CalculateurIndicateurs(gc)
        det  = DetecteurChevauchements(gc)
        chev = det.detecter()
        ind  = calc.calculer(chevauchements=chev)

        # Regroupe les communes par province
        from gestion_immobiliere.donnees.population import PROVINCES_DATA, COMMUNE_TO_PROVINCE
        prov_map = {p[0]: {"nom": p[1], "communes": [c[0] for c in p[7]]}
                    for p in PROVINCES_DATA}

        def communes_de_prov(prov_id):
            return prov_map.get(prov_id, {}).get("communes", [])

        province_indicateurs = []
        for prov in PROVINCES_DATA:
            pid, pnom = prov[0], prov[1]
            cids = [c[0] for c in prov[7]]
            # Communes correspondantes dans ind.communes
            # (on filtre par code BI-XXX-YY)
            prefix = prov[3]  # ex "BI-BUJ"
            cs = [c for c in ind.communes if c.code.startswith(prefix)]
            if not cs:
                continue
            taux_tit   = sum(c.taux_titrement for c in cs) / len(cs)
            nb_chev    = sum(c.nb_chevauchements for c in cs)
            nb_mut     = sum(c.nb_mutations for c in cs)
            nb_parc    = sum(c.nb_parcelles for c in cs)
            valeur_tot = sum(c.valeur_fcfa for c in cs)

            # Calcul des scores normalisés [0-100]
            score_tit   = round(taux_tit, 1)
            score_chev  = min(100, nb_chev * 15)
            score_mut   = min(100, nb_mut * 5)

            province_indicateurs.append({
                "province"    : pnom,
                "taux_tit"    : score_tit,
                "risque_chev" : score_chev,
                "activite_mut": score_mut,
                "nb_parcelles": nb_parc,
                "valeur_m"    : round(valeur_tot / 1_000_000, 1),
            })

        data = {
            "provinces"  : [p["province"] for p in province_indicateurs],
            "taux_tit"   : [p["taux_tit"]     for p in province_indicateurs],
            "risque_chev": [p["risque_chev"]   for p in province_indicateurs],
            "activite_mut": [p["activite_mut"] for p in province_indicateurs],
        }
        return render_template(
            "graphes/risques.html",
            data=json.dumps(data, ensure_ascii=False),
            provinces=province_indicateurs,
        )

    # ════════════════════════════════════════════════════════════════════════
    # 9. ÉDITEUR INTERACTIF DE GRAPHES
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/graphes/editeur")
    def graphe_editeur():
        """
        Fournit toutes les données cadastrales agrégées en JSON
        pour l'éditeur interactif côté client.
        """
        gc   = get_graphe()
        calc = CalculateurIndicateurs(gc)
        ind  = calc.calculer()

        from gestion_immobiliere.sparql.queries import PREFIXES
        from collections import defaultdict

        # ── Communes ─────────────────────────────────────────────────────────
        communes_data = {
            "noms"       : [c.nom for c in ind.communes],
            "taux_tit"   : [round(c.taux_titrement, 1) for c in ind.communes],
            "nb_parc"    : [c.nb_parcelles for c in ind.communes],
            "nb_titrees" : [c.nb_titrées for c in ind.communes],
            "nb_sans_tit": [c.nb_parcelles - c.nb_titrées for c in ind.communes],
            "superficie" : [round(c.superficie_m2, 0) for c in ind.communes],
            "valeur_m"   : [round(c.valeur_fcfa / 1_000_000, 2) for c in ind.communes],
            "nb_mut"     : [c.nb_mutations for c in ind.communes],
            "nb_chev"    : [c.nb_chevauchements for c in ind.communes],
        }

        # ── Mutations par année + par type ───────────────────────────────────
        mut_rows = list(gc.g.query(PREFIXES + """
            SELECT ?date ?type ?prix ?score WHERE {
                ?m rdf:type              cadastre:MutationFonciere ;
                   cadastre:dateMutation  ?date ;
                   cadastre:typeMutation  ?type ;
                   cadastre:prixMutation  ?prix ;
                   cadastre:scoreAnomalie ?score .
            } ORDER BY ?date
        """))

        par_annee   = defaultdict(int)
        prix_annee  = defaultdict(float)
        types_count = defaultdict(int)
        for row in mut_rows:
            try:
                annee = str(row[0])[:4]
                par_annee[annee]       += 1
                prix_annee[annee]      += float(str(row[2])) if row[2] else 0
                types_count[str(row[1])] += 1
            except Exception:
                pass

        annees = sorted(par_annee.keys())
        mutations_data = {
            "annees"       : annees,
            "nb_par_annee" : [par_annee[a] for a in annees],
            "prix_m_annee" : [round(prix_annee[a] / 1_000_000, 2) for a in annees],
            "types_labels" : list(types_count.keys()),
            "types_counts" : list(types_count.values()),
        }

        # ── Usages ────────────────────────────────────────────────────────────
        usage_rows = list(gc.g.query(PREFIXES + """
            SELECT ?usage (COUNT(?p) AS ?n) (SUM(xsd:decimal(?sup)) AS ?surf)
            WHERE {
                ?p rdf:type cadastre:Parcelle ;
                   cadastre:usageParcelle ?usage ;
                   cadastre:superficie    ?sup .
            } GROUP BY ?usage ORDER BY DESC(?n)
        """))
        usages_data = {"labels": [], "counts": [], "surfs": []}
        for row in usage_rows:
            try:
                u = str(row[0])
                n = int(str(row[1])) if row[1] else 0
                s = float(str(row[2])) if row[2] else 0.0
                if n > 0:
                    usages_data["labels"].append(u)
                    usages_data["counts"].append(n)
                    usages_data["surfs"].append(round(s, 0))
            except Exception:
                pass

        # ── Propriétaires — Python pur (evite HAVING/pyparsing bug Python 3.14)
        from rdflib.namespace import RDF
        from gestion_immobiliere.ontologie.namespaces import CADASTRE as C
        proprios_data = {"noms": [], "nb_titres": [], "valeur_m": []}
        seen_p = set()
        for ptype in [C["PersonnePhysique"], C["PersonneMorale"]]:
            for p in gc.g.subjects(RDF.type, ptype):
                if p in seen_p:
                    continue
                seen_p.add(p)
                nom = str(next(gc.g.objects(p, C["nomProprietaire"]), ""))[:20]
                titres = list(gc.g.subjects(C["aPourProprietaire"], p))
                nb = len(titres)
                val = sum(
                    float(str(v))
                    for t in titres
                    for v in gc.g.objects(t, C["valeurEstimee"])
                    if str(v).replace(".", "").replace("-", "").isdigit()
                )
                if nb > 0:
                    proprios_data["noms"].append(nom)
                    proprios_data["nb_titres"].append(nb)
                    proprios_data["valeur_m"].append(round(val / 1_000_000, 2))
        # Tri par nb décroissant
        order = sorted(range(len(proprios_data["noms"])),
                       key=lambda i: -proprios_data["nb_titres"][i])
        proprios_data = {k: [v[i] for i in order] for k, v in proprios_data.items()}

        # ── Provinves (regroupement) ──────────────────────────────────────────
        from gestion_immobiliere.donnees.population import PROVINCES_DATA
        prov_noms, prov_parc, prov_val, prov_tit = [], [], [], []
        for prov in PROVINCES_DATA:
            prefix = prov[3]
            cs = [c for c in ind.communes if c.code.startswith(prefix)]
            if not cs:
                continue
            prov_noms.append(prov[1])
            prov_parc.append(sum(c.nb_parcelles for c in cs))
            prov_val.append(round(sum(c.valeur_fcfa for c in cs) / 1_000_000, 1))
            prov_tit.append(round(sum(c.taux_titrement for c in cs) / len(cs), 1))

        provinces_data = {
            "noms"     : prov_noms,
            "nb_parc"  : prov_parc,
            "valeur_m" : prov_val,
            "taux_tit" : prov_tit,
        }

        # ── Statistiques globales ─────────────────────────────────────────────
        stats = {
            "total_triplets"   : gc.stats()["total_triplets"],
            "nb_parcelles"     : ind.nb_parcelles,
            "taux_titrement"   : ind.taux_titrement_global,
            "nb_mutations"     : ind.nb_mutations,
            "nb_sans_titre"    : ind.nb_sans_titre,
            "valeur_totale_m"  : round(ind.valeur_totale_fcfa / 1_000_000, 1),
        }

        all_data = {
            "communes"  : communes_data,
            "mutations" : mutations_data,
            "usages"    : usages_data,
            "proprios"  : proprios_data,
            "provinces" : provinces_data,
            "stats"     : stats,
        }

        return render_template(
            "graphes/editeur.html",
            all_data=json.dumps(all_data, ensure_ascii=False),
        )
    @app.route("/graphes/timeline")
    def graphe_timeline():
        gc      = get_graphe()
        pid     = request.args.get("parcelle", "P001")
        moteur  = __import__(
            "gestion_immobiliere.sparql.requetes", fromlist=["MoteurSPARQL"]
        ).MoteurSPARQL(gc)

        historique = moteur.historique_parcelle(pid)
        # Liste toutes les parcelles pour le select
        from gestion_immobiliere.sparql.queries import PREFIXES
        parc_rows = list(gc.g.query(PREFIXES + """
            SELECT ?id ?num WHERE {
                ?id rdf:type              cadastre:Parcelle ;
                    cadastre:numeroParcelle ?num .
            } ORDER BY ?num
        """))
        parcelles = [(str(r[0]).rsplit("/",1)[-1], str(r[1])) for r in parc_rows]

        # Construction des événements timeline
        events = []
        for h in historique:
            if not h.get("dateMutation"):
                continue
            susp = False
            try:
                from gestion_immobiliere.sparql.queries import PREFIXES as PF
                score_rows = list(gc.g.query(PF + f"""
                    SELECT ?score WHERE {{
                        ?m cadastre:dateMutation "{h['dateMutation']}"^^xsd:date ;
                           cadastre:scoreAnomalie ?score .
                    }}
                """))
                if score_rows:
                    susp = float(str(score_rows[0][0])) >= 0.5
            except Exception:
                pass

            events.append({
                "date"      : h.get("dateMutation", ""),
                "type"      : h.get("typeMutation", ""),
                "prix"      : h.get("prixMutation", "0"),
                "vendeur"   : h.get("nomVendeur", ""),
                "acheteur"  : h.get("nomAcheteur", ""),
                "titre"     : h.get("numeroTitre", ""),
                "acte"      : h.get("numeroActe", ""),
                "suspect"   : susp,
            })

        return render_template(
            "graphes/timeline.html",
            parcelle_id=pid,
            parcelles=parcelles,
            events=json.dumps(events, ensure_ascii=False),
            nb_events=len(events),
        )
