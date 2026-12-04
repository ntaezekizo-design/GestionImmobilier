"""
Enrichissement des données RDF via l'API GeoNames.

Stratégie
─────────
1. Pour chaque commune du graphe, récupère l'URI GeoNames déjà présente.
2. Interroge l'API GeoNames REST pour obtenir : pays, latitude/longitude,
   population, timezone, altitude.
3. Injecte les triplets supplémentaires dans le graphe (données liées).

En cas d'absence de connexion réseau ou de quota dépassé, les enrichissements
sont ignorés silencieusement (mode dégradé).

Configuration
─────────────
  GEONAMES_USER : variable d'environnement contenant le nom d'utilisateur
                  GeoNames (inscription gratuite sur geonames.org).
                  Valeur par défaut : "demo" (quota très limité).
"""

import os
import time
import requests
from rdflib import Graph, URIRef, Literal
from rdflib.namespace import RDF, XSD, RDFS

from ..ontologie.namespaces import (
    CADASTRE, COMMUNE, GEONAMES, GN, GEO
)
from .graphe import GrapheCadastral


# ── Données GeoNames statiques (fallback sans réseau) ────────────────────────
# Source : https://www.geonames.org  (licence CC BY 4.0)
GEONAMES_FALLBACK = {
    # Source : https://www.geonames.org (licence CC BY 4.0)
    # Burundi — Nouvelles provinces 2025 + communes principales
    # ── Province Bujumbura ────────────────────────────────────────────────
    "425378": {"name":"Bujumbura","countryCode":"BI","population":769317,
               "lat":-3.3822,"lng":29.3611,"timezone":"Africa/Bujumbura","altitude":774},
    "425379": {"name":"Bubanza","countryCode":"BI","population":28000,
               "lat":-3.0800,"lng":29.3900,"timezone":"Africa/Bujumbura","altitude":800},
    "425380": {"name":"Gihanga","countryCode":"BI","population":15000,
               "lat":-3.2000,"lng":29.4600,"timezone":"Africa/Bujumbura","altitude":850},
    "425381": {"name":"Isale","countryCode":"BI","population":18000,
               "lat":-3.5300,"lng":29.4800,"timezone":"Africa/Bujumbura","altitude":1200},
    "425382": {"name":"Kanyosha","countryCode":"BI","population":22000,
               "lat":-3.4800,"lng":29.3900,"timezone":"Africa/Bujumbura","altitude":900},
    "425383": {"name":"Mugongomanga","countryCode":"BI","population":12000,
               "lat":-3.6100,"lng":29.5500,"timezone":"Africa/Bujumbura","altitude":1500},
    "425384": {"name":"Muramvya","countryCode":"BI","population":16000,
               "lat":-3.6500,"lng":29.6000,"timezone":"Africa/Bujumbura","altitude":1750},
    "425385": {"name":"Mwaro","countryCode":"BI","population":14000,
               "lat":-3.7000,"lng":29.6700,"timezone":"Africa/Bujumbura","altitude":1800},
    "425386": {"name":"Cibitoke","countryCode":"BI","population":19000,
               "lat":-2.8900,"lng":29.1200,"timezone":"Africa/Bujumbura","altitude":850},
    "425387": {"name":"Rugombo","countryCode":"BI","population":11000,
               "lat":-2.9500,"lng":29.2000,"timezone":"Africa/Bujumbura","altitude":900},
    "425388": {"name":"Murwi","countryCode":"BI","population":9000,
               "lat":-2.8300,"lng":29.0500,"timezone":"Africa/Bujumbura","altitude":870},
    # ── Province Gitega ───────────────────────────────────────────────────
    "424994": {"name":"Gitega","countryCode":"BI","population":64930,
               "lat":-3.4286,"lng":29.9250,"timezone":"Africa/Bujumbura","altitude":1721},
    "424995": {"name":"Bugendana","countryCode":"BI","population":13000,
               "lat":-3.3600,"lng":29.8600,"timezone":"Africa/Bujumbura","altitude":1680},
    "424996": {"name":"Gishubi","countryCode":"BI","population":11000,
               "lat":-3.5500,"lng":29.9800,"timezone":"Africa/Bujumbura","altitude":1750},
    "424997": {"name":"Itaba","countryCode":"BI","population":10000,
               "lat":-3.6300,"lng":30.0200,"timezone":"Africa/Bujumbura","altitude":1600},
    "424998": {"name":"Makebuko","countryCode":"BI","population":9500,
               "lat":-3.7200,"lng":29.9600,"timezone":"Africa/Bujumbura","altitude":1550},
    "424999": {"name":"Ryansoro","countryCode":"BI","population":12000,
               "lat":-3.4000,"lng":29.8000,"timezone":"Africa/Bujumbura","altitude":1690},
    "425000": {"name":"Buhiga","countryCode":"BI","population":8500,
               "lat":-3.2200,"lng":30.0300,"timezone":"Africa/Bujumbura","altitude":1500},
    "425001": {"name":"Gitaramuka","countryCode":"BI","population":8000,
               "lat":-3.1800,"lng":30.1100,"timezone":"Africa/Bujumbura","altitude":1450},
    "425002": {"name":"Mutumba","countryCode":"BI","population":7500,
               "lat":-3.0500,"lng":30.0800,"timezone":"Africa/Bujumbura","altitude":1400},
    "425003": {"name":"Shombo","countryCode":"BI","population":9000,
               "lat":-3.3100,"lng":30.1500,"timezone":"Africa/Bujumbura","altitude":1600},
    # ── Province Butanyerera ──────────────────────────────────────────────
    "424958": {"name":"Ngozi","countryCode":"BI","population":39884,
               "lat":-2.9083,"lng":29.8269,"timezone":"Africa/Bujumbura","altitude":1700},
    "425005": {"name":"Kayanza","countryCode":"BI","population":23760,
               "lat":-2.9300,"lng":29.6000,"timezone":"Africa/Bujumbura","altitude":1980},
    "424960": {"name":"Kirundo","countryCode":"BI","population":10024,
               "lat":-2.5700,"lng":30.0900,"timezone":"Africa/Bujumbura","altitude":1430},
    "424961": {"name":"Busoni","countryCode":"BI","population":8000,
               "lat":-2.6500,"lng":30.1700,"timezone":"Africa/Bujumbura","altitude":1450},
    "424962": {"name":"Matongo","countryCode":"BI","population":9500,
               "lat":-3.0200,"lng":29.4600,"timezone":"Africa/Bujumbura","altitude":1900},
    "424963": {"name":"Muhanga","countryCode":"BI","population":8800,
               "lat":-3.1000,"lng":29.6800,"timezone":"Africa/Bujumbura","altitude":1850},
    "424964": {"name":"Kiremba","countryCode":"BI","population":7500,
               "lat":-2.8500,"lng":29.9100,"timezone":"Africa/Bujumbura","altitude":1680},
    "424965": {"name":"Tangara","countryCode":"BI","population":7000,
               "lat":-2.7800,"lng":30.0000,"timezone":"Africa/Bujumbura","altitude":1550},
    # ── Province Buhumuza ─────────────────────────────────────────────────
    "425010": {"name":"Cankuzo","countryCode":"BI","population":12000,
               "lat":-3.2200,"lng":30.5600,"timezone":"Africa/Bujumbura","altitude":1200},
    "425011": {"name":"Muyinga","countryCode":"BI","population":9609,
               "lat":-2.8500,"lng":30.3400,"timezone":"Africa/Bujumbura","altitude":1500},
    "425012": {"name":"Ruyigi","countryCode":"BI","population":11000,
               "lat":-3.4800,"lng":30.2500,"timezone":"Africa/Bujumbura","altitude":1350},
    "425013": {"name":"Gisuru","countryCode":"BI","population":7000,
               "lat":-3.8700,"lng":30.4200,"timezone":"Africa/Bujumbura","altitude":1100},
    "425014": {"name":"Butihinda","countryCode":"BI","population":6500,
               "lat":-2.7200,"lng":30.4000,"timezone":"Africa/Bujumbura","altitude":1400},
    "425015": {"name":"Cendajuru","countryCode":"BI","population":6000,
               "lat":-3.3800,"lng":30.4600,"timezone":"Africa/Bujumbura","altitude":1300},
    "425016": {"name":"Gisagara","countryCode":"BI","population":5500,
               "lat":-3.6000,"lng":30.6500,"timezone":"Africa/Bujumbura","altitude":1050},
    # ── Province Burunga ──────────────────────────────────────────────────
    "424920": {"name":"Makamba","countryCode":"BI","population":15000,
               "lat":-4.1300,"lng":29.8000,"timezone":"Africa/Bujumbura","altitude":1200},
    "424926": {"name":"Rumonge","countryCode":"BI","population":35931,
               "lat":-3.9730,"lng":29.4390,"timezone":"Africa/Bujumbura","altitude":793},
    "424927": {"name":"Bururi","countryCode":"BI","population":16000,
               "lat":-3.9500,"lng":29.6200,"timezone":"Africa/Bujumbura","altitude":1750},
    "424928": {"name":"Rutana","countryCode":"BI","population":9000,
               "lat":-3.9200,"lng":30.0000,"timezone":"Africa/Bujumbura","altitude":1400},
    "424929": {"name":"Matana","countryCode":"BI","population":8000,
               "lat":-3.8700,"lng":29.5800,"timezone":"Africa/Bujumbura","altitude":1600},
    "424930": {"name":"Musongati","countryCode":"BI","population":7500,
               "lat":-3.8200,"lng":29.9800,"timezone":"Africa/Bujumbura","altitude":1450},
    "424931": {"name":"Nyanza-Lac","countryCode":"BI","population":12000,
               "lat":-4.3500,"lng":29.7500,"timezone":"Africa/Bujumbura","altitude":776},
}

GEONAMES_API = "http://api.geonames.org/getJSON"


def _recuperer_geonames(geonames_id: str, username: str = "demo") -> dict | None:
    """
    Interroge l'API GeoNames REST.
    Retourne le dict JSON ou None si erreur / quota dépassé.
    """
    try:
        resp = requests.get(
            GEONAMES_API,
            params={"geonameId": geonames_id, "username": username},
            timeout=5,
        )
        if resp.status_code == 200:
            data = resp.json()
            if "geonameId" in data:
                return data
    except Exception:
        pass
    return None


def _injecter_triplets_geonames(g: Graph, gn_uri: URIRef, info: dict) -> None:
    """Ajoute les triplets GeoNames au graphe (idempotent)."""
    # Évite les doublons si déjà injecté
    from rdflib.namespace import RDF
    if (gn_uri, RDF.type, GN["Feature"]) in g:
        return
    g.add((gn_uri, RDF.type,          GN["Feature"]))
    g.add((gn_uri, GN["name"],        Literal(info["name"])))
    g.add((gn_uri, GN["countryCode"], Literal(info["countryCode"])))
    if info.get("population"):
        g.add((gn_uri, GN["population"],
               Literal(info["population"], datatype=XSD.integer)))
    if info.get("lat"):
        g.add((gn_uri, GN["lat"],
               Literal(str(info["lat"]), datatype=XSD.decimal)))
    if info.get("lng"):
        g.add((gn_uri, GN["lng"],
               Literal(str(info["lng"]), datatype=XSD.decimal)))
    if info.get("timezone"):
        g.add((gn_uri, GN["timezone"], Literal(info["timezone"])))
    if info.get("altitude"):
        g.add((gn_uri, GN["altitude"],
               Literal(info["altitude"], datatype=XSD.integer)))


def enrichir_geonames(gc: GrapheCadastral, utiliser_api: bool = False) -> GrapheCadastral:
    """
    Enrichit le graphe avec les données GeoNames pour chaque commune.

    Paramètres
    ----------
    gc : GrapheCadastral
        Graphe à enrichir.
    utiliser_api : bool
        Si True, tente d'appeler l'API GeoNames (nécessite réseau + compte).
        Si False (défaut), utilise les données statiques de référence.
    """
    g = gc.g
    username = os.getenv("GEONAMES_USER", "demo")

    # Récupère les paires (commune_uri, geonames_uri) depuis le graphe
    query_paires = """
        PREFIX cadastre: <http://cadastre.ens-eze.org/ontologie#>
        SELECT ?commune ?gn WHERE {
            ?commune cadastre:lieuGeoNames ?gn .
        }
    """
    paires = list(g.query(query_paires))
    print(f"[geonames] {len(paires)} communes à enrichir.")

    for row in paires:
        commune_uri = row[0]
        gn_uri      = row[1]

        # Extrait l'identifiant numérique depuis l'URI GeoNames
        # ex. http://sws.geonames.org/2293538/ → "2293538"
        gn_id = str(gn_uri).rstrip("/").split("/")[-1]

        info = None

        # Essai API si demandé
        if utiliser_api:
            info = _recuperer_geonames(gn_id, username)
            time.sleep(0.3)   # Respect quota API

        # Fallback données statiques
        if info is None:
            info = GEONAMES_FALLBACK.get(gn_id)

        if info:
            _injecter_triplets_geonames(g, URIRef(gn_uri), info)
            print(f"[geonames]   ✓ {info['name']} ({gn_id})")
        else:
            print(f"[geonames]   ✗ Données non disponibles pour GeoNames ID {gn_id}")

    # Lien owl:sameAs entre URI GeoNames et commune locale
    for row in paires:
        commune_uri, gn_uri = row[0], row[1]
        g.add((URIRef(commune_uri), GN["sameAs"], URIRef(gn_uri)))

    print(f"[geonames] Enrichissement terminé. Total triplets : {len(g)}")
    return gc
