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
# AUDIT EXPORT (CSV avec traçabilité PROV-O)
# ════════════════════════════════════════════════════════════════════════════

@export_bp.route('/audit/csv', methods=['GET'])
@admin_required
def export_audit_csv():
    """Export complet pour audit: parcelles + titres + mutations + traçabilité PROV-O"""
    try:
        import csv
        from flask_login import current_user
        
        gc = get_graphe()
        moteur = MoteurSPARQL(gc)
        
        # CSV en mémoire
        output = io.StringIO()
        writer = csv.writer(output, delimiter=';', quoting=csv.QUOTE_ALL)
        
        # En-têtes
        headers = [
            "audit_date", "audit_user", "audit_ip",
            "type_entite", "entite_id", "entite_numero",
            "proprietaire_nom", "commune",
            "superficie_m2", "valeur_estimee_fbu",
            "prov_agent", "prov_activity", "prov_start_time",
            "chemin_complet_rdf"
        ]
        writer.writerow(headers)
        
        audit_date = datetime.now().isoformat()
        audit_user = current_user.username if current_user else "system"
        audit_ip = request.remote_addr
        
        # ── Parcelles ───────────────────────────────────────────────────────
        query_parcelles = PREFIXES + """
            SELECT ?p ?numero ?superficie ?commune ?nomCommune ?titre ?numTitre ?valeur
                   ?proprietaire ?nomProprio ?prov_agent ?prov_time
            WHERE {
                ?p rdf:type              cadastre:Parcelle ;
                   cadastre:numeroParcelle ?numero ;
                   cadastre:superficie     ?superficie ;
                   cadastre:estSitueDans   ?commune .
                ?commune cadastre:nomCommune ?nomCommune .
                OPTIONAL {
                    ?p   cadastre:aPourTitre  ?titre .
                    ?titre cadastre:numeroTitre ?numTitre ;
                           cadastre:valeurEstimee ?valeur ;
                           cadastre:aPourProprietaire ?proprietaire ;
                           prov:wasGeneratedBy ?prov_activity ;
                           prov:wasAttributedTo ?prov_agent .
                    ?proprietaire cadastre:nomProprietaire ?nomProprio .
                    ?prov_activity prov:startedAtTime ?prov_time .
                }
            }
        """
        
        parcelles = moteur.executer_brut(query_parcelles)
        for p in parcelles:
            writer.writerow([
                audit_date,
                audit_user,
                audit_ip,
                "Parcelle",
                p.get("p", "").rsplit("/", 1)[-1],
                p.get("numero", ""),
                p.get("nomProprio", "N/A"),
                p.get("nomCommune", ""),
                p.get("superficie", ""),
                p.get("valeur", ""),
                p.get("prov_agent", ""),
                p.get("prov_activity", ""),
                p.get("prov_time", ""),
                str(p.get("p", "")),
            ])
        
        # ── Mutations ────────────────────────────────────────────────────────
        query_mutations = PREFIXES + """
            SELECT ?m ?type ?date ?prix ?titre ?numTitre ?vendeur ?nomVendeur 
                   ?acheteur ?nomAcheteur ?prov_time
            WHERE {
                ?m rdf:type              cadastre:MutationFonciere ;
                   cadastre:typeMutation  ?type ;
                   cadastre:dateMutation  ?date ;
                   cadastre:aMutation     ?titre ;
                   cadastre:vendeurMutation ?vendeur ;
                   cadastre:acheteurMutation ?acheteur ;
                   prov:startedAtTime ?prov_time .
                OPTIONAL { ?m cadastre:prixMutation ?prix . }
                OPTIONAL { ?titre cadastre:numeroTitre ?numTitre . }
                OPTIONAL { ?vendeur cadastre:nomProprietaire ?nomVendeur . }
                OPTIONAL { ?acheteur cadastre:nomProprietaire ?nomAcheteur . }
            }
        """
        
        mutations = moteur.executer_brut(query_mutations)
        for m in mutations:
            writer.writerow([
                audit_date,
                audit_user,
                audit_ip,
                "Mutation",
                m.get("m", "").rsplit("/", 1)[-1],
                f"{m.get('type', '')} - {m.get('date', '')}",
                f"{m.get('nomVendeur', '')} → {m.get('nomAcheteur', '')}",
                "",
                "",
                m.get("prix", ""),
                "Mutation",
                m.get("m", ""),
                m.get("prov_time", ""),
                str(m.get("m", "")),
            ])
        
        # ── Actes notariés ──────────────────────────────────────────────────
        query_actes = PREFIXES + """
            SELECT ?a ?numero ?date ?notaire ?prov_time
            WHERE {
                ?a rdf:type             cadastre:ActeNotarie ;
                   cadastre:numeroActe   ?numero ;
                   cadastre:dateActe     ?date ;
                   cadastre:notaire      ?notaire ;
                   prov:generatedAtTime  ?prov_time .
            }
        """
        
        actes = moteur.executer_brut(query_actes)
        for a in actes:
            writer.writerow([
                audit_date,
                audit_user,
                audit_ip,
                "ActeNotarie",
                a.get("a", "").rsplit("/", 1)[-1],
                a.get("numero", ""),
                a.get("notaire", ""),
                "",
                "",
                "",
                "ActeNotarie",
                a.get("a", ""),
                a.get("prov_time", ""),
                str(a.get("a", "")),
            ])
        
        # Retourner le CSV
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8-sig')),  # UTF-8 BOM pour Excel
            mimetype='text/csv',
            as_attachment=True,
            download_name=f"audit_cadastre_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
    
    except Exception as e:
        return jsonify({"error": str(e), "type": type(e).__name__}), 500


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
