#!/usr/bin/env python
"""
Test script for PDF, Excel, and GIS export functionality
Verifies that all export formats work correctly
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from app import app
from gestion_immobiliere.exports import PDFExporter, ExcelExporter, GISExporter


def test_exports():
    """Test all export formats"""
    
    print("=" * 80)
    print("🗂️  TESTING EXPORT FUNCTIONALITY")
    print("=" * 80)
    
    # Test data
    sample_parcelle = {
        'id': 'parc_001',
        'numero': 'P-2024-001',
        'usage': 'Résidentiel',
        'superficie': 1500,
        'nomCommune': 'Bujumbura',
        'numTitre': 'TF-2024-001',
        'nomProprio': 'Jean Nkurunziza',
        'cin': 'BDI-123456789-X',
        'dateAcquisition': '15/01/2024',
        'dateEnreg': '20/01/2024',
        'valeur_fcfa': 50000000,
        'wkt': 'POLYGON((29.9 -3.4, 29.91 -3.4, 29.91 -3.41, 29.9 -3.41, 29.9 -3.4))'
    }
    
    sample_parcelles = [
        sample_parcelle,
        {
            'id': 'parc_002',
            'numero': 'P-2024-002',
            'usage': 'Agricole',
            'superficie': 5000,
            'nomCommune': 'Gitega',
            'numTitre': 'TF-2024-002',
            'nomProprio': 'Marie Habimana',
            'cin': 'BDI-987654321-Y',
            'dateAcquisition': '10/02/2024',
            'dateEnreg': '15/02/2024',
            'valeur_fcfa': 75000000,
            'wkt': 'POLYGON((30.0 -3.5, 30.1 -3.5, 30.1 -3.6, 30.0 -3.6, 30.0 -3.5))'
        }
    ]
    
    sample_titres = [
        {
            'id': 'titre_001',
            'numTitre': 'TF-2024-001',
            'nomProprio': 'Jean Nkurunziza',
            'cin': 'BDI-123456789-X',
            'dateEnreg': '20/01/2024',
            'valeur_fcfa': 50000000,
            'statut': 'ACTIF',
            'parcelles': ['P-2024-001']
        }
    ]
    
    sample_proprietaires = [
        {
            'id': 'proprio_001',
            'nom': 'Jean Nkurunziza',
            'cin': 'BDI-123456789-X',
            'nationalite': 'Burundaise',
            'telephone': '+257 61 234 567',
            'email': 'jean@example.com',
            'nb_titres': 1,
            'nb_parcelles': 1,
            'valeur_totale': 50000000,
            'date_creation': '15/01/2024'
        }
    ]
    
    # Create exporters
    pdf_exporter = PDFExporter()
    excel_exporter = ExcelExporter()
    gis_exporter = GISExporter()
    
    # Create output directory
    output_dir = Path("rapports/exports_test")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n1️⃣  TESTING PDF EXPORTS")
    print("-" * 80)
    
    try:
        # Test single parcelle certificate
        pdf_bytes = pdf_exporter.generer_certificat_parcelle(
            sample_parcelle,
            output_path=output_dir / "certificat_parcelle.pdf"
        )
        print(f"✅ PDF Certificate: {len(pdf_bytes)} bytes")
        
        # Test comprehensive report
        pdf_bytes = pdf_exporter.generer_rapport_complet(
            sample_parcelles,
            output_path=output_dir / "rapport_complet.pdf"
        )
        print(f"✅ PDF Report: {len(pdf_bytes)} bytes")
    except Exception as e:
        print(f"❌ PDF Export Error: {e}")
    
    print("\n2️⃣  TESTING EXCEL EXPORTS")
    print("-" * 80)
    
    try:
        # Test parcelles export
        excel_bytes = excel_exporter.exporter_parcelles(
            sample_parcelles,
            output_path=output_dir / "parcelles.xlsx"
        )
        print(f"✅ Excel Parcelles: {len(excel_bytes)} bytes")
        
        # Test titres export
        excel_bytes = excel_exporter.exporter_titres(
            sample_titres,
            output_path=output_dir / "titres.xlsx"
        )
        print(f"✅ Excel Titres: {len(excel_bytes)} bytes")
        
        # Test proprietaires export
        excel_bytes = excel_exporter.exporter_proprietaires(
            sample_proprietaires,
            output_path=output_dir / "proprietaires.xlsx"
        )
        print(f"✅ Excel Propriétaires: {len(excel_bytes)} bytes")
        
        # Test complete export
        excel_bytes = excel_exporter.exporter_complet(
            sample_parcelles,
            sample_titres,
            sample_proprietaires,
            output_path=output_dir / "complet.xlsx"
        )
        print(f"✅ Excel Complete: {len(excel_bytes)} bytes")
    except Exception as e:
        print(f"❌ Excel Export Error: {e}")
    
    print("\n3️⃣  TESTING GIS EXPORTS")
    print("-" * 80)
    
    try:
        # Test GeoJSON parcelles
        geojson_str = gis_exporter.exporter_geojson_parcelles(
            sample_parcelles,
            output_path=output_dir / "parcelles.geojson"
        )
        print(f"✅ GeoJSON Parcelles: {len(geojson_str)} bytes")
        
        # Test GeoJSON titres
        geojson_str = gis_exporter.exporter_geojson_titres(
            sample_titres,
            output_path=output_dir / "titres.geojson"
        )
        print(f"✅ GeoJSON Titres: {len(geojson_str)} bytes")
        
        # Test KML
        kml_str = gis_exporter.exporter_kml_parcelles(
            sample_parcelles,
            output_path=output_dir / "parcelles.kml"
        )
        print(f"✅ KML Parcelles: {len(kml_str)} bytes")
        
        # Test Shapefile
        shapefile_bytes = gis_exporter.exporter_shapefile_parcelles(
            sample_parcelles,
            output_path=output_dir / "parcelles_shapefile.zip"
        )
        if shapefile_bytes:
            print(f"✅ Shapefile Parcelles: {len(shapefile_bytes)} bytes")
        else:
            print("⚠️  Shapefile: geopandas not available (optional)")
    except Exception as e:
        print(f"❌ GIS Export Error: {e}")
    
    print("\n4️⃣  TESTING FLASK ROUTES")
    print("-" * 80)
    
    with app.test_client() as client:
        try:
            # Test export formats endpoint
            response = client.get('/api/export/formats')
            if response.status_code == 200:
                formats = response.get_json()
                print(f"✅ /api/export/formats: {len(formats)} format categories")
                for fmt, details in formats.items():
                    print(f"   • {fmt.upper()}: {len(details)} endpoints")
            else:
                print(f"❌ /api/export/formats: {response.status_code}")
            
            # Note: We can't test actual data exports without data in the graph
            print("\n📝 Note: Actual Flask route exports require populated RDF graph")
            print("   Run with data to test: /api/export/pdf/parcelles/all, etc.")
            
        except Exception as e:
            print(f"❌ Flask Route Error: {e}")
    
    print("\n5️⃣  FILE VERIFICATION")
    print("-" * 80)
    
    files_created = list(output_dir.glob("*"))
    print(f"✅ Files created: {len(files_created)}")
    
    total_size = sum(f.stat().st_size for f in files_created)
    print(f"✅ Total size: {total_size:,} bytes")
    
    for f in sorted(files_created):
        size = f.stat().st_size
        print(f"   • {f.name}: {size:,} bytes")
    
    print("\n" + "=" * 80)
    print("✅ EXPORT TESTS COMPLETE!")
    print("=" * 80)
    
    print("\n📋 EXPORT ENDPOINTS SUMMARY")
    print("-" * 80)
    print("""
PDF EXPORTS:
  GET /api/export/pdf/parcelle/<id>         → Single parcel certificate
  GET /api/export/pdf/parcelles/all         → Complete report

EXCEL EXPORTS:
  GET /api/export/excel/parcelles           → All parcels (multi-sheet)
  GET /api/export/excel/titres              → All titles
  GET /api/export/excel/proprietaires       → All owners

GIS EXPORTS:
  GET /api/export/gis/geojson/parcelles     → GeoJSON format
  GET /api/export/gis/shapefile/parcelles   → Zipped Shapefile
  GET /api/export/gis/kml/parcelles         → Google Earth KML

INFO ENDPOINT:
  GET /api/export/formats                   → List all formats
    """)
    
    print("💾 Output directory:", output_dir.absolute())
    print("🌐 Test with app:", "python app.py")
    print("🔍 Then visit: http://127.0.0.1:5000/api/export/formats")
    print("=" * 80)


if __name__ == "__main__":
    test_exports()
