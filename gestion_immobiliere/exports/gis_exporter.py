"""
GIS Export Module for SIG Cadastral Burundi
Generates Shapefile and GeoJSON exports for geospatial analysis
"""

from io import BytesIO
from pathlib import Path
from typing import Optional, List, Dict, Any
import json
import zipfile
from datetime import datetime

try:
    import geopandas as gpd
    import shapely.wkt
    from shapely.geometry import shape, mapping
    HAS_GEOPANDAS = True
except ImportError:
    HAS_GEOPANDAS = False


class GISExporter:
    """Generate GIS exports (Shapefile, GeoJSON) for cadastral data"""
    
    def __init__(self, graphe=None):
        """Initialize GIS exporter with optional graphe instance"""
        self.graphe = graphe
        
        if not HAS_GEOPANDAS:
            print("[GIS] Warning: geopandas not installed. Some features may be limited.")
    
    def exporter_geojson_parcelles(
        self,
        parcelles: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> str:
        """
        Export parcels as GeoJSON
        
        Args:
            parcelles: List of parcel dictionaries with 'wkt' geometry
            output_path: Optional file path to save GeoJSON
        
        Returns:
            GeoJSON string
        """
        features = []
        
        for parcel in parcelles:
            try:
                # Parse WKT geometry if available
                wkt = parcel.get('wkt')
                geometry = None
                
                if wkt:
                    try:
                        geometry = shapely.wkt.loads(wkt)
                        geometry = mapping(geometry)
                    except:
                        geometry = None
                
                # Create GeoJSON feature
                feature = {
                    "type": "Feature",
                    "geometry": geometry or {"type": "Point", "coordinates": [0, 0]},
                    "properties": {
                        "id": parcel.get('id', 'N/A'),
                        "numero": parcel.get('numero', 'N/A'),
                        "usage": parcel.get('usage', 'N/A'),
                        "superficie": parcel.get('superficie', 0),
                        "commune": parcel.get('nomCommune', 'N/A'),
                        "titre": parcel.get('numTitre', 'N/A'),
                        "proprietaire": parcel.get('nomProprio', 'N/A'),
                        "valeur_fcba": parcel.get('valeur_fcfa', 0),
                        "date_acquisition": parcel.get('dateAcquisition', ''),
                    }
                }
                features.append(feature)
            
            except Exception as e:
                print(f"[GIS] Warning: Could not process parcel {parcel.get('id')}: {e}")
                continue
        
        # Create FeatureCollection
        geojson_data = {
            "type": "FeatureCollection",
            "name": "Parcelles Cadastrales Burundi",
            "crs": {
                "type": "name",
                "properties": {
                    "name": "EPSG:4326"
                }
            },
            "features": features,
            "metadata": {
                "generated": datetime.now().isoformat(),
                "total_features": len(features),
                "source": "SIG Cadastral Burundi v1.1",
                "crs": "WGS84 (EPSG:4326)"
            }
        }
        
        geojson_str = json.dumps(geojson_data, ensure_ascii=False, indent=2)
        
        # Save to file if path provided
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(geojson_str)
            print(f"[GIS] GeoJSON parcelles exporté → {output_path}")
        
        return geojson_str
    
    def exporter_shapefile_parcelles(
        self,
        parcelles: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> Optional[bytes]:
        """
        Export parcels as Shapefile (zipped)
        
        Args:
            parcelles: List of parcel dictionaries with geometry
            output_path: Optional file path to save zipped Shapefile
        
        Returns:
            Zipped Shapefile bytes or None if geopandas unavailable
        """
        if not HAS_GEOPANDAS:
            print("[GIS] Error: geopandas required for Shapefile export")
            return None
        
        try:
            # Prepare data for GeoDataFrame
            geometry_list = []
            properties = {
                'id': [],
                'numero': [],
                'usage': [],
                'superficie': [],
                'commune': [],
                'titre': [],
                'proprietaire': [],
                'valeur_fcba': [],
                'date_acqt': []
            }
            
            for parcel in parcelles:
                try:
                    wkt = parcel.get('wkt')
                    if wkt:
                        geom = shapely.wkt.loads(wkt)
                    else:
                        # Create point geometry as fallback
                        from shapely.geometry import Point
                        geom = Point(0, 0)
                    
                    geometry_list.append(geom)
                    
                    # Add properties
                    properties['id'].append(parcel.get('id', 'N/A'))
                    properties['numero'].append(parcel.get('numero', 'N/A'))
                    properties['usage'].append(parcel.get('usage', 'N/A'))
                    properties['superficie'].append(int(parcel.get('superficie', 0)))
                    properties['commune'].append(parcel.get('nomCommune', 'N/A'))
                    properties['titre'].append(parcel.get('numTitre', 'N/A'))
                    properties['proprietaire'].append(parcel.get('nomProprio', 'N/A'))
                    properties['valeur_fcba'].append(int(parcel.get('valeur_fcfa', 0)))
                    properties['date_acqt'].append(parcel.get('dateAcquisition', ''))
                
                except Exception as e:
                    print(f"[GIS] Warning: Could not process parcel {parcel.get('id')}: {e}")
                    continue
            
            # Create GeoDataFrame
            gdf = gpd.GeoDataFrame(properties, geometry=geometry_list, crs="EPSG:4326")
            
            # Save to temporary location
            temp_dir = Path("/tmp") if Path("/tmp").exists() else Path.cwd() / "temp_gis"
            temp_dir.mkdir(exist_ok=True)
            
            shapefile_base = temp_dir / "parcelles_cadastrales"
            gdf.to_file(str(shapefile_base), driver='ESRI Shapefile', encoding='utf-8')
            
            # Create zip with all Shapefile components
            zip_buffer = BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
                for ext in ['.shp', '.shx', '.dbf', '.prj', '.cpg']:
                    file_path = Path(str(shapefile_base) + ext)
                    if file_path.exists():
                        zf.write(file_path, file_path.name)
                
                # Add metadata
                metadata = {
                    "name": "parcelles_cadastrales",
                    "description": "Parcelles cadastrales du Burundi",
                    "crs": "EPSG:4326",
                    "count": len(gdf),
                    "generated": datetime.now().isoformat(),
                    "source": "SIG Cadastral Burundi v1.1"
                }
                zf.writestr("metadata.json", json.dumps(metadata, indent=2))
            
            # Clean up temp files
            for ext in ['.shp', '.shx', '.dbf', '.prj', '.cpg']:
                file_path = Path(str(shapefile_base) + ext)
                if file_path.exists():
                    file_path.unlink()
            
            shapefile_bytes = zip_buffer.getvalue()
            zip_buffer.close()
            
            # Save to file if path provided
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'wb') as f:
                    f.write(shapefile_bytes)
                print(f"[GIS] Shapefile parcelles exporté → {output_path}")
            
            return shapefile_bytes
        
        except Exception as e:
            print(f"[GIS] Error generating Shapefile: {e}")
            return None
    
    def exporter_geojson_titres(
        self,
        titres: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> str:
        """
        Export land titles as GeoJSON
        
        Args:
            titres: List of title dictionaries
            output_path: Optional file path to save GeoJSON
        
        Returns:
            GeoJSON string
        """
        features = []
        
        for titre in titres:
            feature = {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [0, 0]},  # Titles don't have direct geometry
                "properties": {
                    "id": titre.get('id', 'N/A'),
                    "numero_titre": titre.get('numTitre', 'N/A'),
                    "proprietaire": titre.get('nomProprio', 'N/A'),
                    "cin": titre.get('cin', 'N/A'),
                    "valeur_fcba": titre.get('valeur_fcfa', 0),
                    "date_enregistrement": titre.get('dateEnreg', ''),
                    "statut": titre.get('statut', 'ACTIF'),
                    "nb_parcelles": len(titre.get('parcelles', []))
                }
            }
            features.append(feature)
        
        geojson_data = {
            "type": "FeatureCollection",
            "name": "Titres Fonciers Burundi",
            "crs": {
                "type": "name",
                "properties": {
                    "name": "EPSG:4326"
                }
            },
            "features": features,
            "metadata": {
                "generated": datetime.now().isoformat(),
                "total_features": len(features),
                "source": "SIG Cadastral Burundi v1.1"
            }
        }
        
        geojson_str = json.dumps(geojson_data, ensure_ascii=False, indent=2)
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(geojson_str)
            print(f"[GIS] GeoJSON titres exporté → {output_path}")
        
        return geojson_str
    
    def exporter_geojson_communes(
        self,
        communes: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> str:
        """
        Export communes as GeoJSON
        
        Args:
            communes: List of commune dictionaries with geometry
            output_path: Optional file path to save GeoJSON
        
        Returns:
            GeoJSON string
        """
        features = []
        
        for commune in communes:
            try:
                wkt = commune.get('wkt')
                geometry = None
                
                if wkt:
                    try:
                        geometry = shapely.wkt.loads(wkt)
                        geometry = mapping(geometry)
                    except:
                        geometry = None
                
                feature = {
                    "type": "Feature",
                    "geometry": geometry or {"type": "Point", "coordinates": [0, 0]},
                    "properties": {
                        "id": commune.get('id', 'N/A'),
                        "nom": commune.get('nom', 'N/A'),
                        "province": commune.get('province', 'N/A'),
                        "nb_parcelles": commune.get('nb_parcelles', 0),
                        "superficie_totale": commune.get('superficie_totale', 0),
                        "population": commune.get('population', 0),
                    }
                }
                features.append(feature)
            
            except Exception as e:
                print(f"[GIS] Warning: Could not process commune {commune.get('id')}: {e}")
                continue
        
        geojson_data = {
            "type": "FeatureCollection",
            "name": "Communes du Burundi",
            "crs": {
                "type": "name",
                "properties": {
                    "name": "EPSG:4326"
                }
            },
            "features": features,
            "metadata": {
                "generated": datetime.now().isoformat(),
                "total_features": len(features),
                "source": "SIG Cadastral Burundi v1.1",
                "crs": "WGS84 (EPSG:4326)"
            }
        }
        
        geojson_str = json.dumps(geojson_data, ensure_ascii=False, indent=2)
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(geojson_str)
            print(f"[GIS] GeoJSON communes exporté → {output_path}")
        
        return geojson_str
    
    def exporter_kml_parcelles(
        self,
        parcelles: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> str:
        """
        Export parcels as KML (for Google Earth)
        
        Args:
            parcelles: List of parcel dictionaries
            output_path: Optional file path to save KML
        
        Returns:
            KML string
        """
        kml_header = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Parcelles Cadastrales Burundi</name>
    <description>Données cadastrales du Burundi - SIG Cadastral v1.1</description>
    <Style id="styleYellow">
      <IconStyle>
        <color>ffff00ff</color>
        <scale>1.0</scale>
      </IconStyle>
      <LineStyle>
        <color>ff00ff00</color>
        <width>2</width>
      </LineStyle>
      <PolyStyle>
        <color>7fff0000</color>
      </PolyStyle>
    </Style>
"""
        
        kml_placemarks = ""
        for parcel in parcelles:
            try:
                # Create Placemark for each parcel
                placemark = f"""    <Placemark>
      <name>{parcel.get('numero', 'N/A')}</name>
      <description>
        <![CDATA[
          <b>Numéro Parcelle:</b> {parcel.get('numero', 'N/A')}<br/>
          <b>Usage:</b> {parcel.get('usage', 'N/A')}<br/>
          <b>Superficie:</b> {parcel.get('superficie', 0)} m²<br/>
          <b>Commune:</b> {parcel.get('nomCommune', 'N/A')}<br/>
          <b>Propriétaire:</b> {parcel.get('nomProprio', 'N/A')}<br/>
          <b>Titre Foncier:</b> {parcel.get('numTitre', 'N/A')}<br/>
          <b>Valeur:</b> {parcel.get('valeur_fcfa', 0):,.0f} FBu
        ]]>
      </description>
      <styleUrl>#styleYellow</styleUrl>
      <Point>
        <coordinates>29.9,-3.4,0</coordinates>
      </Point>
    </Placemark>
"""
                kml_placemarks += placemark
            except:
                continue
        
        kml_footer = """  </Document>
</kml>"""
        
        kml_str = kml_header + kml_placemarks + kml_footer
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(kml_str)
            print(f"[GIS] KML parcelles exporté → {output_path}")
        
        return kml_str
