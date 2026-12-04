"""
Modèle ontologique LADM allégé + GeoSPARQL + PROV-O.

Classes définies
────────────────
LADM (ISO 19152)
  cadastre:Parcelle        ← LA_SpatialUnit
  cadastre:TitreFoncier    ← LA_BAUnit
  cadastre:Proprietaire    ← LA_Party
  cadastre:Droit           ← LA_RRR  (Right/Restriction/Responsibility)
  cadastre:ActeNotarie     ← LA_Source
  cadastre:Commune         ← groupement administratif

GeoSPARQL
  geo:Feature  (superclasse de Parcelle)
  geo:Geometry (géométrie WKT associée)

PROV-O
  cadastre:MutationFonciere  ← prov:Activity
  cadastre:VersionParcelle   ← prov:Entity

Propriétés principales
──────────────────────
  cadastre:numeroParcelle, cadastre:superficie, cadastre:usage
  cadastre:dateEnregistrement, cadastre:valeurEstimee
  cadastre:estSitueDans (Parcelle → Commune)
  cadastre:aPourTitre   (Parcelle → TitreFoncier)
  cadastre:aPourProprietaire (TitreFoncier → Proprietaire)
  geo:hasGeometry, geo:asWKT
  prov:wasGeneratedBy, prov:wasDerivedFrom, prov:wasAttributedTo
"""

from rdflib import Graph, Literal, BNode
from rdflib.namespace import RDF, RDFS, OWL, XSD, SKOS, DCTERMS
from .namespaces import (
    LADM, GEO, SF, PROV, CADASTRE, TIME, SCHEMA, NAMESPACES
)


def construire_ontologie() -> Graph:
    """
    Construit et retourne un graphe rdflib contenant l'ontologie complète
    du système cadastral (TBox).
    """
    g = Graph()

    # ── Bind des préfixes ────────────────────────────────────────────────────
    for prefix, ns in NAMESPACES.items():
        g.bind(prefix, ns)

    # ════════════════════════════════════════════════════════════════════════
    # DÉCLARATION DE L'ONTOLOGIE
    # ════════════════════════════════════════════════════════════════════════
    onto = CADASTRE["OntologieCadastre"]
    g.add((onto, RDF.type, OWL.Ontology))
    g.add((onto, DCTERMS.title,       Literal("Ontologie Cadastrale LADM", lang="fr")))
    g.add((onto, DCTERMS.description, Literal(
        "Modèle sémantique de gestion immobilière et cadastrale fondé sur "
        "LADM ISO 19152, GeoSPARQL et PROV-O.", lang="fr")))
    g.add((onto, OWL.versionInfo, Literal("1.0")))
    g.add((onto, OWL.imports, GEO["geosparql"])) 
    g.add((onto, OWL.imports, PROV["prov-o"]))

    # ════════════════════════════════════════════════════════════════════════
    # CLASSES PRINCIPALES
    # ════════════════════════════════════════════════════════════════════════

    classes = {
        # ── LADM ────────────────────────────────────────────────────────────
        "Parcelle": {
            "label"  : "Parcelle cadastrale",
            "comment": "Unité spatiale élémentaire du cadastre (LA_SpatialUnit / geo:Feature).",
            "subOf"  : [LADM["LA_SpatialUnit"], GEO["Feature"]],
            "equiv"  : None,
        },
        "TitreFoncier": {
            "label"  : "Titre foncier",
            "comment": "Unité administrative de base formalisant un droit foncier (LA_BAUnit).",
            "subOf"  : [LADM["LA_BAUnit"]],
            "equiv"  : None,
        },
        "Proprietaire": {
            "label"  : "Propriétaire",
            "comment": "Partie prenante détenant un droit foncier (LA_Party).",
            "subOf"  : [LADM["LA_Party"], PROV["Agent"]],
            "equiv"  : None,
        },
        "PersonnePhysique": {
            "label"  : "Personne physique",
            "comment": "Propriétaire individuel (LA_Party - naturalPerson).",
            "subOf"  : [CADASTRE["Proprietaire"]],
            "equiv"  : None,
        },
        "PersonneMorale": {
            "label"  : "Personne morale",
            "comment": "Société ou organisation propriétaire (LA_Party - nonNaturalPerson).",
            "subOf"  : [CADASTRE["Proprietaire"]],
            "equiv"  : None,
        },
        "Droit": {
            "label"  : "Droit foncier",
            "comment": "Droit, restriction ou responsabilité associé à une parcelle (LA_RRR).",
            "subOf"  : [LADM["LA_RRR"]],
            "equiv"  : None,
        },
        "ActeNotarie": {
            "label"  : "Acte notarié",
            "comment": "Document source officiel justifiant un droit foncier (LA_Source).",
            "subOf"  : [LADM["LA_Source"], PROV["Entity"]],
            "equiv"  : None,
        },
        "Commune": {
            "label"  : "Commune",
            "comment": "Entité administrative regroupant des parcelles.",
            "subOf"  : [GEO["Feature"]],
            "equiv"  : None,
        },
        # ── GeoSPARQL ───────────────────────────────────────────────────────
        "GeometrieParcelle": {
            "label"  : "Géométrie de parcelle",
            "comment": "Représentation géométrique WKT d'une parcelle.",
            "subOf"  : [GEO["Geometry"], SF["Polygon"]],
            "equiv"  : None,
        },
        # ── PROV-O ──────────────────────────────────────────────────────────
        "MutationFonciere": {
            "label"  : "Mutation foncière",
            "comment": "Activité de transfert de propriété entre deux parties (prov:Activity).",
            "subOf"  : [PROV["Activity"]],
            "equiv"  : None,
        },
        "VersionParcelle": {
            "label"  : "Version de parcelle",
            "comment": "État d'une parcelle à un instant donné dans son historique (prov:Entity).",
            "subOf"  : [PROV["Entity"], CADASTRE["Parcelle"]],
            "equiv"  : None,
        },
    }

    for nom, meta in classes.items():
        uri = CADASTRE[nom]
        g.add((uri, RDF.type,       OWL.Class))
        g.add((uri, RDFS.label,     Literal(meta["label"], lang="fr")))
        g.add((uri, RDFS.comment,   Literal(meta["comment"], lang="fr")))
        g.add((uri, RDFS.isDefinedBy, onto))
        for parent in meta["subOf"]:
            g.add((uri, RDFS.subClassOf, parent))

    # ════════════════════════════════════════════════════════════════════════
    # PROPRIÉTÉS D'OBJET
    # ════════════════════════════════════════════════════════════════════════
    obj_props = [
        # (URI, label, domaine, codomaine, inverseOf, comment)
        ("aPourTitre",
         "a pour titre foncier",
         CADASTRE["Parcelle"], CADASTRE["TitreFoncier"],
         "titreConcerneParcelle",
         "Relie une parcelle à son titre foncier (1 titre max par parcelle active)."),

        ("titreConcerneParcelle",
         "titre concernant la parcelle",
         CADASTRE["TitreFoncier"], CADASTRE["Parcelle"],
         "aPourTitre",
         "Inverse de aPourTitre."),

        ("aPourProprietaire",
         "a pour propriétaire",
         CADASTRE["TitreFoncier"], CADASTRE["Proprietaire"],
         "estProprietaireDe",
         "Relie un titre foncier à son ou ses propriétaires."),

        ("estProprietaireDe",
         "est propriétaire de",
         CADASTRE["Proprietaire"], CADASTRE["TitreFoncier"],
         "aPourProprietaire",
         "Inverse de aPourProprietaire."),

        ("aPourDroit",
         "a pour droit",
         CADASTRE["Parcelle"], CADASTRE["Droit"],
         None,
         "Droit grevant ou attaché à la parcelle."),

        ("estSitueDans",
         "est situé dans",
         CADASTRE["Parcelle"], CADASTRE["Commune"],
         "contientParcelle",
         "Localisation administrative de la parcelle."),

        ("contientParcelle",
         "contient la parcelle",
         CADASTRE["Commune"], CADASTRE["Parcelle"],
         "estSitueDans",
         "Inverse de estSitueDans."),

        ("justifiePar",
         "justifié par",
         CADASTRE["Droit"], CADASTRE["ActeNotarie"],
         None,
         "Document source justifiant le droit foncier."),

        ("estIssuDe",
         "est issu de",
         CADASTRE["VersionParcelle"], CADASTRE["Parcelle"],
         None,
         "Version issue de la parcelle mère (prov:wasDerivedFrom)."),

        ("aMutation",
         "a pour mutation",
         CADASTRE["TitreFoncier"], CADASTRE["MutationFonciere"],
         None,
         "Mutation foncière associée à ce titre."),

        ("vendeurMutation",
         "vendeur de la mutation",
         CADASTRE["MutationFonciere"], CADASTRE["Proprietaire"],
         None,
         "Propriétaire cédant lors de la mutation."),

        ("acheteurMutation",
         "acheteur de la mutation",
         CADASTRE["MutationFonciere"], CADASTRE["Proprietaire"],
         None,
         "Propriétaire acquéreur lors de la mutation."),

        ("lieuGeoNames",
         "lieu GeoNames",
         CADASTRE["Commune"], None,
         None,
         "Lien vers l'entité GeoNames correspondant à la commune."),
    ]

    for item in obj_props:
        uri_str, label, domain, codom, inverse, comment = item
        uri = CADASTRE[uri_str]
        g.add((uri, RDF.type,       OWL.ObjectProperty))
        g.add((uri, RDFS.label,     Literal(label, lang="fr")))
        g.add((uri, RDFS.comment,   Literal(comment, lang="fr")))
        g.add((uri, RDFS.isDefinedBy, onto))
        if domain:
            g.add((uri, RDFS.domain, domain))
        if codom:
            g.add((uri, RDFS.range, codom))
        if inverse:
            g.add((uri, OWL.inverseOf, CADASTRE[inverse]))

    # ════════════════════════════════════════════════════════════════════════
    # PROPRIÉTÉS DE DONNÉES
    # ════════════════════════════════════════════════════════════════════════
    data_props = [
        # (URI, label, domaine, xsd_type, comment)
        ("numeroParcelle",    "numéro de parcelle",
         CADASTRE["Parcelle"],     XSD.string,
         "Identifiant unique de la parcelle dans le cadastre."),

        ("superficie",        "superficie (m²)",
         CADASTRE["Parcelle"],     XSD.decimal,
         "Superficie de la parcelle en mètres carrés."),

        ("usageParcelle",     "usage de la parcelle",
         CADASTRE["Parcelle"],     XSD.string,
         "Destination principale : résidentiel, agricole, commercial, industriel."),

        ("coordonneesWKT",    "géométrie WKT",
         CADASTRE["Parcelle"],     GEO["wktLiteral"],
         "Géométrie de la parcelle encodée en WKT (EPSG:4326)."),

        ("numeroTitre",       "numéro du titre foncier",
         CADASTRE["TitreFoncier"], XSD.string,
         "Référence officielle du titre foncier."),

        ("dateEnregistrement","date d'enregistrement",
         CADASTRE["TitreFoncier"], XSD.date,
         "Date de création ou de mise à jour du titre foncier."),

        ("valeurEstimee",     "valeur estimée (FCFA)",
         CADASTRE["TitreFoncier"], XSD.decimal,
         "Valeur vénale estimée de la propriété en FCFA."),

        ("typeDroit",         "type de droit",
         CADASTRE["Droit"],        XSD.string,
         "Catégorie du droit : pleine propriété, usufruit, servitude, hypothèque."),

        ("dateDebutDroit",    "date de début du droit",
         CADASTRE["Droit"],        XSD.date,
         "Date d'entrée en vigueur du droit foncier."),

        ("dateFinDroit",      "date de fin du droit",
         CADASTRE["Droit"],        XSD.date,
         "Date d'expiration du droit (si limité dans le temps)."),

        ("nomProprietaire",   "nom du propriétaire",
         CADASTRE["Proprietaire"], XSD.string,
         "Nom complet de la personne physique ou dénomination sociale."),

        ("cinProprietaire",   "CIN / RCCM",
         CADASTRE["Proprietaire"], XSD.string,
         "Identifiant officiel : CIN pour personne physique, RCCM pour personne morale."),

        ("telephoneProprietaire", "téléphone",
         CADASTRE["Proprietaire"], XSD.string,
         "Numéro de téléphone du propriétaire."),

        ("adresseProprietaire",   "adresse",
         CADASTRE["Proprietaire"], XSD.string,
         "Adresse postale du propriétaire."),

        ("dateNaissanceProprietaire", "date de naissance",
         CADASTRE["PersonnePhysique"], XSD.date,
         "Date de naissance (données personnelles sensibles – RGPD)."),

        ("numeroActe",        "numéro d'acte",
         CADASTRE["ActeNotarie"],  XSD.string,
         "Référence de l'acte notarié."),

        ("dateActe",          "date de l'acte",
         CADASTRE["ActeNotarie"],  XSD.date,
         "Date de signature de l'acte."),

        ("notaire",           "notaire rédacteur",
         CADASTRE["ActeNotarie"],  XSD.string,
         "Nom du notaire ayant rédigé l'acte."),

        ("nomCommune",        "nom de la commune",
         CADASTRE["Commune"],      XSD.string,
         "Dénomination officielle de la commune."),

        ("codeCommune",       "code commune",
         CADASTRE["Commune"],      XSD.string,
         "Code officiel de la commune."),

        # Mutation / PROV-O
        ("dateMutation",      "date de la mutation",
         CADASTRE["MutationFonciere"], XSD.date,
         "Date à laquelle la mutation foncière a été réalisée."),

        ("prixMutation",      "prix de la mutation (FCFA)",
         CADASTRE["MutationFonciere"], XSD.decimal,
         "Prix de cession déclaré lors de la mutation foncière."),

        ("typeMutation",      "type de mutation",
         CADASTRE["MutationFonciere"], XSD.string,
         "Catégorie de mutation : vente, donation, héritage, échange."),

        ("scoreAnomalie",     "score d'anomalie IA",
         CADASTRE["MutationFonciere"], XSD.decimal,
         "Score calculé par le module IA pour détecter les transactions suspectes."),
    ]

    for item in data_props:
        uri_str, label, domain, rng, comment = item
        uri = CADASTRE[uri_str]
        g.add((uri, RDF.type,       OWL.DatatypeProperty))
        g.add((uri, RDFS.label,     Literal(label, lang="fr")))
        g.add((uri, RDFS.comment,   Literal(comment, lang="fr")))
        g.add((uri, RDFS.isDefinedBy, onto))
        g.add((uri, RDFS.domain,    domain))
        g.add((uri, RDFS.range,     rng))

    # ════════════════════════════════════════════════════════════════════════
    # INDIVIDUS DE RÉFÉRENCE (énumérations)
    # ════════════════════════════════════════════════════════════════════════
    usages = ["Résidentiel", "Agricole", "Commercial", "Industriel",
              "Administratif", "Mixte", "NonDefini"]
    for u in usages:
        uri = CADASTRE[f"Usage_{u}"]
        g.add((uri, RDF.type,   SKOS.Concept))
        g.add((uri, SKOS.prefLabel, Literal(u, lang="fr")))
        g.add((uri, SKOS.inScheme,  CADASTRE["UsageParcelle"]))

    types_droits = ["PleinePropriete", "Usufruit", "NuePropriete",
                    "Servitude", "Hypotheque", "Emphyteose", "Bail"]
    for d in types_droits:
        uri = CADASTRE[f"Droit_{d}"]
        g.add((uri, RDF.type,   SKOS.Concept))
        g.add((uri, SKOS.prefLabel, Literal(d, lang="fr")))
        g.add((uri, SKOS.inScheme,  CADASTRE["TypesDroit"]))

    return g


def sauvegarder_ontologie(chemin: str = "data/ontologie_cadastre.ttl") -> None:
    """Sérialise l'ontologie en Turtle vers le fichier indiqué."""
    g = construire_ontologie()
    g.serialize(destination=chemin, format="turtle")
    print(f"[ontologie] Ontologie sauvegardée → {chemin}")
    print(f"[ontologie] {len(g)} triplets.")
