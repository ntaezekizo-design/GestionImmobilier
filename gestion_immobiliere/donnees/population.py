"""
Population du graphe RDF – Burundi (réforme administrative 2025).

5 nouvelles provinces (juillet 2025) :
  - Bujumbura  (capitale économique)   → 11 communes
  - Gitega     (capitale politique)    → 10 communes
  - Butanyerera (nord)                 →  8 communes
  - Buhumuza   (est)                   →  7 communes
  - Burunga    (sud)                   →  7 communes
                                       = 43 communes total

Monnaie : Franc Burundais (Fbu)
Sources : Loi Organique N°1/05 du 16/03/2023, Wikipedia (CC BY-SA)
"""

from rdflib import Graph, Literal
from rdflib.namespace import RDF, XSD

from ..ontologie.namespaces import (
    CADASTRE, PARCELLE, TITRE, PROPRIO, ACTE, COMMUNE, ACTIVITE,
    GEO, SF, PROV, GEONAMES, GN
)
from ..ontologie.schema import construire_ontologie
from .graphe import GrapheCadastral


# ════════════════════════════════════════════════════════════════════════════
# PROVINCES (2025) + COMMUNES
# ════════════════════════════════════════════════════════════════════════════
# Format : (province_id, nom_province, capitale, [communes...], geonames_id, lat, lon)

PROVINCES_DATA = [
    # ── Bujumbura (capitale écon., ouest) ────────────────────────────────
    # Anciennes : Bujumbura Mairie + Bujumbura Rural + Bubanza + Cibitoke + Muramvya + Mwaro
    ("PROV-BUJ", "Bujumbura", "Bujumbura", "BI-BUJ", "425378", -3.3822, 29.3611,
     [("C001","Bujumbura Mairie","BI-BUJ-01","425378",-3.3822,29.3611),
      ("C002","Bubanza",        "BI-BUJ-02","425379",-3.0800,29.3900),
      ("C003","Gihanga",        "BI-BUJ-03","425380",-3.2000,29.4600),
      ("C004","Isale",          "BI-BUJ-04","425381",-3.5300,29.4800),
      ("C005","Kanyosha",       "BI-BUJ-05","425382",-3.4800,29.3900),
      ("C006","Mugongomanga",   "BI-BUJ-06","425383",-3.6100,29.5500),
      ("C007","Muramvya",       "BI-BUJ-07","425384",-3.6500,29.6000),
      ("C008","Mwaro",          "BI-BUJ-08","425385",-3.7000,29.6700),
      ("C009","Cibitoke",       "BI-BUJ-09","425386",-2.8900,29.1200),
      ("C010","Rugombo",        "BI-BUJ-10","425387",-2.9500,29.2000),
      ("C011","Murwi",          "BI-BUJ-11","425388",-2.8300,29.0500),
     ]),

    # ── Gitega (capitale pol., centre) ───────────────────────────────────
    # Anciennes : Gitega + Muyinga (partie) + Karuzi
    ("PROV-GTG", "Gitega", "Gitega", "BI-GTG", "424994", -3.4286, 29.9250,
     [("C012","Gitega",     "BI-GTG-01","424994",-3.4286,29.9250),
      ("C013","Bugendana",  "BI-GTG-02","424995",-3.3600,29.8600),
      ("C014","Gishubi",    "BI-GTG-03","424996",-3.5500,29.9800),
      ("C015","Itaba",      "BI-GTG-04","424997",-3.6300,30.0200),
      ("C016","Makebuko",   "BI-GTG-05","424998",-3.7200,29.9600),
      ("C017","Ryansoro",   "BI-GTG-06","424999",-3.4000,29.8000),
      ("C018","Buhiga",     "BI-GTG-07","425000",-3.2200,30.0300),
      ("C019","Gitaramuka", "BI-GTG-08","425001",-3.1800,30.1100),
      ("C020","Mutumba",    "BI-GTG-09","425002",-3.0500,30.0800),
      ("C021","Shombo",     "BI-GTG-10","425003",-3.3100,30.1500),
     ]),

    # ── Butanyerera (nord) ────────────────────────────────────────────────
    # Anciennes : Kayanza + Kirundo + Ngozi (+ partie Muramvya)
    ("PROV-BUT", "Butanyerera", "Ngozi", "BI-BUT", "424958", -2.9083, 29.8269,
     [("C022","Ngozi",    "BI-BUT-01","424958",-2.9083,29.8269),
      ("C023","Kayanza",  "BI-BUT-02","425005",-2.9300,29.6000),
      ("C024","Kirundo",  "BI-BUT-03","424960",-2.5700,30.0900),
      ("C025","Busoni",   "BI-BUT-04","424961",-2.6500,30.1700),
      ("C026","Matongo",  "BI-BUT-05","424962",-3.0200,29.4600),
      ("C027","Muhanga",  "BI-BUT-06","424963",-3.1000,29.6800),
      ("C028","Kiremba",  "BI-BUT-07","424964",-2.8500,29.9100),
      ("C029","Tangara",  "BI-BUT-08","424965",-2.7800,30.0000),
     ]),

    # ── Buhumuza (est) ────────────────────────────────────────────────────
    # Anciennes : Cankuzo + Muyinga + Ruyigi
    ("PROV-BUH", "Buhumuza", "Cankuzo", "BI-BUH", "425010", -3.2000, 30.5500,
     [("C030","Cankuzo",    "BI-BUH-01","425010",-3.2200,30.5600),
      ("C031","Muyinga",    "BI-BUH-02","425011",-2.8500,30.3400),
      ("C032","Ruyigi",     "BI-BUH-03","425012",-3.4800,30.2500),
      ("C033","Gisuru",     "BI-BUH-04","425013",-3.8700,30.4200),
      ("C034","Butihinda",  "BI-BUH-05","425014",-2.7200,30.4000),
      ("C035","Cendajuru",  "BI-BUH-06","425015",-3.3800,30.4600),
      ("C036","Gisagara",   "BI-BUH-07","425016",-3.6000,30.6500),
     ]),

    # ── Burunga (sud) ─────────────────────────────────────────────────────
    # Anciennes : Bururi + Makamba + Rutana + communes de Rumonge
    ("PROV-BUR", "Burunga", "Makamba", "BI-BUR", "424926", -4.1300, 29.8000,
     [("C037","Makamba",   "BI-BUR-01","424920",-4.1300,29.8000),
      ("C038","Rumonge",   "BI-BUR-02","424926",-3.9730,29.4390),
      ("C039","Bururi",    "BI-BUR-03","424927",-3.9500,29.6200),
      ("C040","Rutana",    "BI-BUR-04","424928",-3.9200,30.0000),
      ("C041","Matana",    "BI-BUR-05","424929",-3.8700,29.5800),
      ("C042","Musongati", "BI-BUR-06","424930",-3.8200,29.9800),
      ("C043","Nyanza",    "BI-BUR-07","424931",-4.3500,29.7500),
     ]),
]

# Aplatissement pour usage direct
COMMUNES_DATA = []
COMMUNE_TO_PROVINCE = {}
for prov in PROVINCES_DATA:
    prov_id, prov_nom = prov[0], prov[1]
    for c in prov[7]:
        cid, nom, code, gn_id, lat, lon = c
        COMMUNES_DATA.append((cid, nom, code, gn_id, f"POINT({lon} {lat})"))
        COMMUNE_TO_PROVINCE[cid] = (prov_id, prov_nom)


# ════════════════════════════════════════════════════════════════════════════
# PROPRIÉTAIRES (12)
# ════════════════════════════════════════════════════════════════════════════
PROPRIETAIRES_DATA = [
    ("PR001","PersonnePhysique","Nkurunziza Jean-Pierre",
     "BI0012345","+25779012345","Quartier Rohero, Bujumbura","1972-05-20"),
    ("PR002","PersonnePhysique","Hakizimana Marie-Claire",
     "BI0023456","+25779023456","Avenue du Large, Bujumbura","1985-03-11"),
    ("PR003","PersonnePhysique","Ndayishimiye Emmanuel",
     "BI0034567","+25779034567","Colline Mushasha, Gitega","1968-07-04"),
    ("PR004","PersonnePhysique","Niyonzima Esperance",
     "BI0045678","+25779045678","Quartier Centre, Ngozi","1991-09-25"),
    ("PR005","PersonnePhysique","Havyarimana Pascal",
     "BI0056789","+25779056789","Avenue Kayanza, Kayanza","1963-01-14"),
    ("PR006","PersonnePhysique","Ntahonvukiye Colette",
     "BI0067890","+25779067890","Bord du Lac, Rumonge","1979-11-30"),
    ("PR007","PersonneMorale","Societe Immobiliere du Burundi SARL",
     "RC-BJM-2008-B-10045","+25722345678","Boulevard de l'Uprona, Bujumbura",None),
    ("PR008","PersonneMorale","Groupe Foncier Gitega SA",
     "RC-GTG-2012-A-20089","+25722456789","Avenue Ntare, Gitega",None),
    ("PR009","PersonnePhysique","Barandagiye Theodore",
     "BI0089012","+25779089012","Quartier Cibitoke, Bujumbura","1976-04-08"),
    ("PR010","PersonnePhysique","Nzeyimana Angelique",
     "BI0090123","+25779090123","Colline Bugendana, Gitega","1988-12-03"),
    ("PR011","PersonnePhysique","Sindayigaya Lambert",
     "BI0101234","+25779101234","Centre-ville, Ngozi","1961-06-19"),
    ("PR012","PersonneMorale","Invest Foncier Burundi",
     "RC-BJM-2016-C-30012","+25722567890","Zone Industrielle, Bujumbura",None),
]

# ════════════════════════════════════════════════════════════════════════════
# PARCELLES (25) – réparties sur les 5 nouvelles provinces
# ════════════════════════════════════════════════════════════════════════════
PARCELLES_DATA = [
    # ── BUJUMBURA (C001) ─────────────────────────────────────────────────
    ("P001","BJM-001-2020","Résidentiel", 480.0,"C001",
     "POLYGON((29.3600 -3.3810,29.3620 -3.3810,29.3620 -3.3830,29.3600 -3.3830,29.3600 -3.3810))"),
    ("P002","BJM-002-2019","Commercial",  920.0,"C001",
     "POLYGON((29.3625 -3.3815,29.3650 -3.3815,29.3650 -3.3840,29.3625 -3.3840,29.3625 -3.3815))"),
    # P003 chevauche P001 et P002 intentionnellement
    ("P003","BJM-003-2021","Résidentiel", 350.0,"C001",
     "POLYGON((29.3608 -3.3818,29.3630 -3.3818,29.3630 -3.3838,29.3608 -3.3838,29.3608 -3.3818))"),
    ("P004","BJM-004-2017","Industriel", 3200.0,"C001",
     "POLYGON((29.3700 -3.3900,29.3760 -3.3900,29.3760 -3.3950,29.3700 -3.3950,29.3700 -3.3900))"),
    ("P005","BJM-005-2015","Administratif",1500.0,"C001",
     "POLYGON((29.3550 -3.3780,29.3580 -3.3780,29.3580 -3.3810,29.3550 -3.3810,29.3550 -3.3780))"),

    # ── GITEGA (C012) ────────────────────────────────────────────────────
    ("P006","GTG-001-2018","Résidentiel", 520.0,"C012",
     "POLYGON((29.9230 -3.4270,29.9250 -3.4270,29.9250 -3.4295,29.9230 -3.4295,29.9230 -3.4270))"),
    ("P007","GTG-002-2020","Commercial",  780.0,"C012",
     "POLYGON((29.9255 -3.4260,29.9280 -3.4260,29.9280 -3.4285,29.9255 -3.4285,29.9255 -3.4260))"),
    # P008 chevauche P006
    ("P008","GTG-003-2022","Résidentiel", 410.0,"C012",
     "POLYGON((29.9238 -3.4278,29.9258 -3.4278,29.9258 -3.4300,29.9238 -3.4300,29.9238 -3.4278))"),
    ("P009","GTG-004-2016","Agricole",  8500.0,"C013",
     "POLYGON((29.8550 -3.3600,29.8650 -3.3600,29.8650 -3.3700,29.8550 -3.3700,29.8550 -3.3600))"),

    # ── BUTANYERERA – Ngozi (C022) ────────────────────────────────────────
    ("P010","NGZ-001-2019","Résidentiel", 390.0,"C022",
     "POLYGON((29.8250 -2.9070,29.8270 -2.9070,29.8270 -2.9095,29.8250 -2.9095,29.8250 -2.9070))"),
    ("P011","NGZ-002-2021","Commercial",  650.0,"C022",
     "POLYGON((29.8275 -2.9065,29.8300 -2.9065,29.8300 -2.9090,29.8275 -2.9090,29.8275 -2.9065))"),
    # P012 chevauche P010
    ("P012","NGZ-003-2023","Résidentiel", 300.0,"C022",
     "POLYGON((29.8260 -2.9080,29.8278 -2.9080,29.8278 -2.9100,29.8260 -2.9100,29.8260 -2.9080))"),

    # ── BUTANYERERA – Kayanza (C023) ──────────────────────────────────────
    ("P013","KYZ-001-2017","Agricole", 12000.0,"C023",
     "POLYGON((29.5970 -2.9280,29.6070 -2.9280,29.6070 -2.9380,29.5970 -2.9380,29.5970 -2.9280))"),
    ("P014","KYZ-002-2020","Résidentiel",  450.0,"C023",
     "POLYGON((29.6010 -2.9250,29.6030 -2.9250,29.6030 -2.9270,29.6010 -2.9270,29.6010 -2.9250))"),

    # ── BUHUMUZA – Cankuzo (C030) ─────────────────────────────────────────
    ("P015","CNK-001-2018","Agricole", 15000.0,"C030",
     "POLYGON((30.5550 -3.2200,30.5650 -3.2200,30.5650 -3.2300,30.5550 -3.2300,30.5550 -3.2200))"),
    ("P016","CNK-002-2021","Résidentiel",  430.0,"C030",
     "POLYGON((30.5560 -3.2180,30.5580 -3.2180,30.5580 -3.2200,30.5560 -3.2200,30.5560 -3.2180))"),

    # ── BUHUMUZA – Muyinga (C031) ─────────────────────────────────────────
    ("P017","MYG-001-2019","Commercial",  700.0,"C031",
     "POLYGON((30.3380 -2.8490,30.3400 -2.8490,30.3400 -2.8515,30.3380 -2.8515,30.3380 -2.8490))"),

    # ── BURUNGA – Rumonge (C038) ──────────────────────────────────────────
    ("P018","RMG-001-2016","Résidentiel",  510.0,"C038",
     "POLYGON((29.4370 -3.9710,29.4390 -3.9710,29.4390 -3.9735,29.4370 -3.9735,29.4370 -3.9710))"),
    ("P019","RMG-002-2020","Commercial",  830.0,"C038",
     "POLYGON((29.4395 -3.9705,29.4420 -3.9705,29.4420 -3.9730,29.4395 -3.9730,29.4395 -3.9705))"),

    # ── BURUNGA – Makamba (C037) ──────────────────────────────────────────
    ("P020","MKB-001-2018","Agricole",  9800.0,"C037",
     "POLYGON((29.7980 -4.1280,29.8080 -4.1280,29.8080 -4.1380,29.7980 -4.1380,29.7980 -4.1280))"),
    ("P021","MKB-002-2022","Résidentiel",  460.0,"C037",
     "POLYGON((29.7990 -4.1250,29.8010 -4.1250,29.8010 -4.1270,29.7990 -4.1270,29.7990 -4.1250))"),

    # ── Cibitoke (C009) – Bujumbura province ─────────────────────────────
    ("P022","CBT-001-2020","Résidentiel",  380.0,"C009",
     "POLYGON((29.1180 -2.8880,29.1200 -2.8880,29.1200 -2.8905,29.1180 -2.8905,29.1180 -2.8880))"),

    # ── Bubanza (C002) – Bujumbura province ──────────────────────────────
    ("P023","BBZ-001-2019","Agricole", 11000.0,"C002",
     "POLYGON((29.3850 -3.0750,29.3950 -3.0750,29.3950 -3.0850,29.3850 -3.0850,29.3850 -3.0750))"),

    # P024 et P025 sans titre (pour KPI taux de titrement)
    ("P024","NGZ-004-2023","Résidentiel",  420.0,"C022",
     "POLYGON((29.8285 -2.9050,29.8305 -2.9050,29.8305 -2.9070,29.8285 -2.9070,29.8285 -2.9050))"),
    ("P025","RMG-003-2015","Agricole",  8500.0,"C038",
     "POLYGON((29.4500 -3.9700,29.4600 -3.9700,29.4600 -3.9800,29.4500 -3.9800,29.4500 -3.9700))"),
]

# ════════════════════════════════════════════════════════════════════════════
# TITRES FONCIERS (20) — P024 et P025 sans titre
# ════════════════════════════════════════════════════════════════════════════
TITRES_DATA = [
    # (id, numero, date_enreg, valeur_fbu, parcelle_id, proprio_id)
    ("T001","TF-BJM-001/2020","2020-04-15",  52_000_000,"P001","PR001"),
    ("T002","TF-BJM-002/2019","2019-09-20", 110_000_000,"P002","PR007"),
    ("T003","TF-BJM-003/2021","2021-02-10",  38_000_000,"P003","PR002"),
    ("T004","TF-BJM-004/2017","2017-06-01", 285_000_000,"P004","PR012"),
    ("T005","TF-BJM-005/2015","2015-11-25",  95_000_000,"P005","PR007"),
    ("T006","TF-GTG-001/2018","2018-07-30",  60_000_000,"P006","PR003"),
    ("T007","TF-GTG-002/2020","2020-12-05",  88_000_000,"P007","PR008"),
    ("T008","TF-GTG-003/2022","2022-03-18",  44_000_000,"P008","PR010"),
    ("T009","TF-GTG-004/2016","2016-08-12",  22_000_000,"P009","PR003"),
    ("T010","TF-NGZ-001/2019","2019-05-07",  35_000_000,"P010","PR004"),
    ("T011","TF-NGZ-002/2021","2021-10-22",  58_000_000,"P011","PR011"),
    ("T012","TF-NGZ-003/2023","2023-06-15",  32_000_000,"P012","PR004"),
    ("T013","TF-KYZ-001/2017","2017-03-14",  18_000_000,"P013","PR005"),
    ("T014","TF-KYZ-002/2020","2020-07-28",  48_000_000,"P014","PR009"),
    ("T015","TF-CNK-001/2018","2018-11-20",  25_000_000,"P015","PR005"),
    ("T016","TF-CNK-002/2021","2021-08-10",  40_000_000,"P016","PR009"),
    ("T017","TF-MYG-001/2019","2019-03-25",  65_000_000,"P017","PR008"),
    ("T018","TF-RMG-001/2016","2016-01-20",  42_000_000,"P018","PR006"),
    ("T019","TF-RMG-002/2020","2020-11-03",  72_000_000,"P019","PR008"),
    ("T020","TF-MKB-001/2018","2018-05-14",  30_000_000,"P020","PR006"),
]

DROITS_DATA = [
    ("D001","PleinePropriete","2020-04-15",None,       "T001","A001"),
    ("D002","PleinePropriete","2019-09-20",None,       "T002","A002"),
    ("D003","Hypotheque",     "2021-02-10","2031-02-10","T003","A003"),
    ("D004","PleinePropriete","2021-02-10",None,       "T003","A003"),
    ("D005","PleinePropriete","2017-06-01",None,       "T004","A004"),
    ("D006","PleinePropriete","2015-11-25",None,       "T005","A005"),
    ("D007","PleinePropriete","2018-07-30",None,       "T006","A006"),
    ("D008","PleinePropriete","2020-12-05",None,       "T007","A007"),
    ("D009","PleinePropriete","2022-03-18",None,       "T008","A008"),
    ("D010","PleinePropriete","2016-08-12",None,       "T009","A009"),
    ("D011","Servitude",      "2019-05-07",None,       "T010","A010"),
    ("D012","PleinePropriete","2019-05-07",None,       "T010","A010"),
    ("D013","PleinePropriete","2021-10-22",None,       "T011","A011"),
    ("D014","PleinePropriete","2017-03-14",None,       "T013","A013"),
    ("D015","Emphyteose",     "2016-01-20","2066-01-20","T018","A014"),
]

ACTES_DATA = [
    ("A001","ACT-BJM-2020-001","2020-04-13","Me Irakoze Innocent"),
    ("A002","ACT-BJM-2019-004","2019-09-18","Me Nkurunziza Beatrice"),
    ("A003","ACT-BJM-2021-002","2021-02-08","Me Irakoze Innocent"),
    ("A004","ACT-BJM-2017-007","2017-05-29","Me Havyarimana Fulgence"),
    ("A005","ACT-BJM-2015-003","2015-11-23","Me Nkurunziza Beatrice"),
    ("A006","ACT-GTG-2018-005","2018-07-28","Me Ndayishimiye Alexis"),
    ("A007","ACT-GTG-2020-008","2020-12-02","Me Ndayishimiye Alexis"),
    ("A008","ACT-GTG-2022-001","2022-03-16","Me Nzeyimana Christine"),
    ("A009","ACT-GTG-2016-006","2016-08-10","Me Ndayishimiye Alexis"),
    ("A010","ACT-NGZ-2019-003","2019-05-05","Me Sindayigaya Joseph"),
    ("A011","ACT-NGZ-2021-004","2021-10-20","Me Sindayigaya Joseph"),
    ("A012","ACT-NGZ-2023-002","2023-06-13","Me Sindayigaya Joseph"),
    ("A013","ACT-KYZ-2017-002","2017-03-12","Me Barandagiye Tharcisse"),
    ("A014","ACT-RMG-2016-001","2016-01-18","Me Ntahonvukiye Rodrigue"),
    ("A015","ACT-RMG-2019-005","2019-11-01","Me Ntahonvukiye Rodrigue"),
]

MUTATIONS_DATA = [
    # (id, type, date, prix_fbu, titre_id, vendeur_id, acheteur_id, suspect)
    ("M001","Vente",   "2019-09-20",110_000_000,"T002","PR009","PR007",False),
    ("M002","Vente",   "2020-04-15", 52_000_000,"T001","PR011","PR001",False),
    ("M003","Donation","2021-02-10",          0,"T003","PR001","PR002",False),
    ("M004","Vente",   "2017-06-01",285_000_000,"T004","PR005","PR012",False),
    ("M005","Vente",   "2022-03-18", 44_000_000,"T008","PR006","PR010",False),
    ("M006","Heritage","2016-08-12",          0,"T009","PR010","PR003",False),
    ("M007","Vente",   "2019-05-07", 35_000_000,"T010","PR003","PR004",False),
    # ── Suspectes : rotation rapide T004 avec prix dérisoires ─────────────
    ("M008","Vente",   "2023-02-01",  1_200_000,"T004","PR012","PR002",True),
    ("M009","Vente",   "2023-02-10",    800_000,"T004","PR002","PR009",True),
    ("M010","Vente",   "2023-02-20",  1_500_000,"T004","PR009","PR012",True),
    # ── Suspectes : fréquence élevée T005 ─────────────────────────────────
    ("M011","Vente",   "2023-04-01",  2_000_000,"T005","PR007","PR001",True),
    ("M012","Vente",   "2023-04-12",  1_800_000,"T005","PR001","PR007",True),
    # ── Normales ──────────────────────────────────────────────────────────
    ("M013","Vente",   "2018-07-30", 60_000_000,"T006","PR010","PR003",False),
    ("M014","Vente",   "2020-12-05", 88_000_000,"T007","PR004","PR008",False),
    ("M015","Echange", "2015-11-25", 95_000_000,"T005","PR009","PR007",False),
    ("M016","Vente",   "2016-01-20", 42_000_000,"T018","PR010","PR006",False),
    ("M017","Vente",   "2017-03-14", 18_000_000,"T013","PR006","PR005",False),
    ("M018","Vente",   "2021-10-22", 58_000_000,"T011","PR011","PR004",False),
    ("M019","Vente",   "2019-11-03", 72_000_000,"T019","PR005","PR008",False),
    ("M020","Vente",   "2020-07-28", 48_000_000,"T014","PR006","PR009",False),
    ("M021","Donation","2022-11-15",          0,"T013","PR005","PR004",False),
    ("M022","Vente",   "2021-05-10", 65_000_000,"T007","PR008","PR003",False),
    ("M023","Heritage","2017-09-20",          0,"T006","PR011","PR003",False),
    # ── Suspecte : donation avec prix non nul ─────────────────────────────
    ("M024","Donation","2023-06-01",  5_000_000,"T003","PR002","PR001",True),
    ("M025","Vente",   "2023-10-15", 78_000_000,"T007","PR003","PR010",False),
]


# ════════════════════════════════════════════════════════════════════════════
# POPULATION DU GRAPHE
# ════════════════════════════════════════════════════════════════════════════

def peupler_graphe(gc: GrapheCadastral) -> GrapheCadastral:
    g = gc.g
    for triple in construire_ontologie():
        g.add(triple)
    _ajouter_provinces(g)
    _ajouter_communes(g)
    _ajouter_proprietaires(g)
    _ajouter_actes(g)
    _ajouter_parcelles(g)
    _ajouter_titres(g)
    _ajouter_droits(g)
    _ajouter_mutations(g)
    print(f"[population] Graphe peuple (Burundi 2025) : {len(g)} triplets.")
    return gc


def _lit(val, dtype=XSD.string):
    if val is None:
        return None
    return Literal(val, datatype=dtype)


def _ajouter_provinces(g):
    """Ajoute les 5 nouvelles provinces comme entités RDF."""
    PROV_NS = COMMUNE  # on réutilise l'espace de noms commune avec le préfixe PROV-
    for prov in PROVINCES_DATA:
        prov_id, nom, capitale, code, gn_id, lat, lon, communes = prov
        uri = COMMUNE[prov_id]
        g.add((uri, RDF.type, CADASTRE["Province"]))
        g.add((uri, CADASTRE["nomCommune"],  _lit(nom)))
        g.add((uri, CADASTRE["codeCommune"], _lit(code)))
        g.add((uri, CADASTRE["nomCommune"],  _lit(nom)))
        # Lien GeoNames de la capitale
        gn_uri = GEONAMES[f"{gn_id}/"]
        g.add((uri, CADASTRE["lieuGeoNames"], gn_uri))
        g.add((gn_uri, RDF.type, GN["Feature"]))
        # Géométrie centroïde
        wkt = f"POINT({lon} {lat})"
        geom_uri = COMMUNE[f"{prov_id}_geom"]
        g.add((geom_uri, RDF.type, GEO["Geometry"]))
        g.add((geom_uri, GEO["asWKT"], Literal(wkt, datatype=GEO["wktLiteral"])))
        g.add((uri, GEO["hasGeometry"], geom_uri))


def _ajouter_communes(g):
    for cid, nom, code, gn_id, wkt in COMMUNES_DATA:
        uri = COMMUNE[cid]
        g.add((uri, RDF.type,              CADASTRE["Commune"]))
        g.add((uri, CADASTRE["nomCommune"],  _lit(nom)))
        g.add((uri, CADASTRE["codeCommune"], _lit(code)))
        # Rattachement à la province
        prov_id, prov_nom = COMMUNE_TO_PROVINCE.get(cid, ("", ""))
        if prov_id:
            g.add((uri, CADASTRE["estSitueDans"], COMMUNE[prov_id]))
        geom_uri = COMMUNE[f"{cid}_geom"]
        g.add((geom_uri, RDF.type,       GEO["Geometry"]))
        g.add((geom_uri, GEO["asWKT"],   Literal(wkt, datatype=GEO["wktLiteral"])))
        g.add((uri, GEO["hasGeometry"],  geom_uri))
        gn_uri = GEONAMES[f"{gn_id}/"]
        g.add((uri, CADASTRE["lieuGeoNames"], gn_uri))
        g.add((gn_uri, RDF.type, GN["Feature"]))


def _ajouter_proprietaires(g):
    for pid, ptype, nom, cin, tel, adr, ddn in PROPRIETAIRES_DATA:
        uri = PROPRIO[pid]
        g.add((uri, RDF.type,  CADASTRE[ptype]))
        g.add((uri, RDF.type,  PROV["Agent"]))
        g.add((uri, CADASTRE["nomProprietaire"],       _lit(nom)))
        g.add((uri, CADASTRE["cinProprietaire"],       _lit(cin)))
        g.add((uri, CADASTRE["telephoneProprietaire"], _lit(tel)))
        g.add((uri, CADASTRE["adresseProprietaire"],   _lit(adr)))
        if ddn:
            g.add((uri, CADASTRE["dateNaissanceProprietaire"],
                   _lit(ddn, XSD.date)))


def _ajouter_actes(g):
    for aid, numero, dt, notaire in ACTES_DATA:
        uri = ACTE[aid]
        g.add((uri, RDF.type,              CADASTRE["ActeNotarie"]))
        g.add((uri, RDF.type,              PROV["Entity"]))
        g.add((uri, CADASTRE["numeroActe"], _lit(numero)))
        g.add((uri, CADASTRE["dateActe"],   _lit(dt, XSD.date)))
        g.add((uri, CADASTRE["notaire"],    _lit(notaire)))


def _ajouter_parcelles(g):
    for pid, numero, usage, sup, com_id, wkt in PARCELLES_DATA:
        uri = PARCELLE[pid]
        g.add((uri, RDF.type,  CADASTRE["Parcelle"]))
        g.add((uri, RDF.type,  GEO["Feature"]))
        g.add((uri, RDF.type,  PROV["Entity"]))
        g.add((uri, CADASTRE["numeroParcelle"], _lit(numero)))
        g.add((uri, CADASTRE["usageParcelle"],  _lit(usage)))
        g.add((uri, CADASTRE["superficie"],
               _lit(str(sup), XSD.decimal)))
        g.add((uri, CADASTRE["estSitueDans"],   COMMUNE[com_id]))
        geom_uri = PARCELLE[f"{pid}_geom"]
        g.add((geom_uri, RDF.type,     GEO["Geometry"]))
        g.add((geom_uri, RDF.type,     SF["Polygon"]))
        g.add((geom_uri, GEO["asWKT"], Literal(wkt, datatype=GEO["wktLiteral"])))
        g.add((uri, GEO["hasGeometry"], geom_uri))
        ver_uri = PARCELLE[f"{pid}_v0"]
        g.add((ver_uri, RDF.type,  CADASTRE["VersionParcelle"]))
        g.add((ver_uri, PROV["wasDerivedFrom"], uri))
        annee = numero.split("-")[-1]
        g.add((ver_uri, PROV["generatedAtTime"],
               _lit(f"{annee}-01-01", XSD.date)))


def _ajouter_titres(g):
    for tid, numero, dt, valeur, parc_id, prop_id in TITRES_DATA:
        uri = TITRE[tid]
        g.add((uri, RDF.type,  CADASTRE["TitreFoncier"]))
        g.add((uri, CADASTRE["numeroTitre"],         _lit(numero)))
        g.add((uri, CADASTRE["dateEnregistrement"],  _lit(dt, XSD.date)))
        g.add((uri, CADASTRE["valeurEstimee"],
               _lit(str(valeur), XSD.decimal)))
        g.add((PARCELLE[parc_id], CADASTRE["aPourTitre"], uri))
        g.add((uri, CADASTRE["aPourProprietaire"], PROPRIO[prop_id]))


def _ajouter_droits(g):
    for did, ttype, ddeb, dfin, titre_id, acte_id in DROITS_DATA:
        uri = CADASTRE[f"Droit_{did}"]
        g.add((uri, RDF.type,  CADASTRE["Droit"]))
        g.add((uri, CADASTRE["typeDroit"],      _lit(ttype)))
        g.add((uri, CADASTRE["dateDebutDroit"], _lit(ddeb, XSD.date)))
        if dfin:
            g.add((uri, CADASTRE["dateFinDroit"], _lit(dfin, XSD.date)))
        g.add((TITRE[titre_id], CADASTRE["aPourDroit"], uri))
        g.add((uri, CADASTRE["justifiePar"], ACTE[acte_id]))


def _ajouter_mutations(g):
    for mid, ttype, dt, prix, titre_id, vendeur_id, acheteur_id, suspect in MUTATIONS_DATA:
        uri = ACTIVITE[mid]
        g.add((uri, RDF.type,  CADASTRE["MutationFonciere"]))
        g.add((uri, RDF.type,  PROV["Activity"]))
        g.add((uri, CADASTRE["typeMutation"],  _lit(ttype)))
        g.add((uri, CADASTRE["dateMutation"],  _lit(dt, XSD.date)))
        g.add((uri, CADASTRE["prixMutation"],  _lit(str(prix), XSD.decimal)))
        g.add((uri, CADASTRE["aMutation"],     TITRE[titre_id]))
        g.add((uri, CADASTRE["vendeurMutation"],  PROPRIO[vendeur_id]))
        g.add((uri, CADASTRE["acheteurMutation"], PROPRIO[acheteur_id]))
        g.add((uri, PROV["startedAtTime"],     _lit(dt, XSD.date)))
        g.add((uri, PROV["wasAssociatedWith"], PROPRIO[acheteur_id]))
        g.add((TITRE[titre_id], PROV["wasGeneratedBy"], uri))
        g.add((PROPRIO[acheteur_id], PROV["wasAttributedTo"], uri))
        score = Literal("0.9" if suspect else "0.0", datatype=XSD.decimal)
        g.add((uri, CADASTRE["scoreAnomalie"], score))
        g.add((TITRE[titre_id], CADASTRE["aMutation"], uri))
