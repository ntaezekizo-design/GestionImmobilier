"""
Espaces de noms RDF utilisés dans le projet.

Standards :
  - LADM  : ISO 19152 (Land Administration Domain Model)
  - GEO   : GeoSPARQL 1.1 (OGC)
  - PROV  : PROV-O W3C
  - SF    : Simple Features (OGC)
"""

from rdflib import Namespace
from rdflib.namespace import RDF, RDFS, OWL, XSD, SKOS, DCTERMS

# ── Ontologies externes ──────────────────────────────────────────────────────
LADM      = Namespace("http://www.opengis.net/ont/ladm#")
GEO       = Namespace("http://www.opengis.net/ont/geosparql#")
SF        = Namespace("http://www.opengis.net/ont/sf#")
PROV      = Namespace("http://www.w3.org/ns/prov#")
GEONAMES  = Namespace("http://sws.geonames.org/")
GN        = Namespace("http://www.geonames.org/ontology#")
TIME      = Namespace("http://www.w3.org/2006/time#")
SCHEMA    = Namespace("https://schema.org/")

# ── Ontologie locale du projet ───────────────────────────────────────────────
CADASTRE  = Namespace("http://cadastre.ens-eze.org/ontologie#")
PARCELLE  = Namespace("http://cadastre.ens-eze.org/parcelle/")
TITRE     = Namespace("http://cadastre.ens-eze.org/titre/")
PROPRIO   = Namespace("http://cadastre.ens-eze.org/proprietaire/")
ACTE      = Namespace("http://cadastre.ens-eze.org/acte/")
COMMUNE   = Namespace("http://cadastre.ens-eze.org/commune/")
ACTIVITE  = Namespace("http://cadastre.ens-eze.org/activite/")

# ── Registre global pour les graphs rdflib ───────────────────────────────────
NAMESPACES = {
    "ladm"     : LADM,
    "geo"      : GEO,
    "sf"       : SF,
    "prov"     : PROV,
    "geonames" : GEONAMES,
    "gn"       : GN,
    "time"     : TIME,
    "schema"   : SCHEMA,
    "cadastre" : CADASTRE,
    "parcelle" : PARCELLE,
    "titre"    : TITRE,
    "proprio"  : PROPRIO,
    "acte"     : ACTE,
    "commune"  : COMMUNE,
    "activite" : ACTIVITE,
    "rdf"      : RDF,
    "rdfs"     : RDFS,
    "owl"      : OWL,
    "xsd"      : XSD,
    "skos"     : SKOS,
    "dcterms"  : DCTERMS,
}
