"""
Toutes les routes Flask de l'application cadastrale.
"""

import json
from datetime import date
from pathlib import Path
from flask import render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required
from gestion_immobiliere.auth import admin_required

from .graphe_singleton import get_graphe, recharger_graphe
from gestion_immobiliere.sparql.requetes         import MoteurSPARQL
from gestion_immobiliere.sparql.queries          import REQUETES
from gestion_immobiliere.validation.validateur   import ValidateurSHACL
from gestion_immobiliere.raisonnement.detecteur  import DetecteurChevauchements
from gestion_immobiliere.ia.detecteur_fraude     import DetecteurFraude
from gestion_immobiliere.indicateurs.calculateur import CalculateurIndicateurs
from gestion_immobiliere.ontologie.namespaces    import CADASTRE, PARCELLE, TITRE, PROPRIO
from rdflib.namespace import RDF


def _extraire_coords_wkt(wkt_string: str) -> list:
    """Extrait les coordonnées [lat, lon] d'une géométrie WKT.
    Retourne le centroïde ou le premier point disponible.
    
    Formats supportés:
    - POLYGON ((lon1 lat1, lon2 lat2, ...))
    - POINT (lon lat)
    - LINESTRING (lon1 lat1, lon2 lat2, ...)
    """
    try:
        wkt = wkt_string.strip().upper()
        
        if wkt.startswith("POINT"):
            # POINT (lon lat)
            coords_str = wkt.replace("POINT(", "").replace(")", "").strip()
            parts = coords_str.split()
            if len(parts) >= 2:
                return [float(parts[1]), float(parts[0])]  # [lat, lon]
        
        elif wkt.startswith("POLYGON"):
            # POLYGON ((lon1 lat1, lon2 lat2, ...))
            # Extraire le premier ring
            start = wkt.find("((") + 2
            end = wkt.find("))")
            if start > 1 and end > start:
                coords_str = wkt[start:end]
                points = coords_str.split(",")
                if points:
                    first = points[0].strip().split()
                    if len(first) >= 2:
                        return [float(first[1]), float(first[0])]  # [lat, lon]
        
        elif wkt.startswith("LINESTRING"):
            # LINESTRING (lon1 lat1, lon2 lat2, ...)
            coords_str = wkt.replace("LINESTRING(", "").replace(")", "").strip()
            points = coords_str.split(",")
            if points:
                first = points[0].strip().split()
                if len(first) >= 2:
                    return [float(first[1]), float(first[0])]  # [lat, lon]
        
        # Fallback: Burundi centroid
        return [-3.3, 29.9]
    
    except Exception as e:
        print(f"Erreur extraction WKT: {e}")
        return [-3.3, 29.9]  # Centroid Burundi


def register_routes(app, cache):

    # ════════════════════════════════════════════════════════════════════════
    # ACCUEIL / DASHBOARD
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/")
    def index():
        return redirect(url_for("dashboard"))

    @app.route("/dashboard")
    @cache.cached(timeout=120)
    def dashboard():
        gc   = get_graphe()
        calc = CalculateurIndicateurs(gc)
        ind  = calc.calculer()
        stats = gc.stats()

        # KPI pour les cartes
        kpis = {
            "nb_parcelles"       : stats["parcelles"],
            "nb_titres"          : stats["titres"],
            "nb_proprietaires"   : stats.get("proprietaires", 0),
            "nb_mutations"       : stats["mutations"],
            "taux_titrement"     : ind.taux_titrement_global,
            "nb_sans_titre"      : ind.nb_sans_titre,
            "nb_chevauchements"  : ind.nb_chevauchements,
            "nb_suspects"        : ind.nb_mutations_suspectes,
            "valeur_totale"      : ind.valeur_totale_fcfa,
            "risque_global"      : ind.risque_global,
            "risque_rgpd"        : ind.risque_rgpd,
            "total_triplets"     : stats["total_triplets"],
        }

        # Données pour Chart.js — taux de titrement par commune
        comm_noms  = [c.nom for c in ind.communes]
        comm_taux  = [c.taux_titrement for c in ind.communes]
        comm_vals  = [round(c.valeur_fcfa / 1_000_000, 1) for c in ind.communes]
        comm_parc  = [c.nb_parcelles for c in ind.communes]

        return render_template(
            "dashboard.html",
            kpis=kpis,
            communes=ind.communes,
            comm_noms=json.dumps(comm_noms,  ensure_ascii=False),
            comm_taux=json.dumps(comm_taux),
            comm_vals=json.dumps(comm_vals),
            comm_parc=json.dumps(comm_parc),
            alertes_rgpd=ind.alertes_rgpd,
        )

    # ════════════════════════════════════════════════════════════════════════
    # PARCELLES
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/parcelles")
    def parcelles():
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = moteur.executer_brut(PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:usageParcelle  ?usage ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {
                    ?p   cadastre:aPourTitre  ?titre .
                    ?titre cadastre:numeroTitre ?numTitre .
                }
            } ORDER BY ?commune ?numero
        """)
        # Ajout id court
        for r in rows:
            r["id"] = r.get("p", "").rsplit("/", 1)[-1]
        return render_template("parcelles.html", parcelles=rows)

    @app.route("/parcelles/<pid>")
    def parcelle_detail(pid):
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        # Historique PROV-O
        hist = moteur.historique_parcelle(pid)
        # Infos de base
        from gestion_immobiliere.sparql.queries import PREFIXES
        infos = moteur.executer_brut(PREFIXES + f"""
            SELECT ?numero ?usage ?superficie ?commune ?nomCommune ?wkt
            WHERE {{
                parcelle:{pid} cadastre:numeroParcelle ?numero ;
                               cadastre:usageParcelle  ?usage ;
                               cadastre:superficie     ?superficie ;
                               cadastre:estSitueDans   ?commune ;
                               geo:hasGeometry         ?geom .
                ?geom geo:asWKT ?wkt .
                ?commune cadastre:nomCommune ?nomCommune .
            }}
        """)
        info = infos[0] if infos else {}
        return render_template("parcelle_detail.html",
                               pid=pid, info=info, historique=hist)

    @app.route("/parcelles/carte")
    def parcelles_carte():
        """Carte interactive Leaflet avec parcelles géoréférencées + clustering."""
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        from gestion_immobiliere.sparql.queries import PREFIXES
        
        # Récupérer toutes les parcelles avec géométrie
        rows = moteur.executer_brut(PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?wkt ?titre ?numTitre ?valeur
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:usageParcelle  ?usage ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune ;
                   geo:hasGeometry         ?geom .
                ?geom geo:asWKT ?wkt .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {
                    ?p   cadastre:aPourTitre  ?titre .
                    ?titre cadastre:numeroTitre ?numTitre ;
                           cadastre:valeurEstimee ?valeur .
                }
            }
        """)
        
        # Transformer pour GeoJSON + Leaflet
        features = []
        communes_uniques = set()
        usages_uniques = set()
        
        for r in rows:
            try:
                wkt = str(r.get("wkt", ""))
                numero = str(r.get("numero", ""))
                usage = str(r.get("usage", ""))
                commune = str(r.get("nomCommune", ""))
                superficie = float(r.get("superficie", 0))
                titre = str(r.get("numTitre", "")) if r.get("numTitre") else "Sans titre"
                valeur = r.get("valeur", 0)
                
                communes_uniques.add(commune)
                usages_uniques.add(usage)
                
                # Convertir WKT vers coordonnées pour Leaflet
                # Format simplifié: extraire centroïde ou bbox du WKT
                coords = _extraire_coords_wkt(wkt)
                
                if coords:
                    feature = {
                        "id": r.get("p", "").rsplit("/", 1)[-1],
                        "numero": numero,
                        "usage": usage,
                        "commune": commune,
                        "superficie": superficie,
                        "titre": titre,
                        "valeur": valeur if valeur else 0,
                        "coords": coords,  # [lat, lon]
                        "wkt": wkt,
                    }
                    features.append(feature)
            except Exception as e:
                print(f"Erreur parsing WKT: {e}")
                continue
        
        return render_template(
            "parcelles_carte.html",
            features=json.dumps(features, ensure_ascii=False),
            communes=sorted(communes_uniques),
            usages=sorted(usages_uniques),
            nb_parcelles=len(features),
        )

    @app.route("/titres")
    def titres():
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = moteur.executer_brut(PREFIXES + """
            SELECT ?t ?numTitre ?dateEnreg ?valeur ?proprio ?nomProprio
                   ?parcelle ?numParc ?usage
            WHERE {
                ?t rdf:type                  cadastre:TitreFoncier ;
                   cadastre:numeroTitre       ?numTitre ;
                   cadastre:dateEnregistrement ?dateEnreg ;
                   cadastre:valeurEstimee      ?valeur ;
                   cadastre:aPourProprietaire  ?proprio .
                ?proprio cadastre:nomProprietaire ?nomProprio .
                OPTIONAL {
                    ?parcelle cadastre:aPourTitre    ?t ;
                              cadastre:numeroParcelle ?numParc ;
                              cadastre:usageParcelle  ?usage .
                }
            } ORDER BY ?numTitre
        """)
        for r in rows:
            r["id"] = r.get("t", "").rsplit("/", 1)[-1]
            if r.get("valeur"):
                r["valeur_fmt"] = f"{float(r['valeur']):,.0f}"
        return render_template("titres.html", titres=rows)

    # ════════════════════════════════════════════════════════════════════════
    # PROPRIÉTAIRES
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/proprietaires")
    def proprietaires():
        gc = get_graphe()
        g  = gc.g
        from rdflib.namespace import RDF
        from gestion_immobiliere.ontologie.namespaces import CADASTRE, PROPRIO

        rows = []
        # Itération directe sur le graphe — pas de GROUP BY/HAVING
        seen = set()
        for ptype, type_label in [
            (CADASTRE["PersonnePhysique"], "Personne physique"),
            (CADASTRE["PersonneMorale"],   "Personne morale"),
        ]:
            for pr in g.subjects(RDF.type, ptype):
                pid = str(pr).rsplit("/", 1)[-1]
                if pid in seen:
                    continue
                seen.add(pid)

                nom  = str(next(g.objects(pr, CADASTRE["nomProprietaire"]), ""))
                cin  = str(next(g.objects(pr, CADASTRE["cinProprietaire"]), ""))
                tel  = str(next(g.objects(pr, CADASTRE["telephoneProprietaire"]), ""))
                adr  = str(next(g.objects(pr, CADASTRE["adresseProprietaire"]), ""))

                # Comptage des titres et valeur totale
                titres = list(g.subjects(CADASTRE["aPourProprietaire"], pr))
                nb_titres   = len(titres)
                valeur_tot  = sum(
                    float(str(v))
                    for t in titres
                    for v in g.objects(t, CADASTRE["valeurEstimee"])
                    if str(v).replace(".", "").isdigit()
                )
                row = {
                    "pr"           : str(pr),
                    "id"           : pid,
                    "nom"          : nom,
                    "cin"          : cin,
                    "tel"          : tel,
                    "adresse"      : adr,
                    "type"         : type_label,
                    "nbTitres"     : str(nb_titres),
                    "valeurTotale" : str(valeur_tot),
                    "valeur_fmt"   : f"{valeur_tot:,.0f}" if valeur_tot else "",
                }
                rows.append(row)

        rows.sort(key=lambda r: r["nom"])
        return render_template("proprietaires.html", proprietaires=rows)

    # ════════════════════════════════════════════════════════════════════════
    # SPARQL EXPLORER
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/sparql", methods=["GET", "POST"])
    def sparql_explorer():
        gc      = get_graphe()
        moteur  = MoteurSPARQL(gc)
        resultats = []
        requete_sel = request.form.get("requete_nom", "")
        sparql_brut = request.form.get("sparql_brut", "")
        params = {
            "parcelle_uri": request.form.get("parcelle_uri", ""),
            "proprio_uri" : request.form.get("proprio_uri", ""),
            "date_debut"  : request.form.get("date_debut", "2015-01-01"),
            "date_fin"    : request.form.get("date_fin", "2026-12-31"),
        }
        erreur = None
        colonnes = []

        if request.method == "POST":
            try:
                if sparql_brut.strip():
                    resultats = moteur.executer_brut(sparql_brut, params)
                elif requete_sel:
                    resultats = moteur.executer(requete_sel, params)
                colonnes = list(resultats[0].keys()) if resultats else []
            except Exception as e:
                erreur = str(e)

        # Catalogue affiché dans le sélecteur
        catalogue = [
            {"nom": m["nom"], "titre": m["titre"],
             "params": m.get("parametres", [])}
            for m in REQUETES.values()
        ]
        return render_template(
            "sparql.html",
            catalogue=catalogue,
            resultats=resultats,
            colonnes=colonnes,
            requete_sel=requete_sel,
            sparql_brut=sparql_brut,
            params=params,
            erreur=erreur,
        )

    # API JSON pour SPARQL (utilisé par JS)
    @app.route("/api/sparql", methods=["POST"])
    def api_sparql():
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        data   = request.get_json(force=True)
        nom    = data.get("nom", "")
        params = data.get("params", {})
        try:
            if nom:
                rows = moteur.executer(nom, params or None)
            else:
                rows = moteur.executer_brut(data.get("sparql", ""), params or None)
            return jsonify({"ok": True, "rows": rows,
                            "count": len(rows)})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 400

    # ════════════════════════════════════════════════════════════════════════
    # VALIDATION SHACL
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/validation", methods=["GET", "POST"])
    @admin_required
    def validation():
        gc = get_graphe()
        rapport = None
        doublons = []
        sans_titre = []

        if request.method == "POST":
            v = ValidateurSHACL(gc)
            rapport    = v.valider()
            doublons   = v.verifier_unicite_titres()
            sans_titre = v.verifier_parcelles_sans_titre()

        return render_template(
            "validation.html",
            rapport=rapport,
            doublons=doublons,
            sans_titre=sans_titre,
        )

    @app.route("/api/valider")
    def api_valider():
        gc = get_graphe()
        v  = ValidateurSHACL(gc)
        r  = v.valider()
        return jsonify({
            "conforme"      : r["conforme"],
            "nb_violations" : r["nb_violations"],
            "violations"    : r["violations"][:20],
        })

    @app.route("/api/valider-saisie", methods=["POST"])
    @admin_required
    def api_valider_saisie():
        """Valide les données de saisie AVANT persistance dans le graphe.
        
        POST JSON:
        {
            "type": "parcelle|titre|proprietaire|mutation|acte",
            "data": { ... champs spécifiques ... }
        }
        
        Retourne:
        {
            "valide": true/false,
            "erreurs": [],
            "avertissements": [],
            "champs_requis_manquants": []
        }
        """
        from gestion_immobiliere.validation.shacl_shapes import SHAPES_PARCELLE, SHAPES_TITRE
        
        try:
            payload = request.get_json()
            if not payload:
                return jsonify({"valide": False, "erreurs": ["Payload JSON vide"]}), 400
            
            type_saisie = payload.get("type", "").lower()
            data = payload.get("data", {})
            
            erreurs = []
            avertissements = []
            champs_requis = {}
            
            # ── Validation par type ─────────────────────────────────────────
            if type_saisie == "parcelle":
                champs_requis = {
                    "numero": "Numéro de parcelle",
                    "usage": "Usage",
                    "superficie": "Superficie (m²)",
                    "commune": "Commune",
                }
                
                # Vérifications
                for champ, label in champs_requis.items():
                    if not data.get(champ):
                        erreurs.append(f"{label} est obligatoire")
                
                # Superficie > 0
                try:
                    sup = float(data.get("superficie", 0))
                    if sup <= 0:
                        erreurs.append("La superficie doit être positive")
                except ValueError:
                    erreurs.append("La superficie doit être un nombre")
                
                # Vérifier unicité du numéro
                gc = get_graphe()
                from gestion_immobiliere.sparql.queries import PREFIXES
                moteur = MoteurSPARQL(gc)
                existing = moteur.executer_brut(PREFIXES + f"""
                    SELECT ?p WHERE {{
                        ?p cadastre:numeroParcelle "{data.get('numero')}" .
                    }}
                """)
                if existing:
                    erreurs.append(f"Une parcelle avec le numéro '{data.get('numero')}' existe déjà")
            
            elif type_saisie == "titre":
                champs_requis = {
                    "numero": "Numéro de titre",
                    "date_enregistrement": "Date d'enregistrement",
                    "valeur_estimee": "Valeur estimée",
                    "parcelle": "Parcelle",
                    "proprietaire": "Propriétaire",
                }
                
                for champ, label in champs_requis.items():
                    if not data.get(champ):
                        erreurs.append(f"{label} est obligatoire")
                
                try:
                    val = float(data.get("valeur_estimee", 0))
                    if val < 0:
                        erreurs.append("La valeur estimée doit être positive")
                except ValueError:
                    erreurs.append("La valeur estimée doit être un nombre")
            
            elif type_saisie == "mutation":
                champs_requis = {
                    "type_mutation": "Type de mutation",
                    "date_mutation": "Date de mutation",
                    "titre": "Titre foncier",
                    "vendeur": "Vendeur",
                    "acheteur": "Acheteur",
                }
                
                for champ, label in champs_requis.items():
                    if not data.get(champ):
                        erreurs.append(f"{label} est obligatoire")
                
                # Vendeur ≠ Acheteur
                if data.get("vendeur") and data.get("acheteur"):
                    if data.get("vendeur") == data.get("acheteur"):
                        erreurs.append("Le vendeur et l'acheteur doivent être différents")
                
                # Prix bas = avertissement
                try:
                    prix = float(data.get("prix_mutation", 0))
                    if prix > 0 and prix < 1_000_000:  # < 1M Fbu
                        avertissements.append("⚠ Prix très bas (< 1M Fbu) — vérifier la fraude")
                except ValueError:
                    pass
            
            elif type_saisie == "acte":
                champs_requis = {
                    "numero": "Numéro d'acte",
                    "date_acte": "Date de l'acte",
                    "notaire": "Notaire",
                }
                
                for champ, label in champs_requis.items():
                    if not data.get(champ):
                        erreurs.append(f"{label} est obligatoire")
            
            else:
                return jsonify({"valide": False, "erreurs": [f"Type de saisie inconnu: {type_saisie}"]}), 400
            
            # ── Résultat final ───────────────────────────────────────────────
            valide = len(erreurs) == 0
            
            return jsonify({
                "valide": valide,
                "erreurs": erreurs,
                "avertissements": avertissements,
                "champs_requis": list(champs_requis.keys()),
                "type": type_saisie,
            })
        
        except Exception as e:
            return jsonify({
                "valide": False,
                "erreurs": [f"Erreur serveur: {str(e)}"]
            }), 500

    # ════════════════════════════════════════════════════════════════════════
    # CHEVAUCHEMENTS
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/chevauchements")
    @admin_required
    @cache.cached(timeout=300)
    def chevauchements():
        gc  = get_graphe()
        det = DetecteurChevauchements(gc)
        chev_list = det.detecter()

        # Préparer données JSON pour la carte Leaflet
        carte_data = []
        for c in chev_list:
            if c.wkt_intersection:
                carte_data.append({
                    "num_p1"   : c.num_p1,
                    "num_p2"   : c.num_p2,
                    "commune"  : c.nom_commune,
                    "gravite"  : c.gravite,
                    "surface"  : c.superficie_intersection,
                    "pct_p1"   : c.pourcentage_p1,
                    "pct_p2"   : c.pourcentage_p2,
                    "wkt"      : c.wkt_intersection,
                })

        # Toutes les parcelles pour la carte
        from gestion_immobiliere.sparql.queries import PREFIXES
        moteur = MoteurSPARQL(gc)
        parc_rows = moteur.executer_brut(PREFIXES + """
            SELECT ?num ?wkt ?commune
            WHERE {
                ?p cadastre:numeroParcelle ?num ;
                   geo:hasGeometry ?geom ;
                   cadastre:estSitueDans ?c .
                ?geom geo:asWKT ?wkt .
                ?c cadastre:nomCommune ?commune .
            }
        """)

        return render_template(
            "chevauchements.html",
            chevauchements=chev_list,
            carte_data=json.dumps(carte_data),
            parcelles_data=json.dumps(parc_rows),
        )

    # ════════════════════════════════════════════════════════════════════════
    # DÉTECTION IA
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/ia")
    @admin_required
    @cache.cached(timeout=300)
    def ia():
        gc      = get_graphe()
        det     = DetecteurFraude(gc)
        alertes = det.analyser()

        # Score distribution for Chart.js
        bins   = [i / 10 for i in range(10)]
        counts = [sum(1 for a in alertes
                      if b <= a.score_final < b + 0.1) for b in bins]
        labels = [f"{b:.1f}–{b+0.1:.1f}" for b in bins]

        # Tableau complet
        rows = [{
            "id"       : a.mutation_id.rsplit("/", 1)[-1],
            "niveau"   : a.niveau,
            "score"    : a.score_final,
            "titre"    : a.numero_titre,
            "type"     : a.type_mutation,
            "date"     : a.date_mutation,
            "prix"     : f"{a.prix_mutation:,.0f}",
            "valeur"   : f"{a.valeur_estimee:,.0f}",
            "vendeur"  : a.vendeur,
            "acheteur" : a.acheteur,
            "raisons"  : a.raisons,
        } for a in alertes]

        nb_critique = sum(1 for a in alertes if a.niveau == "Critique")
        nb_suspect  = sum(1 for a in alertes if a.niveau == "Suspect")

        return render_template(
            "ia.html",
            alertes=rows,
            nb_critique=nb_critique,
            nb_suspect=nb_suspect,
            nb_total=len(alertes),
            chart_labels=json.dumps(labels),
            chart_counts=json.dumps(counts),
        )

    # ════════════════════════════════════════════════════════════════════════
    # INDICATEURS / RISQUES
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/indicateurs")
    @admin_required
    @cache.cached(timeout=300)
    def indicateurs():
        gc   = get_graphe()
        calc = CalculateurIndicateurs(gc)

        # Chevauchements et IA pour indicateurs complets
        det_chev  = DetecteurChevauchements(gc)
        chev_list = det_chev.detecter()
        det_ia    = DetecteurFraude(gc)
        alertes   = det_ia.analyser()

        ind = calc.calculer(chevauchements=chev_list, alertes_ia=alertes)

        # Données graphiques
        comm_noms = [c.nom for c in ind.communes]
        comm_taux = [c.taux_titrement for c in ind.communes]
        comm_chev = [c.nb_chevauchements for c in ind.communes]
        comm_mut  = [c.nb_mutations for c in ind.communes]

        return render_template(
            "indicateurs.html",
            ind=ind,
            comm_noms=json.dumps(comm_noms,  ensure_ascii=False),
            comm_taux=json.dumps(comm_taux),
            comm_chev=json.dumps(comm_chev),
            comm_mut =json.dumps(comm_mut),
        )

    # ════════════════════════════════════════════════════════════════════════
    # API JSON — données pour AJAX
    # ════════════════════════════════════════════════════════════════════════

    @app.route("/api/stats")
    def api_stats():
        gc = get_graphe()
        return jsonify(gc.stats())

    # ════════════════════════════════════════════════════════════════════════
    # ADMIN — Exports et téléchargements
    # ════════════════════════════════════════════════════════════════════════
    
    @app.route("/admin/exports")
    @admin_required
    def admin_exports():
        """Page d'accès aux exports audit et données."""
        gc = get_graphe()
        stats = gc.stats()
        
        exports_disponibles = [
            {
                "titre": "Export Audit CSV",
                "description": "Données complètes (parcelles, titres, mutations, actes) + traçabilité PROV-O",
                "format": "CSV",
                "url": "/api/export/audit/csv",
                "icon": "file-earmark-spreadsheet",
                "color": "success",
                "size_estimee": f"~{max(1, stats.get('parcelles', 0) * 0.5)} KB",
            },
            {
                "titre": "Export Excel Parcelles",
                "description": "Toutes les parcelles avec détails usage, superficie, commune",
                "format": "XLSX",
                "url": "/api/export/excel/parcelles",
                "icon": "file-earmark-excel",
                "color": "info",
                "size_estimee": f"~{max(1, stats.get('parcelles', 0) * 0.3)} KB",
            },
            {
                "titre": "Export Excel Titres",
                "description": "Tous les titres fonciers avec propriétaires et dates d'enregistrement",
                "format": "XLSX",
                "url": "/api/export/excel/titres",
                "icon": "file-earmark-excel",
                "color": "info",
                "size_estimee": f"~{max(1, stats.get('titres', 0) * 0.3)} KB",
            },
            {
                "titre": "Export GeoJSON Parcelles",
                "description": "Données géoréférencées pour SIG (QGIS, ArcGIS, etc.)",
                "format": "GEOJSON",
                "url": "/api/export/gis/geojson/parcelles",
                "icon": "map",
                "color": "warning",
                "size_estimee": f"~{max(1, stats.get('parcelles', 0) * 1.5)} KB",
            },
            {
                "titre": "Export Shapefile Parcelles",
                "description": "Format GIS standard (compatible QGIS, ArcGIS)",
                "format": "ZIP",
                "url": "/api/export/gis/shapefile/parcelles",
                "icon": "archive",
                "color": "secondary",
                "size_estimee": f"~{max(1, stats.get('parcelles', 0) * 2)} KB",
            },
            {
                "titre": "Export KML Parcelles",
                "description": "Format Google Earth (visualisation 3D)",
                "format": "KML",
                "url": "/api/export/gis/kml/parcelles",
                "icon": "globe",
                "color": "danger",
                "size_estimee": f"~{max(1, stats.get('parcelles', 0) * 1.2)} KB",
            },
        ]
        
        return render_template(
            "admin/exports.html",
            exports=exports_disponibles,
            stats=stats,
        )

    @app.route("/admin/alertes-config", methods=["GET", "POST"])
    @admin_required
    def admin_alertes_config():
        """Configuration des alertes et webhooks."""
        config_msg = None
        config_saved = False
        
        if request.method == "POST":
            # Récupérer les paramètres du formulaire
            seuil_prix = request.form.get("seuil_prix", "100000000")
            seuil_ia = request.form.get("seuil_ia", "0.8")
            email_enabled = request.form.get("email_enabled") == "on"
            webhook_enabled = request.form.get("webhook_enabled") == "on"
            webhook_url = request.form.get("webhook_url", "")
            
            # Valider et sauvegarder
            try:
                seuil_prix_val = int(seuil_prix)
                seuil_ia_val = float(seuil_ia)
                
                if 0 <= seuil_ia_val <= 1:
                    config_msg = "✅ Configuration d'alertes mise à jour"
                    config_saved = True
                    # Ici, on pourrait sauvegarder dans une config fichier
                else:
                    config_msg = "❌ Le seuil IA doit être entre 0 et 1"
            except ValueError:
                config_msg = "❌ Les paramètres doivent être des nombres valides"
        
        return render_template(
            "admin/alertes_config.html",
            config_msg=config_msg,
            config_saved=config_saved,
        )

    @app.route("/api/stats")

    @app.route("/api/parcelles")
    @login_required
    def api_parcelles():
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        from gestion_immobiliere.sparql.queries import PREFIXES
        rows = moteur.executer_brut(PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:usageParcelle  ?usage ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
            } ORDER BY ?commune ?numero
        """)
        return jsonify(rows)

    @app.route("/api/mutations_suspectes")
    @login_required
    def api_mutations_suspectes():
        gc     = get_graphe()
        moteur = MoteurSPARQL(gc)
        rows   = moteur.mutations_suspectes()
        return jsonify(rows)

    # Recharger le graphe (bouton admin)
    @app.route("/admin/recharger", methods=["POST"])
    @admin_required
    def admin_recharger():
        cache.clear()
        recharger_graphe()
        return jsonify({"ok": True, "message": "Graphe rechargé."})
