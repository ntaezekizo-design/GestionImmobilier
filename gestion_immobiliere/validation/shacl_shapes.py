"""
Contraintes SHACL pour le système cadastral.

Shapes définies
───────────────
1.  ParcelleShape          – Champs obligatoires d'une parcelle
2.  TitreFoncierShape      – Champs obligatoires d'un titre + unicité du numéro
3.  ProprietaireShape      – Identification obligatoire du propriétaire
4.  PersonnePhysiqueShape  – Champs spécifiques aux personnes physiques
5.  PersonneMoraleShape    – Champs spécifiques aux personnes morales
6.  DroitShape             – Type de droit obligatoire
7.  ActeNotarieShape       – Numéro et date de l'acte obligatoires
8.  MutationFonciereShape  – Date et type de mutation obligatoires
9.  UniciteTitreShape      – Une parcelle active ne peut avoir qu'un titre
10. GeometrieShape         – Géométrie WKT non vide
11. ScoreAnomalieShape     – Score entre 0 et 1
12. ValeurPositiveShape    – Superficie et valeur estimée strictement positives
"""

from rdflib import Graph, Literal, URIRef, BNode
from rdflib.namespace import RDF, RDFS, OWL, XSD
from pathlib import Path

try:
    from rdflib.namespace import SH
except ImportError:
    SH = None

# Import manuel de SHACL si rdflib < 6.3
from rdflib import Namespace
if SH is None:
    SH = Namespace("http://www.w3.org/ns/shacl#")

from ..ontologie.namespaces import CADASTRE, GEO, PROV, NAMESPACES


# ── Helpers ──────────────────────────────────────────────────────────────────

def _shape(g, uri, target_class, label, comment=""):
    """Crée une NodeShape SHACL minimale."""
    g.add((uri, RDF.type,       SH.NodeShape))
    g.add((uri, SH.targetClass, target_class))
    g.add((uri, SH.name,        Literal(label, lang="fr")))
    if comment:
        g.add((uri, SH.description, Literal(comment, lang="fr")))


def _prop(g, shape_uri, path, **kwargs):
    """
    Ajoute une contrainte de propriété à une shape.

    kwargs acceptés :
      minCount, maxCount, datatype, nodeKind, pattern,
      minInclusive, maxInclusive, minExclusive, maxExclusive,
      uniqueLang, message, name, node
    """
    bnode = BNode()
    g.add((shape_uri, SH.property, bnode))
    g.add((bnode, SH.path, path))

    mapping = {
        "minCount"    : (SH.minCount,     XSD.integer),
        "maxCount"    : (SH.maxCount,     XSD.integer),
        "datatype"    : (SH.datatype,     None),
        "nodeKind"    : (SH.nodeKind,     None),
        "pattern"     : (SH.pattern,      XSD.string),
        "minInclusive": (SH.minInclusive, None),
        "maxInclusive": (SH.maxInclusive, None),
        "minExclusive": (SH.minExclusive, None),
        "maxExclusive": (SH.maxExclusive, None),
        "uniqueLang"  : (SH.uniqueLang,   XSD.boolean),
        "name"        : (SH.name,         XSD.string),
        "node"        : (SH.node,         None),
    }

    for key, val in kwargs.items():
        if key == "message":
            g.add((bnode, SH.message, Literal(val, lang="fr")))
            continue
        if key not in mapping:
            continue
        pred, dtype = mapping[key]
        if dtype == XSD.integer:
            g.add((bnode, pred, Literal(int(val), datatype=XSD.integer)))
        elif dtype == XSD.string:
            g.add((bnode, pred, Literal(str(val))))
        elif dtype == XSD.boolean:
            g.add((bnode, pred, Literal(bool(val), datatype=XSD.boolean)))
        elif dtype is None:
            # val est déjà un nœud RDF (URIRef, Literal)
            g.add((bnode, pred, val))
        else:
            g.add((bnode, pred, Literal(val, datatype=dtype)))

    return bnode


# ════════════════════════════════════════════════════════════════════════════
# CONSTRUCTION DES SHAPES
# ════════════════════════════════════════════════════════════════════════════

SHAPES_NS = Namespace("http://cadastre.ens-eze.org/shapes#")


def construire_shapes() -> Graph:
    """Construit et retourne le graphe SHACL des contraintes cadastrales."""
    g = Graph()
    for prefix, ns in NAMESPACES.items():
        g.bind(prefix, ns)
    g.bind("sh",     SH)
    g.bind("shapes", SHAPES_NS)

    # ── 1. ParcelleShape ────────────────────────────────────────────────────
    s = SHAPES_NS["ParcelleShape"]
    _shape(g, s, CADASTRE["Parcelle"],
           "Contraintes sur les parcelles cadastrales",
           "Vérifie les champs obligatoires et la cohérence d'une parcelle.")

    _prop(g, s, CADASTRE["numeroParcelle"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          pattern=r"^[A-Z]{2,4}-\d{3}-\d{4}$",
          name="numéro de parcelle",
          message="Le numéro de parcelle est obligatoire et doit respecter le format XX-NNN-AAAA.")

    _prop(g, s, CADASTRE["superficie"],
          minCount=1, maxCount=1,
          datatype=XSD.decimal,
          minExclusive=Literal("0", datatype=XSD.decimal),
          message="La superficie doit être un décimal strictement positif.")

    _prop(g, s, CADASTRE["usageParcelle"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="L'usage de la parcelle est obligatoire.")

    _prop(g, s, CADASTRE["estSitueDans"],
          minCount=1, maxCount=1,
          nodeKind=SH.IRI,
          message="Chaque parcelle doit être rattachée à exactement une commune.")

    _prop(g, s, GEO["hasGeometry"],
          minCount=1,
          nodeKind=SH.BlankNodeOrIRI,
          message="Chaque parcelle doit avoir au moins une géométrie GeoSPARQL.")

    # ── 2. TitreFoncierShape ────────────────────────────────────────────────
    s = SHAPES_NS["TitreFoncierShape"]
    _shape(g, s, CADASTRE["TitreFoncier"],
           "Contraintes sur les titres fonciers",
           "Vérifie la présence des champs clés et l'unicité du numéro.")

    _prop(g, s, CADASTRE["numeroTitre"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          pattern=r"^TF-[A-Z]{2,4}-\d{3}/\d{4}$",
          message="Le numéro de titre est obligatoire (format TF-XX-NNN/AAAA).")

    _prop(g, s, CADASTRE["dateEnregistrement"],
          minCount=1, maxCount=1,
          datatype=XSD.date,
          message="La date d'enregistrement du titre est obligatoire.")

    _prop(g, s, CADASTRE["valeurEstimee"],
          minCount=1, maxCount=1,
          datatype=XSD.decimal,
          minInclusive=Literal("0", datatype=XSD.decimal),
          message="La valeur estimée doit être un décimal positif ou nul.")

    _prop(g, s, CADASTRE["aPourProprietaire"],
          minCount=1,
          nodeKind=SH.IRI,
          message="Un titre foncier doit avoir au moins un propriétaire.")

    # ── 3. ProprietaireShape ────────────────────────────────────────────────
    s = SHAPES_NS["ProprietaireShape"]
    _shape(g, s, CADASTRE["Proprietaire"],
           "Contraintes sur les propriétaires",
           "Identification minimale de tout propriétaire.")

    _prop(g, s, CADASTRE["nomProprietaire"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le nom du propriétaire est obligatoire.")

    _prop(g, s, CADASTRE["cinProprietaire"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le CIN ou RCCM est obligatoire (identifiant officiel).")

    # ── 4. PersonnePhysiqueShape ────────────────────────────────────────────
    s = SHAPES_NS["PersonnePhysiqueShape"]
    _shape(g, s, CADASTRE["PersonnePhysique"],
           "Contraintes sur les personnes physiques",
           "Données personnelles sensibles – conformité RGPD.")

    _prop(g, s, CADASTRE["dateNaissanceProprietaire"],
          maxCount=1,
          datatype=XSD.date,
          message="La date de naissance ne peut être saisie qu'une seule fois (donnée sensible RGPD).")

    _prop(g, s, CADASTRE["adresseProprietaire"],
          maxCount=1,
          datatype=XSD.string,
          message="L'adresse est unique par propriétaire.")

    # ── 5. PersonneMoraleShape ───────────────────────────────────────────────
    s = SHAPES_NS["PersonneMoraleShape"]
    _shape(g, s, CADASTRE["PersonneMorale"],
           "Contraintes sur les personnes morales")

    _prop(g, s, CADASTRE["cinProprietaire"],
          minCount=1,
          pattern=r"^RC-[A-Z]{2,4}-\d{4}-[A-Z]-\d+$",
          message="Le RCCM d'une personne morale doit respecter le format RC-XX-AAAA-X-NNNNN.")

    # ── 6. DroitShape ────────────────────────────────────────────────────────
    s = SHAPES_NS["DroitShape"]
    _shape(g, s, CADASTRE["Droit"],
           "Contraintes sur les droits fonciers",
           "Type de droit et date de début obligatoires.")

    _prop(g, s, CADASTRE["typeDroit"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le type de droit (PleinePropriete, Usufruit, etc.) est obligatoire.")

    _prop(g, s, CADASTRE["dateDebutDroit"],
          minCount=1, maxCount=1,
          datatype=XSD.date,
          message="La date de début du droit est obligatoire.")

    _prop(g, s, CADASTRE["justifiePar"],
          minCount=1,
          nodeKind=SH.IRI,
          message="Tout droit foncier doit être justifié par au moins un acte notarié.")

    # ── 7. ActeNotarieShape ──────────────────────────────────────────────────
    s = SHAPES_NS["ActeNotarieShape"]
    _shape(g, s, CADASTRE["ActeNotarie"],
           "Contraintes sur les actes notariés")

    _prop(g, s, CADASTRE["numeroActe"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le numéro d'acte est obligatoire.")

    _prop(g, s, CADASTRE["dateActe"],
          minCount=1, maxCount=1,
          datatype=XSD.date,
          message="La date de l'acte est obligatoire.")

    _prop(g, s, CADASTRE["notaire"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le notaire rédacteur est obligatoire.")

    # ── 8. MutationFonciereShape ─────────────────────────────────────────────
    s = SHAPES_NS["MutationFonciereShape"]
    _shape(g, s, CADASTRE["MutationFonciere"],
           "Contraintes sur les mutations foncières",
           "Date, type et parties prenantes obligatoires.")

    _prop(g, s, CADASTRE["typeMutation"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le type de mutation est obligatoire.")

    _prop(g, s, CADASTRE["dateMutation"],
          minCount=1, maxCount=1,
          datatype=XSD.date,
          message="La date de la mutation est obligatoire.")

    _prop(g, s, CADASTRE["prixMutation"],
          minCount=1, maxCount=1,
          datatype=XSD.decimal,
          minInclusive=Literal("0", datatype=XSD.decimal),
          message="Le prix de mutation doit être un décimal positif ou nul.")

    _prop(g, s, CADASTRE["vendeurMutation"],
          minCount=1, maxCount=1,
          nodeKind=SH.IRI,
          message="La mutation doit avoir un vendeur identifié.")

    _prop(g, s, CADASTRE["acheteurMutation"],
          minCount=1, maxCount=1,
          nodeKind=SH.IRI,
          message="La mutation doit avoir un acheteur identifié.")

    # ── 9. ScoreAnomalieShape ────────────────────────────────────────────────
    s = SHAPES_NS["ScoreAnomalieShape"]
    _shape(g, s, CADASTRE["MutationFonciere"],
           "Score d'anomalie IA entre 0 et 1")

    _prop(g, s, CADASTRE["scoreAnomalie"],
          minCount=1, maxCount=1,
          datatype=XSD.decimal,
          minInclusive=Literal("0.0", datatype=XSD.decimal),
          maxInclusive=Literal("1.0", datatype=XSD.decimal),
          message="Le score d'anomalie doit être compris entre 0.0 et 1.0.")

    # ── 10. GeometrieShape ───────────────────────────────────────────────────
    s = SHAPES_NS["GeometrieShape"]
    _shape(g, s, GEO["Geometry"],
           "Contraintes sur les géométries GeoSPARQL",
           "La géométrie WKT doit être présente et non vide.")

    _prop(g, s, GEO["asWKT"],
          minCount=1, maxCount=1,
          pattern=r"^(POLYGON|POINT|LINESTRING|MULTIPOLYGON)\s*\(",
          message="La géométrie doit être un littéral WKT valide (POLYGON, POINT, etc.).")

    # ── 11. CommuneShape ─────────────────────────────────────────────────────
    s = SHAPES_NS["CommuneShape"]
    _shape(g, s, CADASTRE["Commune"],
           "Contraintes sur les communes")

    _prop(g, s, CADASTRE["nomCommune"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le nom de la commune est obligatoire.")

    _prop(g, s, CADASTRE["codeCommune"],
          minCount=1, maxCount=1,
          datatype=XSD.string,
          message="Le code commune est obligatoire.")

    _prop(g, s, CADASTRE["lieuGeoNames"],
          minCount=1,
          nodeKind=SH.IRI,
          message="Chaque commune doit avoir un lien vers GeoNames (données liées).")

    # ── 12. SPARQL shape : unicité du numéro de titre ────────────────────────
    # Utilise une contrainte SPARQL SHACL pour détecter les doublons de numéros
    s = SHAPES_NS["UniCiteNumeroTitreShape"]
    _shape(g, s, CADASTRE["TitreFoncier"],
           "Unicité du numéro de titre foncier",
           "Deux titres ne peuvent pas partager le même numéro.")

    sparql_bnode = BNode()
    g.add((s, SH.sparql, sparql_bnode))
    g.add((sparql_bnode, SH.message,
           Literal("Doublon de numéro de titre détecté : deux titres ont le même numeroTitre.",
                   lang="fr")))
    g.add((sparql_bnode, SH.select, Literal("""
        PREFIX cadastre: <http://cadastre.ens-eze.org/ontologie#>
        SELECT $this ?numero
        WHERE {
            $this cadastre:numeroTitre ?numero .
            ?autre cadastre:numeroTitre ?numero .
            FILTER ($this != ?autre)
        }
    """)))

    # ── 13. SPARQL shape : vendeur ≠ acheteur ────────────────────────────────
    s = SHAPES_NS["VendeurAcheteurDifferentsShape"]
    _shape(g, s, CADASTRE["MutationFonciere"],
           "Vendeur et acheteur distincts",
           "Une mutation ne peut avoir le même individu comme vendeur et acheteur.")

    sb = BNode()
    g.add((s, SH.sparql, sb))
    g.add((sb, SH.message,
           Literal("Le vendeur et l'acheteur d'une mutation doivent être des personnes différentes.",
                   lang="fr")))
    g.add((sb, SH.select, Literal("""
        PREFIX cadastre: <http://cadastre.ens-eze.org/ontologie#>
        SELECT $this
        WHERE {
            $this cadastre:vendeurMutation  ?v .
            $this cadastre:acheteurMutation ?a .
            FILTER (?v = ?a)
        }
    """)))

    print(f"[shacl] {len(g)} triplets de contraintes SHACL construits.")
    return g


def sauvegarder_shapes(chemin: str = "data/shapes_cadastre.ttl") -> None:
    """Sérialise les shapes SHACL en Turtle."""
    g = construire_shapes()
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=chemin, format="turtle")
    print(f"[shacl] Shapes sauvegardées → {chemin}")
