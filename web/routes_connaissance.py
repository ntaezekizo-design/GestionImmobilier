"""
Routes Flask – Graphes de Connaissances RDF/OWL

Sections :
  /connaissance                – portail
  /connaissance/ontologie      – explorateur TBox (classes, propriétés, hiérarchie)
  /connaissance/graphe-rdf     – visualisation du graphe RDF complet (Vis.js)
  /connaissance/sparql-graphe  – requête SPARQL → graphe interactif
  /connaissance/statistiques   – statistiques et métriques du graphe
  /connaissance/prov-o         – visualisation de la traçabilité PROV-O
"""

import json
from collections import defaultdict
from flask import render_template, request, jsonify

from .graphe_singleton import get_graphe
from gestion_immobiliere.sparql.queries import PREFIXES


# ── Helpers ──────────────────────────────────────────────────────────────────

def _short(uri: str) -> str:
    """Retourne la partie locale d'une URI (après # ou dernier /)."""
    if not uri or not str(uri).startswith("http"):
        return str(uri)[:60]
    s = str(uri)
    return s.rsplit("#", 1)[-1] if "#" in s else s.rsplit("/", 1)[-1]


def _ns(uri: str) -> str:
    """Retourne le préfixe d'espace de noms connu."""
    s = str(uri)
    NS_MAP = {
        "http://cadastre.ens-eze.org/ontologie#": "cadastre",
        "http://cadastre.ens-eze.org/parcelle/"  : "parcelle",
        "http://cadastre.ens-eze.org/titre/"     : "titre",
        "http://cadastre.ens-eze.org/proprietaire/": "proprio",
        "http://cadastre.ens-eze.org/acte/"      : "acte",
        "http://cadastre.ens-eze.org/commune/"   : "commune",
        "http://cadastre.ens-eze.org/activite/"  : "activite",
        "http://www.opengis.net/ont/ladm#"       : "ladm",
        "http://www.opengis.net/ont/geosparql#"  : "geo",
        "http://www.w3.org/ns/prov#"             : "prov",
        "http://www.geonames.org/ontology#"      : "gn",
        "http://sws.geonames.org/"               : "geonames",
        "http://www.w3.org/1999/02/22-rdf-syntax-ns#": "rdf",
        "http://www.w3.org/2000/01/rdf-schema#"  : "rdfs",
        "http://www.w3.org/2002/07/owl#"         : "owl",
        "http://www.w3.org/2001/XMLSchema#"      : "xsd",
    }
    for base, prefix in NS_MAP.items():
        if s.startswith(base):
            local = s[len(base):]
            return f"{prefix}:{local}" if local else prefix
    return _short(s)


def register_connaissance_routes(app, cache):

    # ════════════════════════════════════════════════════════════════════════
    # PORTAIL
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/connaissance")
    def connaissance():
        gc    = get_graphe()
        stats = gc.stats()
        # Comptages supplémentaires
        from rdflib.namespace import RDF, RDFS, OWL
        g = gc.g
        nb_classes    = sum(1 for _ in g.subjects(RDF.type, OWL.Class))
        nb_obj_props  = sum(1 for _ in g.subjects(RDF.type, OWL.ObjectProperty))
        nb_data_props = sum(1 for _ in g.subjects(RDF.type, OWL.DatatypeProperty))
        nb_individus  = sum(1 for _ in g.subjects(RDF.type, None)
                           if str(_).startswith("http://cadastre.ens-eze.org/parcelle/")
                           or str(_).startswith("http://cadastre.ens-eze.org/titre/")
                           or str(_).startswith("http://cadastre.ens-eze.org/proprietaire/"))
        # Espaces de noms utilisés
        ns_used = set()
        for s, p, o in g:
            for x in (s, p, o):
                sx = str(x)
                if sx.startswith("http://cadastre.ens-eze.org"):
                    ns_used.add("cadastre:")
                elif sx.startswith("http://www.opengis.net/ont/geosparql"):
                    ns_used.add("geo:")
                elif sx.startswith("http://www.w3.org/ns/prov"):
                    ns_used.add("prov:")
                elif sx.startswith("http://www.opengis.net/ont/ladm"):
                    ns_used.add("ladm:")
                elif sx.startswith("http://www.geonames.org"):
                    ns_used.add("gn:")
                elif sx.startswith("http://sws.geonames.org"):
                    ns_used.add("geonames:")
        return render_template(
            "connaissance/portail.html",
            stats=stats,
            nb_classes=nb_classes,
            nb_obj_props=nb_obj_props,
            nb_data_props=nb_data_props,
            nb_individus=nb_individus,
            ns_used=sorted(ns_used),
        )

    # ════════════════════════════════════════════════════════════════════════
    # EXPLORATEUR D'ONTOLOGIE (TBox)
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/connaissance/ontologie")
    @cache.cached(timeout=300)
    def connaissance_ontologie():
        gc = get_graphe()
        g  = gc.g
        from rdflib.namespace import RDF, RDFS, OWL, XSD
        from gestion_immobiliere.ontologie.namespaces import CADASTRE

        # ── Classes ────────────────────────────────────────────────────────
        classes = []
        for cls_uri in g.subjects(RDF.type, OWL.Class):
            label   = str(next(g.objects(cls_uri, RDFS.label),   _short(cls_uri)))
            comment = str(next(g.objects(cls_uri, RDFS.comment), ""))
            # Parents (subClassOf)
            parents = [_ns(str(p)) for p in g.objects(cls_uri, RDFS.subClassOf)
                       if str(p) != str(OWL.Thing)]
            classes.append({
                "uri"    : str(cls_uri),
                "id"     : _short(str(cls_uri)),
                "label"  : label,
                "comment": comment[:120],
                "parents": parents,
                "local"  : str(cls_uri).startswith("http://cadastre.ens-eze.org"),
            })
        classes.sort(key=lambda c: (not c["local"], c["id"]))

        # ── Propriétés d'objet ─────────────────────────────────────────────
        obj_props = []
        for p_uri in g.subjects(RDF.type, OWL.ObjectProperty):
            label   = str(next(g.objects(p_uri, RDFS.label),   _short(p_uri)))
            domain  = _ns(str(next(g.objects(p_uri, RDFS.domain),  "")))
            range_  = _ns(str(next(g.objects(p_uri, RDFS.range ),  "")))
            inverse = _ns(str(next(g.objects(p_uri, OWL.inverseOf), "")))
            obj_props.append({
                "uri"    : str(p_uri),
                "id"     : _short(str(p_uri)),
                "label"  : label,
                "domain" : domain,
                "range"  : range_,
                "inverse": inverse,
            })
        obj_props.sort(key=lambda p: p["id"])

        # ── Propriétés de données ──────────────────────────────────────────
        data_props = []
        for p_uri in g.subjects(RDF.type, OWL.DatatypeProperty):
            label   = str(next(g.objects(p_uri, RDFS.label),   _short(p_uri)))
            domain  = _ns(str(next(g.objects(p_uri, RDFS.domain), "")))
            range_  = _ns(str(next(g.objects(p_uri, RDFS.range ), "")))
            data_props.append({
                "uri"   : str(p_uri),
                "id"    : _short(str(p_uri)),
                "label" : label,
                "domain": domain,
                "range" : range_,
            })
        data_props.sort(key=lambda p: p["id"])

        # ── Données pour graphe hiérarchie (Vis.js) ──────────────────────
        nodes, edges = [], []
        # Couleurs par origine
        COLOR = {
            "cadastre": "#0d6efd",
            "ladm"    : "#198754",
            "geo"     : "#fd7e14",
            "prov"    : "#6610f2",
            "other"   : "#6c757d",
        }
        for cls in classes:
            origin = ("cadastre" if "cadastre.ens-eze.org/ontologie" in cls["uri"]
                      else "ladm" if "ladm" in cls["uri"]
                      else "geo"  if "geosparql" in cls["uri"]
                      else "prov" if "prov" in cls["uri"]
                      else "other")
            nodes.append({
                "id"   : cls["id"],
                "label": cls["id"],
                "title": cls["label"] + ("\n" + cls["comment"] if cls["comment"] else ""),
                "color": COLOR[origin],
                "size" : 22 if cls["local"] else 14,
                "font" : {"color": "#fff", "size": 11},
                "shape": "ellipse",
                "group": origin,
            })
        for cls in classes:
            for parent in cls["parents"]:
                parent_id = parent.split(":")[-1] if ":" in parent else parent
                edges.append({
                    "from"  : cls["id"],
                    "to"    : parent_id,
                    "label" : "subClassOf",
                    "arrows": "to",
                    "color" : {"color": "#adb5bd"},
                    "dashes": True,
                    "font"  : {"size": 9, "color": "#888"},
                })
        # Liens domaine/codomaine pour obj_props
        for p in obj_props:
            d = p["domain"].split(":")[-1] if ":" in p["domain"] else p["domain"]
            r = p["range"].split(":")[-1]  if ":" in p["range"]  else p["range"]
            if d and r and any(n["id"] == d for n in nodes) and any(n["id"] == r for n in nodes):
                edges.append({
                    "from"  : d,
                    "to"    : r,
                    "label" : p["id"],
                    "arrows": "to",
                    "color" : {"color": "#0d6efd", "opacity": 0.6},
                    "font"  : {"size": 9, "color": "#0d6efd"},
                })

        graph_data = json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False)

        return render_template(
            "connaissance/ontologie.html",
            classes=classes,
            obj_props=obj_props,
            data_props=data_props,
            graph_data=graph_data,
        )

    # ════════════════════════════════════════════════════════════════════════
    # VISUALISATION DU GRAPHE RDF COMPLET
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/connaissance/graphe-rdf")
    @cache.cached(timeout=180)
    def connaissance_graphe_rdf():
        gc = get_graphe()
        g  = gc.g
        from rdflib.namespace import RDF, RDFS, OWL
        from gestion_immobiliere.ontologie.namespaces import CADASTRE

        # Limite : on ne visualise que les individus ABox (pas la TBox)
        ABOX_NS = [
            "http://cadastre.ens-eze.org/parcelle/",
            "http://cadastre.ens-eze.org/titre/",
            "http://cadastre.ens-eze.org/proprietaire/",
            "http://cadastre.ens-eze.org/acte/",
            "http://cadastre.ens-eze.org/commune/",
            "http://cadastre.ens-eze.org/activite/",
            "http://sws.geonames.org/",
        ]

        SKIP_PROPS = {
            str(RDF.type),
            str(RDFS.label), str(RDFS.comment), str(RDFS.isDefinedBy),
            str(OWL.sameAs),
            "http://www.opengis.net/ont/geosparql#asWKT",
            "http://www.opengis.net/ont/geosparql#hasGeometry",
            "http://www.w3.org/ns/prov#generatedAtTime",
            "http://www.w3.org/ns/prov#wasAttributedTo",
        }

        PROP_COLORS = {
            "aPourTitre"       : "#198754",
            "aPourProprietaire": "#0d6efd",
            "aMutation"        : "#fd7e14",
            "estSitueDans"     : "#6610f2",
            "vendeurMutation"  : "#dc3545",
            "acheteurMutation" : "#20c997",
            "lieuGeoNames"     : "#6c757d",
            "wasGeneratedBy"   : "#ffc107",
            "justifiePar"      : "#0dcaf0",
        }

        def is_abox(uri):
            s = str(uri)
            return any(s.startswith(ns) for ns in ABOX_NS)

        def node_group(uri):
            s = str(uri)
            if "/parcelle/" in s:  return "parcelle"
            if "/titre/"    in s:  return "titre"
            if "/proprietaire/" in s: return "proprio"
            if "/commune/"  in s:  return "commune"
            if "/activite/" in s:  return "mutation"
            if "/acte/"     in s:  return "acte"
            if "geonames"   in s:  return "geonames"
            return "other"

        NODE_COLORS = {
            "parcelle" : {"bg":"#0d6efd","bd":"#0a4ebf"},
            "titre"    : {"bg":"#198754","bd":"#145c38"},
            "proprio"  : {"bg":"#fd7e14","bd":"#c56000"},
            "commune"  : {"bg":"#6610f2","bd":"#4a0abf"},
            "mutation" : {"bg":"#dc3545","bd":"#a71d2a"},
            "acte"     : {"bg":"#0dcaf0","bd":"#09acd4"},
            "geonames" : {"bg":"#6c757d","bd":"#4e555b"},
            "other"    : {"bg":"#adb5bd","bd":"#868e96"},
        }
        NODE_SHAPES = {
            "parcelle":"square","titre":"diamond","proprio":"dot",
            "commune":"star","mutation":"triangle","acte":"triangleDown",
            "geonames":"circle","other":"ellipse",
        }

        nodes_dict = {}
        edges_list = []
        edge_id    = 0

        for s, p, o in g:
            sp, pp = str(p), str(p)
            if pp in SKIP_PROPS:
                continue
            if not is_abox(s):
                continue

            # Nœud sujet
            sid = _short(str(s))
            if sid not in nodes_dict:
                grp = node_group(s)
                col = NODE_COLORS[grp]
                # Libellé : cherche le nom ou numéro
                lbl = sid
                for name_prop in [
                    CADASTRE["numeroParcelle"], CADASTRE["numeroTitre"],
                    CADASTRE["nomProprietaire"], CADASTRE["nomCommune"],
                    CADASTRE["dateMutation"], CADASTRE["numeroActe"],
                ]:
                    val = next(g.objects(s, name_prop), None)
                    if val:
                        lbl = str(val)[:18]
                        break
                nodes_dict[sid] = {
                    "id"   : sid,
                    "label": lbl,
                    "title": f"URI: {str(s)[:80]}\nType: {grp}",
                    "group": grp,
                    "color": {"background": col["bg"], "border": col["bd"]},
                    "font" : {"color": "#fff", "size": 11},
                    "shape": NODE_SHAPES.get(grp, "dot"),
                    "size" : 20,
                }

            # Nœud objet (si URI ABox)
            if is_abox(o):
                oid = _short(str(o))
                if oid not in nodes_dict:
                    grp = node_group(o)
                    col = NODE_COLORS[grp]
                    lbl2 = oid
                    for name_prop in [
                        CADASTRE["numeroParcelle"], CADASTRE["numeroTitre"],
                        CADASTRE["nomProprietaire"], CADASTRE["nomCommune"],
                        CADASTRE["dateMutation"], CADASTRE["numeroActe"],
                    ]:
                        val = next(g.objects(o, name_prop), None)
                        if val:
                            lbl2 = str(val)[:18]
                            break
                    nodes_dict[oid] = {
                        "id"   : oid,
                        "label": lbl2,
                        "title": f"URI: {str(o)[:80]}\nType: {grp}",
                        "group": grp,
                        "color": {"background": col["bg"], "border": col["bd"]},
                        "font" : {"color": "#fff", "size": 11},
                        "shape": NODE_SHAPES.get(grp, "dot"),
                        "size" : 20,
                    }

                plbl  = _short(pp)
                pcol  = PROP_COLORS.get(plbl, "#adb5bd")
                edges_list.append({
                    "id"    : edge_id,
                    "from"  : sid,
                    "to"    : oid,
                    "label" : plbl,
                    "color" : {"color": pcol, "opacity": 0.7},
                    "arrows": "to",
                    "font"  : {"size": 9, "color": pcol},
                    "width" : 1.5,
                })
                edge_id += 1

        graph_data = json.dumps({
            "nodes": list(nodes_dict.values()),
            "edges": edges_list,
        }, ensure_ascii=False)

        return render_template(
            "connaissance/graphe_rdf.html",
            graph_data=graph_data,
            nb_noeuds=len(nodes_dict),
            nb_aretes=len(edges_list),
        )

    # ════════════════════════════════════════════════════════════════════════
    # SPARQL → GRAPHE
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/connaissance/sparql-graphe", methods=["GET", "POST"])
    def connaissance_sparql_graphe():
        gc = get_graphe()
        g  = gc.g

        EXEMPLES = {
            "proprietaires_titres": {
                "titre" : "Propriétaires et leurs titres",
                "sparql": PREFIXES + """
SELECT ?proprio ?nomProprio ?titre ?numTitre WHERE {
    ?titre  cadastre:aPourProprietaire ?proprio ;
            cadastre:numeroTitre        ?numTitre .
    ?proprio cadastre:nomProprietaire  ?nomProprio .
}"""
            },
            "parcelles_communes": {
                "titre" : "Parcelles et leurs communes",
                "sparql": PREFIXES + """
SELECT ?parcelle ?numParc ?commune ?nomCommune WHERE {
    ?parcelle cadastre:numeroParcelle ?numParc ;
              cadastre:estSitueDans   ?commune .
    ?commune  cadastre:nomCommune    ?nomCommune .
}"""
            },
            "mutations_acteurs": {
                "titre" : "Mutations avec vendeurs et acheteurs",
                "sparql": PREFIXES + """
SELECT ?mutation ?type ?vendeur ?nomV ?acheteur ?nomA WHERE {
    ?mutation cadastre:typeMutation     ?type ;
              cadastre:vendeurMutation  ?vendeur ;
              cadastre:acheteurMutation ?acheteur .
    ?vendeur  cadastre:nomProprietaire  ?nomV .
    ?acheteur cadastre:nomProprietaire  ?nomA .
}"""
            },
            "prov_mutations": {
                "titre" : "Chaine PROV-O des mutations",
                "sparql": PREFIXES + """
SELECT ?titre ?numTitre ?mutation ?acheteur ?nomAcheteur WHERE {
    ?titre   prov:wasGeneratedBy     ?mutation ;
             cadastre:numeroTitre     ?numTitre .
    ?mutation prov:wasAssociatedWith  ?acheteur .
    ?acheteur cadastre:nomProprietaire ?nomAcheteur .
}"""
            },
            "titres_droits_actes": {
                "titre" : "Titres -> Droits -> Actes notaries",
                "sparql": PREFIXES + """
SELECT ?titre ?numTitre ?droit ?typeDroit ?acte ?numActe WHERE {
    ?titre  cadastre:aPourDroit  ?droit ;
            cadastre:numeroTitre  ?numTitre .
    ?droit  cadastre:typeDroit   ?typeDroit ;
            cadastre:justifiePar  ?acte .
    ?acte   cadastre:numeroActe  ?numActe .
}"""
            },
            "geo_communes": {
                "titre" : "Communes et liens GeoNames",
                "sparql": PREFIXES + """
SELECT ?commune ?nomCommune ?gnUri WHERE {
    ?commune  cadastre:nomCommune   ?nomCommune ;
              cadastre:lieuGeoNames  ?gnUri .
}"""
            },
        }

        nodes_json  = "[]"
        edges_json  = "[]"
        rows_json   = "[]"
        query_txt   = ""
        titre_res   = ""
        nb_triplets = 0
        erreur      = None
        exemple_sel = "proprietaires_titres"

        # ── Choix de la requête ───────────────────────────────────────────
        if request.method == "POST":
            query_txt   = request.form.get("sparql", "").strip()
            exemple_sel = request.form.get("exemple_sel", "")
        else:
            exemple_sel = request.args.get("exemple", "proprietaires_titres")
            query_txt   = EXEMPLES.get(exemple_sel,
                          EXEMPLES["proprietaires_titres"])["sparql"].strip()
            titre_res   = EXEMPLES.get(exemple_sel, {}).get("titre", "")

        # ── Exécution + construction graphe ──────────────────────────────
        if query_txt:
            try:
                from rdflib import URIRef, Literal
                result  = g.query(query_txt)
                var_names = [str(v) for v in result.vars]
                rows_raw  = []
                for row in result:
                    rows_raw.append(row)

                nb_triplets = len(rows_raw)

                PALETTE = ["#0d6efd","#198754","#fd7e14","#6610f2",
                           "#dc3545","#20c997","#ffc107","#0dcaf0",
                           "#343a40","#e83e8c"]

                # ── Couleur et forme par type de nœud ────────────────────
                def node_color(uri_str):
                    s = uri_str
                    if "/parcelle/"     in s: return "#0d6efd", "square"
                    if "/titre/"        in s: return "#198754", "diamond"
                    if "/proprietaire/" in s: return "#fd7e14", "dot"
                    if "/commune/"      in s: return "#6610f2", "star"
                    if "/activite/"     in s: return "#dc3545", "triangle"
                    if "/acte/"         in s: return "#0dcaf0", "triangleDown"
                    if "geonames"       in s: return "#6c757d", "circle"
                    return "#adb5bd", "ellipse"

                def short_label(uri_str):
                    s = str(uri_str)
                    return s.rsplit("#",1)[-1] if "#" in s else s.rsplit("/",1)[-1]

                nmap  = {}   # uri_str → node dict
                elist = []
                eid   = 0

                # ── Tableau résultats bruts ───────────────────────────────
                rows_display = []
                for row in rows_raw:
                    rd = {}
                    for i, vn in enumerate(var_names):
                        try:
                            val = row[i]
                            rd[vn] = str(val) if val is not None else ""
                        except Exception:
                            rd[vn] = ""
                    rows_display.append(rd)

                # ── Construction graphe nœuds / arêtes ───────────────────
                # Stratégie : chaque ligne SELECT crée des nœuds pour
                # toutes les colonnes URI, et des arêtes entre colonnes
                # consécutives. Les Literal servent de labels.

                for row in rows_raw:
                    # Extrait toutes les valeurs de la ligne
                    vals = []
                    for i in range(len(var_names)):
                        try:
                            vals.append((var_names[i], row[i]))
                        except Exception:
                            vals.append((var_names[i], None))

                    # Sépare URIs et Literals
                    uri_cols = [(vn, v) for vn, v in vals
                                if v is not None and isinstance(v, URIRef)]
                    lit_cols = {vn: str(v) for vn, v in vals
                                if v is not None and isinstance(v, Literal)}

                    # Cherche le meilleur label pour chaque URI :
                    # convention nom → cherche une colonne Literal dont le nom
                    # contient les premiers chars de la colonne URI
                    def best_label(var_name, uri_val):
                        uri_s = str(uri_val)
                        # Cherche un literal dans la même ligne
                        for lk, lv in lit_cols.items():
                            if lk.lower().startswith(var_name.lower()[:3]):
                                return lv[:22]
                        return short_label(uri_s)[:22]

                    # Crée les nœuds
                    for vn, uri in uri_cols:
                        uid = str(uri)
                        if uid not in nmap:
                            col, shape = node_color(uid)
                            lbl = best_label(vn, uri)
                            nmap[uid] = {
                                "id"   : uid,
                                "label": lbl,
                                "title": f"<b>{vn}</b><br>{uid}",
                                "color": {"background": col,
                                          "border"    : col,
                                          "highlight" : {"background":"#fff","border":col}},
                                "font" : {"color":"#fff","size":11},
                                "shape": shape,
                                "size" : 20,
                                "group": vn,
                            }

                    # Crée les arêtes entre URIs consécutives
                    for i in range(len(uri_cols) - 1):
                        f_uri  = str(uri_cols[i][1])
                        t_uri  = str(uri_cols[i+1][1])
                        f_vn   = uri_cols[i][0]
                        t_vn   = uri_cols[i+1][0]
                        # Label de l'arête = nom de la propriété entre les deux
                        # (heuristique : on cherche une Literal "type" sinon vide)
                        edge_lbl = lit_cols.get("type", lit_cols.get("typeDroit",
                                   lit_cols.get("typeMutation", "")))[:15]
                        elist.append({
                            "id"    : eid,
                            "from"  : f_uri,
                            "to"    : t_uri,
                            "label" : edge_lbl,
                            "arrows": "to",
                            "color" : {"color":"#adb5bd","opacity":0.75},
                            "font"  : {"size":9,"color":"#555",
                                       "align":"middle"},
                            "width" : 1.5,
                        })
                        eid += 1

                nodes_json = json.dumps(list(nmap.values()),  ensure_ascii=False)
                edges_json = json.dumps(elist,                 ensure_ascii=False)
                rows_json  = json.dumps(rows_display[:100],   ensure_ascii=False)

            except Exception as e:
                erreur = str(e)

        return render_template(
            "connaissance/sparql_graphe.html",
            exemples    = EXEMPLES,
            exemple_sel = exemple_sel,
            query_txt   = query_txt,
            nodes_json  = nodes_json,
            edges_json  = edges_json,
            rows_json   = rows_json,
            var_names   = json.dumps(var_names if nb_triplets > 0 else [],
                                     ensure_ascii=False)
                          if nb_triplets > 0 else "[]",
            nb_triplets = nb_triplets,
            titre_res   = titre_res,
            erreur      = erreur,
        )

    # ════════════════════════════════════════════════════════════════════════
    # STATISTIQUES DU GRAPHE DE CONNAISSANCES
    # ════════════════════════════════════════════════════════════════════════
    @app.route("/connaissance/statistiques")
    @cache.cached(timeout=300)
    def connaissance_statistiques():
        gc = get_graphe()
        g  = gc.g
        from rdflib.namespace import RDF, RDFS, OWL
        from gestion_immobiliere.ontologie.namespaces import CADASTRE

        # ── Distribution des types de triplets ───────────────────────────
        prop_count = defaultdict(int)
        subj_ns_count = defaultdict(int)
        obj_types = defaultdict(int)

        for s, p, o in g:
            plbl = _short(str(p))
            prop_count[plbl] += 1
            # Espace de noms du sujet
            ss = str(s)
            if "/parcelle/"     in ss: subj_ns_count["parcelle"]    += 1
            elif "/titre/"      in ss: subj_ns_count["titre"]       += 1
            elif "/proprietaire/" in ss: subj_ns_count["proprietaire"] += 1
            elif "/commune/"    in ss: subj_ns_count["commune"]     += 1
            elif "/activite/"   in ss: subj_ns_count["activite"]    += 1
            elif "/acte/"       in ss: subj_ns_count["acte"]        += 1
            elif "ontologie#"   in ss: subj_ns_count["ontologie"]   += 1
            elif "geonames"     in ss: subj_ns_count["geonames"]    += 1
            else: subj_ns_count["autre"] += 1

        # Top 20 propriétés
        top_props = sorted(prop_count.items(), key=lambda x: -x[1])[:20]

        # ── Métriques du graphe ───────────────────────────────────────────
        all_subj = set(str(s) for s, p, o in g)
        all_obj  = set(str(o) for s, p, o in g if str(o).startswith("http"))
        all_pred = set(str(p) for s, p, o in g)
        nb_nodes = len(all_subj | all_obj)
        nb_edges = len(g)
        density  = round(nb_edges / (nb_nodes * (nb_nodes - 1)) * 100, 4) if nb_nodes > 1 else 0

        # Degré moyen (nb triplets par sujet)
        deg_map = defaultdict(int)
        for s, p, o in g:
            deg_map[str(s)] += 1
        degrees   = list(deg_map.values())
        deg_mean  = round(sum(degrees)/len(degrees), 2) if degrees else 0
        deg_max   = max(degrees) if degrees else 0
        deg_min   = min(degrees) if degrees else 0

        # Données pour Chart.js
        props_labels = [p[0] for p in top_props]
        props_counts = [p[1] for p in top_props]
        ns_labels    = list(subj_ns_count.keys())
        ns_counts    = list(subj_ns_count.values())

        # Distribution des degrés (histogramme)
        hist_bins   = list(range(0, min(deg_max + 2, 50), max(1, deg_max // 15 + 1)))
        hist_counts = [sum(1 for d in degrees if hist_bins[i] <= d < hist_bins[i+1])
                       for i in range(len(hist_bins)-1)]
        hist_labels = [f"{hist_bins[i]}-{hist_bins[i+1]-1}" for i in range(len(hist_bins)-1)]

        # Espaces de noms utilisés
        NAMESPACES_INFO = {
            "LADM (ISO 19152)": {
                "uri"    : "http://www.opengis.net/ont/ladm#",
                "role"   : "Modèle de domaine d'administration foncière",
                "classes": ["LA_SpatialUnit","LA_BAUnit","LA_Party","LA_RRR","LA_Source"],
                "color"  : "#198754",
            },
            "GeoSPARQL (OGC)": {
                "uri"    : "http://www.opengis.net/ont/geosparql#",
                "role"   : "Représentation spatiale et géométrique",
                "classes": ["Feature","Geometry","wktLiteral"],
                "color"  : "#fd7e14",
            },
            "PROV-O (W3C)": {
                "uri"    : "http://www.w3.org/ns/prov#",
                "role"   : "Traçabilité et provenance des données",
                "classes": ["Entity","Activity","Agent"],
                "color"  : "#6610f2",
            },
            "GeoNames": {
                "uri"    : "http://www.geonames.org/ontology#",
                "role"   : "Données géographiques liées (Linked Data)",
                "classes": ["Feature","name","population"],
                "color"  : "#0dcaf0",
            },
            "OWL (W3C)": {
                "uri"    : "http://www.w3.org/2002/07/owl#",
                "role"   : "Langage d'ontologie Web",
                "classes": ["Class","ObjectProperty","DatatypeProperty"],
                "color"  : "#dc3545",
            },
            "Cadastre ENS-EZE": {
                "uri"    : "http://cadastre.ens-eze.org/",
                "role"   : "Ontologie locale du système cadastral burundais",
                "classes": ["Parcelle","TitreFoncier","Proprietaire","Commune","MutationFonciere"],
                "color"  : "#0d6efd",
            },
        }

        return render_template(
            "connaissance/statistiques.html",
            nb_nodes=nb_nodes,
            nb_edges=nb_edges,
            nb_predicates=len(all_pred),
            density=density,
            deg_mean=deg_mean,
            deg_max=deg_max,
            deg_min=deg_min,
            props_labels=json.dumps(props_labels,  ensure_ascii=False),
            props_counts=json.dumps(props_counts),
            ns_labels   =json.dumps(ns_labels,     ensure_ascii=False),
            ns_counts   =json.dumps(ns_counts),
            hist_labels =json.dumps(hist_labels),
            hist_counts =json.dumps(hist_counts),
            namespaces_info=NAMESPACES_INFO,
            total_triplets=len(g),
        )

    # ── API JSON pour requêtes SPARQL → graphe (AJAX) ────────────────────────
    @app.route("/api/sparql-graphe", methods=["POST"])
    def api_sparql_graphe():
        gc      = get_graphe()
        data    = request.get_json(force=True)
        sparql  = data.get("sparql", "")
        from gestion_immobiliere.sparql.requetes import MoteurSPARQL
        moteur  = MoteurSPARQL(gc)
        try:
            rows = moteur.executer_brut(sparql)
            return jsonify({"ok": True, "rows": rows[:100], "count": len(rows)})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 400
