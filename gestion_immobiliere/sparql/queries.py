"""
Catalogue des requêtes SPARQL du système cadastral.

Chaque entrée est un dict avec :
  - nom         : identifiant court (utilisé en CLI)
  - titre       : libellé affiché
  - description : explication de la requête
  - sparql      : texte SPARQL complet
  - parametres  : liste des paramètres attendus (noms de variables à remplacer)
"""

PREFIXES = """
PREFIX rdf:      <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:     <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:      <http://www.w3.org/2002/07/owl#>
PREFIX xsd:      <http://www.w3.org/2001/XMLSchema#>
PREFIX geo:      <http://www.opengis.net/ont/geosparql#>
PREFIX prov:     <http://www.w3.org/ns/prov#>
PREFIX cadastre: <http://cadastre.ens-eze.org/ontologie#>
PREFIX parcelle: <http://cadastre.ens-eze.org/parcelle/>
PREFIX titre:    <http://cadastre.ens-eze.org/titre/>
PREFIX proprio:  <http://cadastre.ens-eze.org/proprietaire/>
PREFIX acte:     <http://cadastre.ens-eze.org/acte/>
PREFIX commune:  <http://cadastre.ens-eze.org/commune/>
PREFIX activite: <http://cadastre.ens-eze.org/activite/>
PREFIX gn:       <http://www.geonames.org/ontology#>
"""

REQUETES = {

    # ════════════════════════════════════════════════════════════════════════
    # 1. CHEVAUCHEMENTS (via triplets RDF – approche sémantique)
    # ════════════════════════════════════════════════════════════════════════
    "chevauchements_communes": {
        "nom"        : "chevauchements_communes",
        "titre"      : "Parcelles situées dans la même commune pouvant se chevaucher",
        "description": (
            "Identifie toutes les paires de parcelles appartenant à la même commune. "
            "Base pour la détection géométrique de chevauchements. "
            "Le chevauchement géométrique effectif est vérifié par le module Shapely."
        ),
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT DISTINCT ?p1 ?num1 ?p2 ?num2 ?commune ?nomCommune ?wkt1 ?wkt2
WHERE {
    ?p1 rdf:type         cadastre:Parcelle ;
        cadastre:numeroParcelle ?num1 ;
        cadastre:estSitueDans   ?commune ;
        geo:hasGeometry         ?geom1 .
    ?geom1 geo:asWKT ?wkt1 .

    ?p2 rdf:type         cadastre:Parcelle ;
        cadastre:numeroParcelle ?num2 ;
        cadastre:estSitueDans   ?commune ;
        geo:hasGeometry         ?geom2 .
    ?geom2 geo:asWKT ?wkt2 .

    ?commune cadastre:nomCommune ?nomCommune .

    FILTER (STR(?p1) < STR(?p2))   # évite les doublons symétriques
}
ORDER BY ?commune ?num1 ?num2
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 2. HISTORIQUE D'UNE PARCELLE (chemins PROV-O)
    # ════════════════════════════════════════════════════════════════════════
    "historique_parcelle": {
        "nom"        : "historique_parcelle",
        "titre"      : "Historique complet d'une parcelle (mutations et propriétaires successifs)",
        "description": (
            "Remonte le chemin PROV-O d'une parcelle : mutations, propriétaires successifs, "
            "prix de cession, actes notariés, avec dates. "
            "Paramètre : ?parcelle_uri (URI de la parcelle)."
        ),
        "parametres" : ["parcelle_uri"],
        "sparql"     : PREFIXES + """
SELECT ?titre ?numeroTitre ?mutation ?typeMutation ?dateMutation
       ?prixMutation ?vendeur ?nomVendeur ?acheteur ?nomAcheteur
       ?acte ?numeroActe ?dateActe
WHERE {
    BIND(<{parcelle_uri}> AS ?parc)

    ?parc cadastre:aPourTitre ?titre .
    ?titre cadastre:numeroTitre ?numeroTitre .

    OPTIONAL {
        ?titre cadastre:aMutation ?mutation .
        ?mutation cadastre:typeMutation  ?typeMutation ;
                  cadastre:dateMutation  ?dateMutation ;
                  cadastre:prixMutation  ?prixMutation ;
                  cadastre:vendeurMutation  ?vendeur ;
                  cadastre:acheteurMutation ?acheteur .
        ?vendeur  cadastre:nomProprietaire ?nomVendeur .
        ?acheteur cadastre:nomProprietaire ?nomAcheteur .

        OPTIONAL {
            ?titre cadastre:aPourDroit ?droit .
            ?droit cadastre:justifiePar ?acte .
            ?acte  cadastre:numeroActe ?numeroActe ;
                   cadastre:dateActe   ?dateActe .
        }
    }
}
ORDER BY ?dateMutation
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 3. PARCELLES SANS TITRE
    # ════════════════════════════════════════════════════════════════════════
    "parcelles_sans_titre": {
        "nom"        : "parcelles_sans_titre",
        "titre"      : "Parcelles sans titre foncier enregistré",
        "description": "Liste les parcelles qui n'ont aucun titre foncier associé.",
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?parcelle ?numero ?usage ?superficie ?commune ?nomCommune
WHERE {
    ?parcelle rdf:type              cadastre:Parcelle ;
              cadastre:numeroParcelle ?numero ;
              cadastre:usageParcelle  ?usage ;
              cadastre:superficie     ?superficie ;
              cadastre:estSitueDans   ?commune .
    ?commune  cadastre:nomCommune   ?nomCommune .
}
ORDER BY ?commune ?numero
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 4. PROPRIÉTAIRES MULTI-TITRES
    # ════════════════════════════════════════════════════════════════════════
    "proprietaires_multi_titres": {
        "nom"        : "proprietaires_multi_titres",
        "titre"      : "Propriétaires détenant plusieurs titres fonciers",
        "description": "Identifie les propriétaires avec plus d'un titre actif.",
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?proprietaire ?nom ?cin (COUNT(?titre) AS ?nbTitres)
WHERE {
    ?proprietaire rdf:type cadastre:Proprietaire ;
                  cadastre:nomProprietaire ?nom ;
                  cadastre:cinProprietaire ?cin .
    ?titre cadastre:aPourProprietaire ?proprietaire .
}
GROUP BY ?proprietaire ?nom ?cin
ORDER BY DESC(?nbTitres)
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 5. MUTATIONS SUSPECTES
    # ════════════════════════════════════════════════════════════════════════
    "mutations_suspectes": {
        "nom"        : "mutations_suspectes",
        "titre"      : "Transactions foncières avec score d'anomalie élevé",
        "description": "Mutations dont le scoreAnomalie IA dépasse 0.5.",
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?mutation ?typeMutation ?dateMutation ?prixMutation ?score
       ?titre ?numeroTitre ?valeurEstimee
       ?vendeur ?nomVendeur ?acheteur ?nomAcheteur
WHERE {
    ?mutation rdf:type              cadastre:MutationFonciere ;
              cadastre:typeMutation  ?typeMutation ;
              cadastre:dateMutation  ?dateMutation ;
              cadastre:prixMutation  ?prixMutation ;
              cadastre:scoreAnomalie ?score ;
              cadastre:vendeurMutation  ?vendeur ;
              cadastre:acheteurMutation ?acheteur ;
              cadastre:aMutation        ?titre .
    ?vendeur  cadastre:nomProprietaire ?nomVendeur .
    ?acheteur cadastre:nomProprietaire ?nomAcheteur .
    ?titre    cadastre:numeroTitre     ?numeroTitre ;
              cadastre:valeurEstimee   ?valeurEstimee .

    FILTER (xsd:decimal(?score) > 0.5)
}
ORDER BY DESC(?score) ?dateMutation
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 6. STATISTIQUES PAR COMMUNE
    # ════════════════════════════════════════════════════════════════════════
    "stats_communes": {
        "nom"        : "stats_communes",
        "titre"      : "Statistiques cadastrales par commune",
        "description": "Nombre de parcelles, superficie totale et valeur totale par commune.",
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?commune ?nomCommune
       (COUNT(DISTINCT ?parcelle) AS ?nbParcelles)
       (SUM(xsd:decimal(?superficie)) AS ?superficieTotale)
       (COUNT(DISTINCT ?titre) AS ?nbTitres)
       (SUM(xsd:decimal(?valeur)) AS ?valeurTotale)
WHERE {
    ?commune  rdf:type           cadastre:Commune ;
              cadastre:nomCommune ?nomCommune .
    ?parcelle cadastre:estSitueDans ?commune ;
              cadastre:superficie   ?superficie .

    OPTIONAL {
        ?parcelle cadastre:aPourTitre ?titre .
        ?titre    cadastre:valeurEstimee ?valeur .
    }
}
GROUP BY ?commune ?nomCommune
ORDER BY DESC(?nbParcelles)
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 7. HISTORIQUE COMPLET PAR CHEMIN PROV-O (toutes parcelles)
    # ════════════════════════════════════════════════════════════════════════
    "chemin_prov": {
        "nom"        : "chemin_prov",
        "titre"      : "Chaîne de provenance PROV-O de toutes les mutations",
        "description": (
            "Trace le chemin complet prov:wasGeneratedBy pour chaque titre foncier, "
            "reconstituant la lignée des mutations successives."
        ),
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?titre ?numeroTitre ?mutation ?typeMutation ?dateMutation ?prixMutation
       ?acheteur ?nomAcheteur ?activite_prov
WHERE {
    ?titre rdf:type               cadastre:TitreFoncier ;
           cadastre:numeroTitre    ?numeroTitre ;
           prov:wasGeneratedBy     ?activite_prov .

    ?activite_prov rdf:type              cadastre:MutationFonciere ;
                   cadastre:typeMutation  ?typeMutation ;
                   cadastre:dateMutation  ?dateMutation ;
                   cadastre:prixMutation  ?prixMutation ;
                   cadastre:acheteurMutation ?acheteur .
    ?acheteur cadastre:nomProprietaire ?nomAcheteur .

    BIND(?activite_prov AS ?mutation)
}
ORDER BY ?titre ?dateMutation
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 8. TITRES PAR USAGE DE PARCELLE
    # ════════════════════════════════════════════════════════════════════════
    "titres_par_usage": {
        "nom"        : "titres_par_usage",
        "titre"      : "Répartition des titres fonciers par usage de parcelle",
        "description": "Compte et valorise les titres selon l'usage de la parcelle associée.",
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?usage
       (COUNT(?titre) AS ?nbTitres)
       (SUM(xsd:decimal(?valeur)) AS ?valeurTotale)
       (AVG(xsd:decimal(?valeur)) AS ?valeurMoyenne)
WHERE {
    ?parcelle rdf:type              cadastre:Parcelle ;
              cadastre:usageParcelle ?usage ;
              cadastre:aPourTitre    ?titre .
    ?titre    cadastre:valeurEstimee ?valeur .
}
GROUP BY ?usage
ORDER BY DESC(?nbTitres)
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 9. DROITS ACTIFS D'UN PROPRIÉTAIRE
    # ════════════════════════════════════════════════════════════════════════
    "droits_proprietaire": {
        "nom"        : "droits_proprietaire",
        "titre"      : "Droits fonciers actifs d'un propriétaire",
        "description": (
            "Liste les droits fonciers actifs (sans date de fin ou date de fin future) "
            "pour un propriétaire donné. Paramètre : ?proprio_uri."
        ),
        "parametres" : ["proprio_uri"],
        "sparql"     : PREFIXES + """
SELECT ?titre ?numeroTitre ?parcelle ?numeroParcelle ?droit ?typeDroit
       ?dateDebut ?dateFin ?acte ?numeroActe
WHERE {
    BIND(<{proprio_uri}> AS ?proprietaire)

    ?titre  cadastre:aPourProprietaire ?proprietaire ;
            cadastre:numeroTitre        ?numeroTitre ;
            cadastre:aPourDroit         ?droit .
    ?droit  cadastre:typeDroit          ?typeDroit ;
            cadastre:dateDebutDroit      ?dateDebut .
    OPTIONAL { ?droit cadastre:dateFinDroit ?dateFin . }
    OPTIONAL {
        ?droit  cadastre:justifiePar ?acte .
        ?acte   cadastre:numeroActe  ?numeroActe .
    }
    OPTIONAL {
        ?parcelle cadastre:aPourTitre    ?titre ;
                  cadastre:numeroParcelle ?numeroParcelle .
    }

    FILTER (!BOUND(?dateFin) || xsd:date(?dateFin) > xsd:date("2026-11-17"))
}
ORDER BY ?dateDebut
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 10. DONNÉES LIÉES : communes enrichies GeoNames
    # ════════════════════════════════════════════════════════════════════════
    "communes_geonames": {
        "nom"        : "communes_geonames",
        "titre"      : "Communes avec données GeoNames (données liées)",
        "description": "Affiche les communes avec leur enrichissement GeoNames (population, pays, timezone).",
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?commune ?nomCommune ?codeCommune ?gnUri
       ?pays ?population ?lat ?lng ?timezone
WHERE {
    ?commune  rdf:type             cadastre:Commune ;
              cadastre:nomCommune   ?nomCommune ;
              cadastre:codeCommune  ?codeCommune ;
              cadastre:lieuGeoNames ?gnUri .

    OPTIONAL { ?gnUri gn:countryCode ?pays . }
    OPTIONAL { ?gnUri gn:population  ?population . }
    OPTIONAL { ?gnUri gn:lat         ?lat . }
    OPTIONAL { ?gnUri gn:lng         ?lng . }
    OPTIONAL { ?gnUri gn:timezone    ?timezone . }
}
ORDER BY ?nomCommune
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 11. MUTATIONS PAR PÉRIODE
    # ════════════════════════════════════════════════════════════════════════
    "mutations_periode": {
        "nom"        : "mutations_periode",
        "titre"      : "Mutations foncières sur une période donnée",
        "description": "Filtre les mutations entre deux dates. Paramètres : ?date_debut, ?date_fin.",
        "parametres" : ["date_debut", "date_fin"],
        "sparql"     : PREFIXES + """
SELECT ?mutation ?typeMutation ?dateMutation ?prixMutation ?score
       ?titre ?numeroTitre ?vendeur ?nomVendeur ?acheteur ?nomAcheteur
WHERE {
    ?mutation rdf:type              cadastre:MutationFonciere ;
              cadastre:typeMutation  ?typeMutation ;
              cadastre:dateMutation  ?dateMutation ;
              cadastre:prixMutation  ?prixMutation ;
              cadastre:scoreAnomalie ?score ;
              cadastre:vendeurMutation  ?vendeur ;
              cadastre:acheteurMutation ?acheteur ;
              cadastre:aMutation        ?titre .
    ?titre    cadastre:numeroTitre     ?numeroTitre .
    ?vendeur  cadastre:nomProprietaire ?nomVendeur .
    ?acheteur cadastre:nomProprietaire ?nomAcheteur .

    FILTER (
        xsd:date(?dateMutation) >= xsd:date("{date_debut}") &&
        xsd:date(?dateMutation) <= xsd:date("{date_fin}")
    )
}
ORDER BY ?dateMutation
""",
    },

    # ════════════════════════════════════════════════════════════════════════
    # 12. TAUX DE TITREMENT PAR COMMUNE (KPI risque)
    # ════════════════════════════════════════════════════════════════════════
    "taux_titrement": {
        "nom"        : "taux_titrement",
        "titre"      : "Taux de titrement par commune (KPI risque)",
        "description": (
            "Calcule pour chaque commune : nombre total de parcelles, "
            "parcelles titrées, taux de titrement (%)."
        ),
        "parametres" : [],
        "sparql"     : PREFIXES + """
SELECT ?commune ?nomCommune
       (COUNT(DISTINCT ?parcelle)   AS ?totalParcelles)
       (COUNT(DISTINCT ?parcelleT)  AS ?parcellesTitrees)
WHERE {
    ?commune rdf:type           cadastre:Commune ;
             cadastre:nomCommune ?nomCommune .

    ?parcelle cadastre:estSitueDans ?commune ;
              rdf:type              cadastre:Parcelle .

    OPTIONAL {
        ?parcelleT cadastre:estSitueDans ?commune ;
                   rdf:type              cadastre:Parcelle ;
                   cadastre:aPourTitre   ?titre .
    }
}
GROUP BY ?commune ?nomCommune
ORDER BY ?nomCommune
""",
    },
}
