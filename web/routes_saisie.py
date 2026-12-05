"""
Routes Flask pour la saisie de données cadastrales.
Permet d'ajouter : Parcelle, Titre, Propriétaire, Mutation, Commune.
Les données sont injectées directement dans le graphe RDF en mémoire
puis persistées dans data/cadastre.ttl.
"""

import uuid
from datetime import date
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required

from .graphe_singleton import get_graphe
from rdflib import URIRef, Literal, BNode
from rdflib.namespace import RDF, XSD
from gestion_immobiliere.auth import admin_required
from gestion_immobiliere.alertes import AlerteManager

from gestion_immobiliere.ontologie.namespaces import (
    CADASTRE, PARCELLE, TITRE, PROPRIO, ACTE, COMMUNE, ACTIVITE, GEO, SF, PROV
)
from gestion_immobiliere.donnees.population import (
    COMMUNES_DATA, PROPRIETAIRES_DATA, PROVINCES_DATA
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _lit(val, dtype=XSD.string):
    if val is None or val == "":
        return None
    return Literal(str(val), datatype=dtype)


def _next_id(prefix: str, namespace) -> str:
    """Génère un ID court unique."""
    short = str(uuid.uuid4())[:8].upper()
    return f"{prefix}-{short}"


def _sauvegarder():
    gc = get_graphe()
    gc.sauvegarder()


def _lister_communes():
    """Retourne [(id, nom, province)] pour les selects."""
    result = []
    for prov in PROVINCES_DATA:
        prov_nom = prov[1]
        for c in prov[7]:
            result.append((c[0], c[1], prov_nom))
    return sorted(result, key=lambda x: x[1])


def _lister_proprietaires():
    gc = get_graphe()
    g  = gc.g
    from gestion_immobiliere.sparql.queries import PREFIXES
    rows = []
    try:
        q = PREFIXES + """
        SELECT ?uri ?nom WHERE {
            { ?uri rdf:type cadastre:PersonnePhysique }
            UNION
            { ?uri rdf:type cadastre:PersonneMorale }
            ?uri cadastre:nomProprietaire ?nom .
        } ORDER BY ?nom"""
        for r in g.query(q):
            rows.append((str(r[0]).rsplit("/", 1)[-1], str(r[1])))
    except Exception:
        pass
    return rows


def _lister_titres():
    gc = get_graphe()
    g  = gc.g
    from gestion_immobiliere.sparql.queries import PREFIXES
    rows = []
    try:
        q = PREFIXES + """
        SELECT ?uri ?num WHERE {
            ?uri rdf:type cadastre:TitreFoncier ;
                 cadastre:numeroTitre ?num .
        } ORDER BY ?num"""
        for r in g.query(q):
            rows.append((str(r[0]).rsplit("/", 1)[-1], str(r[1])))
    except Exception:
        pass
    return rows


def _lister_parcelles():
    gc = get_graphe()
    g  = gc.g
    from gestion_immobiliere.sparql.queries import PREFIXES
    rows = []
    try:
        q = PREFIXES + """
        SELECT ?uri ?num ?commune WHERE {
            ?uri rdf:type cadastre:Parcelle ;
                 cadastre:numeroParcelle ?num ;
                 cadastre:estSitueDans ?c .
            ?c cadastre:nomCommune ?commune .
        } ORDER BY ?num"""
        for r in g.query(q):
            rows.append((str(r[0]).rsplit("/", 1)[-1], str(r[1]), str(r[2])))
    except Exception:
        pass
    return rows


def _lister_dernieres_parcelles(n: int = 5):
    """Retourne les n dernières parcelles enregistrées [(id, numero, commune)]."""
    gc = get_graphe()
    g  = gc.g
    rows = []
    try:
        from gestion_immobiliere.sparql.queries import PREFIXES
        q = PREFIXES + """
        SELECT ?uri ?num ?commune WHERE {
            ?uri rdf:type cadastre:Parcelle ;
                 cadastre:numeroParcelle ?num ;
                 cadastre:estSitueDans ?c .
            ?c cadastre:nomCommune ?commune .
        } ORDER BY DESC(?num)"""
        for r in g.query(q):
            rows.append((str(r[0]).rsplit("/", 1)[-1], str(r[1]), str(r[2])))
            if len(rows) >= n:
                break
    except Exception:
        pass
    return rows


def _verifier_entite_existe(namespace_uri, entity_type):
    """Vérifie qu'une entité existe dans le graphe RDF.
    
    Args:
        namespace_uri: URI de l'entité (ex: PARCELLE["P-ABC123"])
        entity_type: Type RDF à vérifier (ex: CADASTRE["Parcelle"])
    
    Returns:
        True si l'entité existe avec ce type, False sinon
    """
    try:
        gc = get_graphe()
        g = gc.g
        # Utiliser rdflib pour vérifier l'existence
        query_result = list(g.triples((namespace_uri, RDF.type, entity_type)))
        return len(query_result) > 0
    except Exception:
        return False


def _get_nom_proprio(proprio_id: str) -> str:
    """Récupère le nom d'un propriétaire par son ID"""
    try:
        gc = get_graphe()
        g = gc.g
        from gestion_immobiliere.sparql.queries import PREFIXES
        from gestion_immobiliere.sparql.requetes import MoteurSPARQL
        
        moteur = MoteurSPARQL(gc)
        q = PREFIXES + f"""
        SELECT ?nom WHERE {{
            proprio:{proprio_id} cadastre:nomProprietaire ?nom .
        }}
        """
        results = moteur.executer_brut(q)
        if results:
            return str(results[0].get("nom", "N/A"))
        return proprio_id
    except Exception:
        return proprio_id


# ════════════════════════════════════════════════════════════════════════════
def register_saisie_routes(app, cache):
# ════════════════════════════════════════════════════════════════════════════

    # ── Portail saisie ───────────────────────────────────────────────────────
    @app.route("/saisie")
    @admin_required
    def saisie():
        gc    = get_graphe()
        stats = gc.stats()
        return render_template("saisie/portail.html", stats=stats)

    # ════════════════════════════════════════════════════════════════════════
    # PARCELLE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/saisie/parcelle", methods=["GET", "POST"])
    @admin_required
    def saisie_parcelle():
        communes = _lister_communes()
        erreurs  = []

        if request.method == "POST":
            numero               = request.form.get("numero", "").strip()
            usage                = request.form.get("usage", "")
            superficie           = request.form.get("superficie", "")
            commune              = request.form.get("commune", "")
            wkt                  = request.form.get("wkt", "").strip()
            reference_cadastrale = request.form.get("reference_cadastrale", "").strip()
            statut_titrage       = request.form.get("statut_titrage", "NonTitré")
            valeur_estimee       = request.form.get("valeur_estimee", "").strip()
            adresse              = request.form.get("adresse", "").strip()

            # Validation
            if not numero:
                erreurs.append("Le numéro de parcelle est obligatoire.")
            if not usage:
                erreurs.append("L'usage est obligatoire.")
            try:
                sup_val = float(superficie) if superficie else 0
                if sup_val <= 0:
                    erreurs.append("La superficie doit être un nombre positif.")
            except ValueError:
                erreurs.append("La superficie doit être un nombre valide.")
                sup_val = 0
            if not commune:
                erreurs.append("La commune est obligatoire.")

            if not erreurs:
                gc  = get_graphe()
                g   = gc.g
                pid = _next_id("P", PARCELLE)
                uri = PARCELLE[pid]

                # Triplets de base (LADM + GeoSPARQL + PROV-O)
                g.add((uri, RDF.type, CADASTRE["Parcelle"]))
                g.add((uri, RDF.type, GEO["Feature"]))
                g.add((uri, RDF.type, PROV["Entity"]))
                g.add((uri, CADASTRE["numeroParcelle"],    _lit(numero)))
                g.add((uri, CADASTRE["usageParcelle"],     _lit(usage)))
                g.add((uri, CADASTRE["superficie"],        _lit(str(sup_val), XSD.decimal)))
                g.add((uri, CADASTRE["estSitueDans"],      COMMUNE[commune]))
                g.add((uri, CADASTRE["statutTitrage"],     _lit(statut_titrage)))

                # Champs optionnels
                if reference_cadastrale:
                    g.add((uri, CADASTRE["referenceCadastraleOfficielle"], _lit(reference_cadastrale)))
                if valeur_estimee:
                    try:
                        g.add((uri, CADASTRE["valeurEstimee"], _lit(valeur_estimee, XSD.decimal)))
                    except Exception:
                        pass
                if adresse:
                    g.add((uri, CADASTRE["adresseParcelle"], _lit(adresse)))

                # Géométrie WKT
                if wkt:
                    geom_uri = PARCELLE[f"{pid}_geom"]
                    g.add((geom_uri, RDF.type,       GEO["Geometry"]))
                    g.add((geom_uri, RDF.type,       SF["Polygon"]))
                    g.add((geom_uri, GEO["asWKT"],   Literal(wkt, datatype=GEO["wktLiteral"])))
                    g.add((uri,      GEO["hasGeometry"], geom_uri))

                _sauvegarder()
                cache.clear()
                flash(f"Parcelle {numero} (ID : {pid}) enregistrée avec succès.", "success")
                return redirect(url_for("parcelles"))

        # Dernières parcelles pour le panneau latéral (5 dernières)
        derniers = _lister_dernieres_parcelles(5)

        return render_template(
            "saisie/parcelle.html",
            communes=communes,
            erreurs=erreurs,
            derniers=derniers,
            usages=["Résidentiel", "Commercial", "Agricole", "Industriel",
                    "Administratif", "Mixte", "Cultuel", "Récréatif"],
            form=request.form,
        )

    # ════════════════════════════════════════════════════════════════════════
    # TITRE FONCIER
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/saisie/titre", methods=["GET", "POST"])
    @admin_required
    def saisie_titre():
        proprietaires = _lister_proprietaires()
        parcelles_dispo = _lister_parcelles()
        erreurs = []

        if request.method == "POST":
            numero    = request.form.get("numero", "").strip()
            date_enreg= request.form.get("date_enregistrement", "")
            valeur    = request.form.get("valeur_estimee", "")
            parcelle  = request.form.get("parcelle", "")
            proprio   = request.form.get("proprietaire", "")

            if not numero:
                erreurs.append("Le numéro de titre est obligatoire.")
            if not date_enreg:
                erreurs.append("La date d'enregistrement est obligatoire.")
            if not valeur or float(valeur) < 0:
                erreurs.append("La valeur estimée doit être positive ou nulle.")
            if not parcelle:
                erreurs.append("La parcelle est obligatoire.")
            elif not _verifier_entite_existe(PARCELLE[parcelle], CADASTRE["Parcelle"]):
                erreurs.append(f"La parcelle {parcelle} n'existe pas dans le système.")
            if not proprio:
                erreurs.append("Le propriétaire est obligatoire.")
            elif not _verifier_entite_existe(PROPRIO[proprio], CADASTRE["PersonnePhysique"]) and \
                 not _verifier_entite_existe(PROPRIO[proprio], CADASTRE["PersonneMorale"]):
                erreurs.append(f"Le propriétaire {proprio} n'existe pas dans le système.")

            if not erreurs:
                gc  = get_graphe()
                g   = gc.g
                tid = _next_id("T", TITRE)
                uri = TITRE[tid]
                g.add((uri, RDF.type,  CADASTRE["TitreFoncier"]))
                g.add((uri, CADASTRE["numeroTitre"],         _lit(numero)))
                g.add((uri, CADASTRE["dateEnregistrement"],  _lit(date_enreg, XSD.date)))
                g.add((uri, CADASTRE["valeurEstimee"],       _lit(valeur, XSD.decimal)))
                g.add((PARCELLE[parcelle], CADASTRE["aPourTitre"], uri))
                g.add((uri, CADASTRE["aPourProprietaire"], PROPRIO[proprio]))
                _sauvegarder()
                cache.clear()
                flash(f"Titre {numero} (ID : {tid}) enregistré avec succès.", "success")
                return redirect(url_for("titres"))

        return render_template(
            "saisie/titre.html",
            proprietaires=proprietaires,
            parcelles=parcelles_dispo,
            erreurs=erreurs,
            form=request.form,
        )

    # ════════════════════════════════════════════════════════════════════════
    # PROPRIÉTAIRE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/saisie/proprietaire", methods=["GET", "POST"])
    @admin_required
    def saisie_proprietaire():
        erreurs = []

        if request.method == "POST":
            type_p  = request.form.get("type_proprietaire", "PersonnePhysique")
            nom     = request.form.get("nom", "").strip()
            cin     = request.form.get("cin", "").strip()
            tel     = request.form.get("telephone", "").strip()
            adresse = request.form.get("adresse", "").strip()
            ddn     = request.form.get("date_naissance", "")

            if not nom:
                erreurs.append("Le nom est obligatoire.")
            if not cin:
                erreurs.append("Le CIN / RCCM est obligatoire.")

            if not erreurs:
                gc  = get_graphe()
                g   = gc.g
                pid = _next_id("PR", PROPRIO)
                uri = PROPRIO[pid]
                g.add((uri, RDF.type,  CADASTRE[type_p]))
                g.add((uri, RDF.type,  PROV["Agent"]))
                g.add((uri, CADASTRE["nomProprietaire"],       _lit(nom)))
                g.add((uri, CADASTRE["cinProprietaire"],       _lit(cin)))
                if tel:
                    g.add((uri, CADASTRE["telephoneProprietaire"], _lit(tel)))
                if adresse:
                    g.add((uri, CADASTRE["adresseProprietaire"],   _lit(adresse)))
                if ddn and type_p == "PersonnePhysique":
                    g.add((uri, CADASTRE["dateNaissanceProprietaire"],
                           _lit(ddn, XSD.date)))
                _sauvegarder()
                cache.clear()
                flash(f"Propriétaire {nom} (ID : {pid}) ajouté avec succès.", "success")
                return redirect(url_for("proprietaires"))

        return render_template(
            "saisie/proprietaire.html",
            erreurs=erreurs,
            form=request.form,
        )

    # ════════════════════════════════════════════════════════════════════════
    # MUTATION FONCIÈRE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/saisie/mutation", methods=["GET", "POST"])
    @admin_required
    def saisie_mutation():
        titres_list   = _lister_titres()
        proprios_list = _lister_proprietaires()
        erreurs = []

        if request.method == "POST":
            type_m  = request.form.get("type_mutation", "")
            date_m  = request.form.get("date_mutation", "")
            prix    = request.form.get("prix_mutation", "0")
            titre   = request.form.get("titre", "")
            vendeur = request.form.get("vendeur", "")
            acheteur= request.form.get("acheteur", "")

            if not type_m:
                erreurs.append("Le type de mutation est obligatoire.")
            if not date_m:
                erreurs.append("La date de mutation est obligatoire.")
            if not titre:
                erreurs.append("Le titre foncier est obligatoire.")
            elif not _verifier_entite_existe(TITRE[titre], CADASTRE["TitreFoncier"]):
                erreurs.append(f"Le titre {titre} n'existe pas dans le système.")
            if not vendeur:
                erreurs.append("Le vendeur est obligatoire.")
            elif not _verifier_entite_existe(PROPRIO[vendeur], CADASTRE["PersonnePhysique"]) and \
                 not _verifier_entite_existe(PROPRIO[vendeur], CADASTRE["PersonneMorale"]):
                erreurs.append(f"Le vendeur {vendeur} n'existe pas dans le système.")
            if not acheteur:
                erreurs.append("L'acheteur est obligatoire.")
            elif not _verifier_entite_existe(PROPRIO[acheteur], CADASTRE["PersonnePhysique"]) and \
                 not _verifier_entite_existe(PROPRIO[acheteur], CADASTRE["PersonneMorale"]):
                erreurs.append(f"L'acheteur {acheteur} n'existe pas dans le système.")
            if vendeur and acheteur and vendeur == acheteur:
                erreurs.append("Le vendeur et l'acheteur doivent être différents.")

            if not erreurs:
                gc  = get_graphe()
                g   = gc.g
                mid = _next_id("M", ACTIVITE)
                uri = ACTIVITE[mid]
                prix_val = float(prix) if prix else 0.0
                g.add((uri, RDF.type,  CADASTRE["MutationFonciere"]))
                g.add((uri, RDF.type,  PROV["Activity"]))
                g.add((uri, CADASTRE["typeMutation"],      _lit(type_m)))
                g.add((uri, CADASTRE["dateMutation"],      _lit(date_m, XSD.date)))
                g.add((uri, CADASTRE["prixMutation"],
                       _lit(str(prix_val), XSD.decimal)))
                g.add((uri, CADASTRE["aMutation"],         TITRE[titre]))
                g.add((uri, CADASTRE["vendeurMutation"],   PROPRIO[vendeur]))
                g.add((uri, CADASTRE["acheteurMutation"],  PROPRIO[acheteur]))
                g.add((uri, PROV["startedAtTime"],         _lit(date_m, XSD.date)))
                g.add((uri, PROV["wasAssociatedWith"],     PROPRIO[acheteur]))
                g.add((TITRE[titre], PROV["wasGeneratedBy"], uri))
                g.add((TITRE[titre], CADASTRE["aMutation"], uri))
                # Mise à jour propriétaire du titre
                g.set((TITRE[titre], CADASTRE["aPourProprietaire"], PROPRIO[acheteur]))
                # Score initial
                g.add((uri, CADASTRE["scoreAnomalie"],
                       Literal("0.0", datatype=XSD.decimal)))
                _sauvegarder()
                cache.clear()
                
                # Vérifier et envoyer des alertes si nécessaire
                from gestion_immobiliere.ia.detecteur_fraude import DetecteurFraude
                detecteur = DetecteurFraude(gc)
                alertes = detecteur.analyser()
                
                # Chercher la nouvelle mutation dans les alertes
                mutation_data = {
                    "id": mid,
                    "date": date_m,
                    "type": type_m,
                    "prix": prix_val,
                    "vendeur": _get_nom_proprio(vendeur),
                    "acheteur": _get_nom_proprio(acheteur),
                }
                
                for alerte in alertes:
                    if alerte.mutation_id == str(uri):
                        # Initialiser le manager d'alertes
                        manager = AlerteManager()
                        manager.verifier_et_alerter(
                            mutation_data,
                            alerte.score,
                            alerte.raisons
                        )
                        break
                
                flash(f"Mutation {type_m} du {date_m} (ID : {mid}) enregistrée.", "success")
                return redirect(url_for("ia"))

        return render_template(
            "saisie/mutation.html",
            titres=titres_list,
            proprietaires=proprios_list,
            erreurs=erreurs,
            types_mutation=["Vente","Donation","Heritage","Echange","Partage"],
            form=request.form,
            today=date.today().isoformat(),
        )

    # ════════════════════════════════════════════════════════════════════════
    # ACTE NOTARIÉ
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/saisie/acte", methods=["GET", "POST"])
    @admin_required
    def saisie_acte():
        erreurs = []

        if request.method == "POST":
            numero  = request.form.get("numero", "").strip()
            date_a  = request.form.get("date_acte", "")
            notaire = request.form.get("notaire", "").strip()

            if not numero:
                erreurs.append("Le numéro d'acte est obligatoire.")
            if not date_a:
                erreurs.append("La date de l'acte est obligatoire.")
            if not notaire:
                erreurs.append("Le notaire est obligatoire.")

            if not erreurs:
                gc  = get_graphe()
                g   = gc.g
                aid = _next_id("A", ACTE)
                uri = ACTE[aid]
                g.add((uri, RDF.type,              CADASTRE["ActeNotarie"]))
                g.add((uri, RDF.type,              PROV["Entity"]))
                g.add((uri, CADASTRE["numeroActe"], _lit(numero)))
                g.add((uri, CADASTRE["dateActe"],   _lit(date_a, XSD.date)))
                g.add((uri, CADASTRE["notaire"],    _lit(notaire)))
                _sauvegarder()
                cache.clear()
                flash(f"Acte {numero} enregistré avec succès.", "success")
                return redirect(url_for("saisie"))

        # Préparer les listes pour le formulaire
        titres_pour_acte = _lister_titres()
        types_acte = ["Vente", "Donation", "Héritage", "Succession", "Bail", 
                      "Emphytéose", "Hypothèque", "Mainlevée", "Échange"]
        
        return render_template(
            "saisie/acte.html",
            erreurs=erreurs,
            form=request.form,
            today=date.today().isoformat(),
            types_acte=types_acte,
            titres=titres_pour_acte,
        )

    # ════════════════════════════════════════════════════════════════════════
    # MUTATIONS SUSPECTES (Tableau de bord IA fraude)
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/saisie/mutations-suspectes")
    @admin_required
    def mutations_suspectes():
        """Tableau de bord mutations suspectes avec détection IA fraude."""
        from gestion_immobiliere.ia.detecteur_fraude import DetecteurFraude
        
        gc = get_graphe()
        detecteur = DetecteurFraude(gc)
        
        # Analyser les mutations
        alertes = detecteur.analyser()
        
        # Paramètres de filtrage (query params)
        seuil_risque = float(request.args.get("seuil", 0.5))  # Défaut: 0.5
        
        # Filtrer par seuil
        alertes_filtrees = [a for a in alertes if a.score >= seuil_risque]
        
        # Transformer pour DataTables
        rows = []
        for a in alertes_filtrees:
            rows.append({
                "id": a.mutation_id,
                "date": a.mutation.get("date_mutation", ""),
                "type": a.mutation.get("type_mutation", ""),
                "prix": a.mutation.get("prix_mutation", 0),
                "vendeur": a.mutation.get("vendeur_nom", ""),
                "acheteur": a.mutation.get("acheteur_nom", ""),
                "score": round(a.score, 2),
                "niveau": a.niveau,
                "raisons": ", ".join(a.raisons) if a.raisons else "",
            })
        
        # Stats
        stats = {
            "total_mutations": len(alertes),
            "mutations_suspectes": len(alertes_filtrees),
            "score_moyen": round(sum(a.score for a in alertes) / len(alertes) if alertes else 0, 2),
            "max_score": round(max((a.score for a in alertes), default=0), 2),
        }
        
        return render_template(
            "saisie/mutations_suspectes.html",
            mutations_suspectes=rows,
            stats=stats,
            seuil_risque=seuil_risque,
        )
