"""
Export routes for PDF, Excel, and GIS formats
Endpoints for downloading cadastral data in various formats
"""

from flask import Blueprint, request, send_file, jsonify, flash, redirect, url_for
from flask_login import login_required
from pathlib import Path
from datetime import datetime
import io

from web.graphe_singleton import get_graphe
from gestion_immobiliere.sparql.requetes import MoteurSPARQL
from gestion_immobiliere.sparql.queries import PREFIXES
from gestion_immobiliere.exports.pdf_exporter import PDFExporter
from gestion_immobiliere.exports.excel_exporter import ExcelExporter
from gestion_immobiliere.exports.gis_exporter import GISExporter
from gestion_immobiliere.auth import admin_required


# Create blueprint
export_bp = Blueprint('export', __name__, url_prefix='/api/export')

# Initialize exporters
pdf_exporter = PDFExporter()
excel_exporter = ExcelExporter()
gis_exporter = GISExporter()


# ════════════════════════════════════════════════════════════════════════════
# PDF EXPORTS
# ════════════════════════════════════════════════════════════════════════════

@export_bp.route('/pdf/parcelle/<parcel_id>', methods=['GET'])
@admin_required
def export_pdf_parcelle(parcel_id):
    """Export single parcel as PDF certificate"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        # Get parcel data
        query = PREFIXES + f"""
            SELECT ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
                   ?proprietaire ?nomProprio ?cin ?dateEnreg ?valeur
            WHERE {{
                parcelle:{parcel_id} cadastre:numeroParcelle ?numero ;
                                    cadastre:usageParcelle  ?usage ;
                                    cadastre:superficie     ?superficie ;
                                    cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {{
                    ?titre cadastre:aPourParcelle ?p ;
                           cadastre:numeroTitre ?numTitre ;
                           cadastre:dateEnregistrement ?dateEnreg ;
                           cadastre:valeurEstimee ?valeur .
                    ?titre cadastre:aPourProprietaire ?proprietaire .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio ;
                                   cadastre:numeroCIN ?cin .
                }}
            }}
        """
        
        results = moteur.executer_brut(query)
        if not results:
            return jsonify({"error": "Parcel not found"}), 404
        
        parcel_data = results[0]
        parcel_data['id'] = parcel_id
        
        # Generate PDF
        pdf_bytes = pdf_exporter.generer_certificat_parcelle(parcel_data)
        
        # Return as file
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"certificat_parcelle_{parcel_data.get('numero', parcel_id)}_{datetime.now().strftime('%Y%m%d')}.pdf"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@export_bp.route('/pdf/parcelles/all', methods=['GET'])
@admin_required
def export_pdf_all_parcelles():
    """Export all parcels as PDF report"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        # Get all parcels
        query = PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
                   ?proprietaire ?nomProprio
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:usageParcelle  ?usage ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {
                    ?p   cadastre:aPourTitre  ?titre .
                    ?titre cadastre:numeroTitre ?numTitre ;
                           cadastre:aPourProprietaire ?proprietaire .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio .
                }
            } ORDER BY ?commune ?numero
        """
        
        parcelles = moteur.executer_brut(query)
        
        # Generate comprehensive report
        pdf_bytes = pdf_exporter.generer_rapport_complet(parcelles)
        
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"rapport_cadastral_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
# EXCEL EXPORTS
# ════════════════════════════════════════════════════════════════════════════

@export_bp.route('/excel/parcelles', methods=['GET'])
@admin_required
def export_excel_parcelles():
    """Export all parcels as Excel"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        query = PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
                   ?proprietaire ?nomProprio ?dateEnreg ?valeur
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:usageParcelle  ?usage ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {
                    ?p   cadastre:aPourTitre  ?titre .
                    ?titre cadastre:numeroTitre ?numTitre ;
                           cadastre:dateEnregistrement ?dateEnreg ;
                           cadastre:valeurEstimee ?valeur ;
                           cadastre:aPourProprietaire ?proprietaire .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio .
                }
            } ORDER BY ?commune ?numero
        """
        
        parcelles = moteur.executer_brut(query)
        
        # Add computed fields
        for p in parcelles:
            p['id'] = p.get('p', '').rsplit('/', 1)[-1] if p.get('p') else 'N/A'
            p['dateAcquisition'] = p.get('dateEnreg', '')
            p['valeur_fcfa'] = p.get('valeur', 0)
        
        excel_bytes = excel_exporter.exporter_parcelles(parcelles)
        
        return send_file(
            io.BytesIO(excel_bytes),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"parcelles_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@export_bp.route('/excel/titres', methods=['GET'])
@admin_required
def export_excel_titres():
    """Export all land titles as Excel"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        query = PREFIXES + """
            SELECT ?t ?numTitre ?dateEnreg ?valeur ?proprio ?nomProprio ?cin
                   (GROUP_CONCAT(DISTINCT ?numParc; separator=", ") as ?parcelles)
            WHERE {
                ?t rdf:type                  cadastre:TitreFoncier ;
                   cadastre:numeroTitre       ?numTitre ;
                   cadastre:dateEnregistrement ?dateEnreg ;
                   cadastre:valeurEstimee      ?valeur ;
                   cadastre:aPourProprietaire  ?proprio .
                ?proprio cadastre:nomProprietaire ?nomProprio ;
                         cadastre:numeroCIN ?cin .
                OPTIONAL {
                    ?parcelle cadastre:aPourTitre    ?t ;
                              cadastre:numeroParcelle ?numParc .
                }
            }
            GROUP BY ?t ?numTitre ?dateEnreg ?valeur ?proprio ?nomProprio ?cin
            ORDER BY ?numTitre
        """
        
        titres = moteur.executer_brut(query)
        
        # Add computed fields
        for t in titres:
            t['id'] = t.get('t', '').rsplit('/', 1)[-1] if t.get('t') else 'N/A'
            t['statut'] = 'ACTIF'
            t['valeur_fcfa'] = t.get('valeur', 0)
            t['parcelles'] = t.get('parcelles', '').split(', ') if t.get('parcelles') else []
        
        excel_bytes = excel_exporter.exporter_titres(titres)
        
        return send_file(
            io.BytesIO(excel_bytes),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"titres_fonciers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@export_bp.route('/excel/proprietaires', methods=['GET'])
@admin_required
def export_excel_proprietaires():
    """Export all property owners as Excel"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        query = PREFIXES + """
            SELECT ?proprio ?nom ?cin ?telephone ?email
                   (COUNT(DISTINCT ?titre) as ?nb_titres)
                   (COUNT(DISTINCT ?parcelle) as ?nb_parcelles)
                   (SUM(?valeur) as ?valeur_totale)
            WHERE {
                ?proprio rdf:type cadastre:Proprietaire ;
                         cadastre:nomProprietaire ?nom ;
                         cadastre:numeroCIN ?cin .
                OPTIONAL { ?proprio cadastre:telephone ?telephone . }
                OPTIONAL { ?proprio cadastre:email ?email . }
                OPTIONAL {
                    ?titre cadastre:aPourProprietaire ?proprio ;
                           cadastre:valeurEstimee ?valeur .
                    OPTIONAL {
                        ?parcelle cadastre:aPourTitre ?titre .
                    }
                }
            }
            GROUP BY ?proprio ?nom ?cin ?telephone ?email
            ORDER BY ?nom
        """
        
        proprietaires = moteur.executer_brut(query)
        
        # Add computed fields
        for p in proprietaires:
            p['id'] = p.get('proprio', '').rsplit('/', 1)[-1] if p.get('proprio') else 'N/A'
            p['nom'] = p.get('nom', 'N/A')
            p['cin'] = p.get('cin', 'N/A')
            p['nationalite'] = 'Burundaise'
            p['telephone'] = p.get('telephone', '')
            p['email'] = p.get('email', '')
            p['nb_titres'] = p.get('nb_titres', 0)
            p['nb_parcelles'] = p.get('nb_parcelles', 0)
            p['valeur_totale'] = p.get('valeur_totale', 0)
        
        excel_bytes = excel_exporter.exporter_proprietaires(proprietaires)
        
        return send_file(
            io.BytesIO(excel_bytes),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"proprietaires_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
# GIS EXPORTS
# ════════════════════════════════════════════════════════════════════════════

@export_bp.route('/gis/geojson/parcelles', methods=['GET'])
@admin_required
def export_gis_geojson_parcelles():
    """Export parcels as GeoJSON"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        query = PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
                   ?proprietaire ?nomProprio ?wkt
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
                           cadastre:aPourProprietaire ?proprietaire .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio .
                }
            } ORDER BY ?commune ?numero
        """
        
        parcelles = moteur.executer_brut(query)
        
        # Add computed fields
        for p in parcelles:
            p['id'] = p.get('p', '').rsplit('/', 1)[-1] if p.get('p') else 'N/A'
        
        geojson_str = gis_exporter.exporter_geojson_parcelles(parcelles)
        
        return send_file(
            io.BytesIO(geojson_str.encode('utf-8')),
            mimetype='application/geo+json',
            as_attachment=True,
            download_name=f"parcelles_{datetime.now().strftime('%Y%m%d_%H%M%S')}.geojson"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@export_bp.route('/gis/shapefile/parcelles', methods=['GET'])
@admin_required
def export_gis_shapefile_parcelles():
    """Export parcels as zipped Shapefile"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        query = PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
                   ?proprietaire ?nomProprio ?wkt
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
                           cadastre:aPourProprietaire ?proprietaire .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio .
                }
            } ORDER BY ?commune ?numero
        """
        
        parcelles = moteur.executer_brut(query)
        
        # Add computed fields
        for p in parcelles:
            p['id'] = p.get('p', '').rsplit('/', 1)[-1] if p.get('p') else 'N/A'
        
        shapefile_bytes = gis_exporter.exporter_shapefile_parcelles(parcelles)
        
        if not shapefile_bytes:
            return jsonify({"error": "Failed to generate Shapefile"}), 500
        
        return send_file(
            io.BytesIO(shapefile_bytes),
            mimetype='application/zip',
            as_attachment=True,
            download_name=f"parcelles_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@export_bp.route('/gis/kml/parcelles', methods=['GET'])
@admin_required
def export_gis_kml_parcelles():
    """Export parcels as KML for Google Earth"""
    try:
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        query = PREFIXES + """
            SELECT ?p ?numero ?usage ?superficie ?commune ?nomCommune ?titre ?numTitre
                   ?proprietaire ?nomProprio ?valeur
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:usageParcelle  ?usage ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {
                    ?p   cadastre:aPourTitre  ?titre .
                    ?titre cadastre:numeroTitre ?numTitre ;
                           cadastre:valeurEstimee ?valeur ;
                           cadastre:aPourProprietaire ?proprietaire .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio .
                }
            } ORDER BY ?commune ?numero
        """
        
        parcelles = moteur.executer_brut(query)
        
        # Add computed fields
        for p in parcelles:
            p['id'] = p.get('p', '').rsplit('/', 1)[-1] if p.get('p') else 'N/A'
            p['valeur_fcfa'] = p.get('valeur', 0)
        
        kml_str = gis_exporter.exporter_kml_parcelles(parcelles)
        
        return send_file(
            io.BytesIO(kml_str.encode('utf-8')),
            mimetype='application/vnd.google-earth.kml+xml',
            as_attachment=True,
            download_name=f"parcelles_{datetime.now().strftime('%Y%m%d_%H%M%S')}.kml"
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
# EXPORT FORMATS LISTING
# ════════════════════════════════════════════════════════════════════════════

@export_bp.route('/formats', methods=['GET'])
def list_export_formats():
    """List available export formats and endpoints"""
    formats = {
        "pdf": {
            "single_parcel": "/api/export/pdf/parcelle/<parcel_id>",
            "all_parcels": "/api/export/pdf/parcelles/all",
            "description": "Official land certificates and cadastral reports"
        },
        "excel": {
            "parcelles": "/api/export/excel/parcelles",
            "titres": "/api/export/excel/titres",
            "proprietaires": "/api/export/excel/proprietaires",
            "description": "Multi-sheet Excel workbooks with cadastral data"
        },
        "gis": {
            "geojson_parcelles": "/api/export/gis/geojson/parcelles",
            "shapefile_parcelles": "/api/export/gis/shapefile/parcelles",
            "kml_parcelles": "/api/export/gis/kml/parcelles",
            "description": "GIS-compatible formats for spatial analysis"
        }
    }
    return jsonify(formats)


def register_export_routes(app):
    """Register export blueprint"""
    app.register_blueprint(export_bp)
