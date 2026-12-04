"""
PDF Export Module for SIG Cadastral Burundi
Generates official land certificates and cadastral reports in PDF format
"""

from io import BytesIO
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, Image
)
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


class PDFExporter:
    """Generate PDF exports for cadastral data"""
    
    # PDF Configuration
    PAGE_WIDTH, PAGE_HEIGHT = A4
    MARGIN = 1.5 * cm
    CONTENT_WIDTH = PAGE_WIDTH - (2 * MARGIN)
    
    # Colors (Burundi flag inspired)
    COLOR_RED = colors.HexColor("#CE1126")      # Burundi red
    COLOR_GREEN = colors.HexColor("#007A5E")    # Burundi green
    COLOR_WHITE = colors.HexColor("#FFFFFF")
    COLOR_LIGHT_GRAY = colors.HexColor("#F0F0F0")
    COLOR_DARK = colors.HexColor("#333333")
    
    def __init__(self, graphe=None):
        """Initialize PDF exporter with optional graphe instance"""
        self.graphe = graphe
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Define custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=self.COLOR_RED,
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=self.COLOR_GREEN,
            spaceAfter=10,
            spaceBefore=8,
            fontName='Helvetica-Bold'
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomNormal',
            parent=self.styles['Normal'],
            fontSize=11,
            leading=14,
            textColor=self.COLOR_DARK
        ))
    
    def generer_certificat_parcelle(
        self,
        parcelle_data: Dict[str, Any],
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Generate official land certificate for a parcel
        
        Args:
            parcelle_data: Dictionary with keys:
                - id, numero, usage, superficie, commune, nomCommune, titre, numTitre,
                - proprietaire, nomProprio, dateAcquisition, valeur_fcfa
            output_path: Optional file path to save PDF
        
        Returns:
            PDF as bytes
        """
        buffer = BytesIO()
        
        # Create PDF document
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            topMargin=self.MARGIN,
            bottomMargin=self.MARGIN,
            leftMargin=self.MARGIN,
            rightMargin=self.MARGIN,
            title="Certificat Foncier"
        )
        
        # Build content
        story = []
        
        # Header with government seal
        story.extend(self._build_header())
        story.append(Spacer(1, 0.5 * cm))
        
        # Certificate title
        story.append(Paragraph(
            "CERTIFICAT DE TITRE FONCIER",
            self.styles['CustomTitle']
        ))
        story.append(Spacer(1, 0.3 * cm))
        
        # Reference info
        ref_data = [
            ["Numéro de Certificat:", f"CTF-{parcelle_data.get('numero', 'N/A')}"],
            ["Date d'Émission:", datetime.now().strftime("%d/%m/%Y")],
            ["Validité:", "Perpétuelle"]
        ]
        ref_table = Table(ref_data, colWidths=[4 * cm, 10 * cm])
        ref_table.setStyle(TableStyle([
            ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 11),
            ('FONT', (1, 0), (1, -1), 'Helvetica', 11),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        story.append(ref_table)
        story.append(Spacer(1, 0.5 * cm))
        
        # Parcelle Information
        story.append(Paragraph("1. INFORMATIONS DE LA PARCELLE", self.styles['CustomHeading']))
        parcel_data = [
            ["Numéro de Parcelle:", parcelle_data.get('numero', 'N/A')],
            ["Usage du Terrain:", parcelle_data.get('usage', 'N/A')],
            ["Superficie:", f"{parcelle_data.get('superficie', 0)} m²"],
            ["Commune:", parcelle_data.get('nomCommune', 'N/A')],
            ["Coordonnées:", "Voir base de données SIG"],
        ]
        parcel_table = Table(parcel_data, colWidths=[4 * cm, 10 * cm])
        parcel_table.setStyle(self._get_table_style())
        story.append(parcel_table)
        story.append(Spacer(1, 0.4 * cm))
        
        # Proprietaire Information
        story.append(Paragraph("2. PROPRIÉTAIRE ENREGISTRÉ", self.styles['CustomHeading']))
        owner_data = [
            ["Nom:", parcelle_data.get('nomProprio', 'N/A')],
            ["Numéro CIN:", parcelle_data.get('cin', 'N/A')],
            ["Nationalité:", "Burundaise"],
            ["Date d'Acquisition:", parcelle_data.get('dateAcquisition', 'N/A')],
        ]
        owner_table = Table(owner_data, colWidths=[4 * cm, 10 * cm])
        owner_table.setStyle(self._get_table_style())
        story.append(owner_table)
        story.append(Spacer(1, 0.4 * cm))
        
        # Title Information
        story.append(Paragraph("3. TITRE FONCIER", self.styles['CustomHeading']))
        title_data = [
            ["Numéro de Titre:", parcelle_data.get('numTitre', 'N/A')],
            ["Date d'Enregistrement:", parcelle_data.get('dateEnreg', 'N/A')],
            ["Valeur Estimée:", f"{parcelle_data.get('valeur_fcfa', 0):,.0f} FBu"],
            ["Statut:", "ACTIF"],
        ]
        title_table = Table(title_data, colWidths=[4 * cm, 10 * cm])
        title_table.setStyle(self._get_table_style())
        story.append(title_table)
        story.append(Spacer(1, 0.6 * cm))
        
        # Legal Notice
        story.append(Paragraph("4. NOTICE LÉGALE", self.styles['CustomHeading']))
        notice_text = (
            "Ce certificat certifie que la parcelle identifiée ci-dessus est enregistrée "
            "auprès du Système d'Information Géographique Cadastral du Burundi. "
            "Le propriétaire enregistré possède les droits fonciers sur cette parcelle "
            "conformément à la législation foncière du Burundi et aux normes ISO 19152 LADM."
        )
        story.append(Paragraph(notice_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 0.6 * cm))
        
        # Footer
        story.append(Spacer(1, 0.3 * cm))
        story.append(self._build_footer())
        
        # Build PDF
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        # Save to file if path provided
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(pdf_bytes)
            print(f"[PDF] Certificat parcelle exporté → {output_path}")
        
        return pdf_bytes
    
    def generer_rapport_complet(
        self,
        parcelles: list,
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Generate comprehensive report with multiple parcels
        
        Args:
            parcelles: List of parcel data dictionaries
            output_path: Optional file path to save PDF
        
        Returns:
            PDF as bytes
        """
        buffer = BytesIO()
        
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            topMargin=self.MARGIN,
            bottomMargin=self.MARGIN,
            leftMargin=self.MARGIN,
            rightMargin=self.MARGIN,
            title="Rapport Cadastral Complet"
        )
        
        story = []
        
        # Header
        story.extend(self._build_header())
        story.append(Spacer(1, 0.3 * cm))
        
        # Title
        story.append(Paragraph(
            "RAPPORT CADASTRAL COMPLET",
            self.styles['CustomTitle']
        ))
        story.append(Spacer(1, 0.3 * cm))
        
        # Summary
        story.append(Paragraph("RÉSUMÉ", self.styles['CustomHeading']))
        summary_data = [
            ["Nombre de Parcelles:", str(len(parcelles))],
            ["Date du Rapport:", datetime.now().strftime("%d/%m/%Y")],
            ["Période Couverte:", "2026 - Présent"],
        ]
        summary_table = Table(summary_data, colWidths=[4 * cm, 10 * cm])
        summary_table.setStyle(self._get_table_style())
        story.append(summary_table)
        story.append(Spacer(1, 0.4 * cm))
        
        # List all parcels
        story.append(Paragraph("LISTE DES PARCELLES", self.styles['CustomHeading']))
        
        parcel_rows = [["N°", "Numéro", "Commune", "Superficie", "Usage", "Propriétaire"]]
        for i, p in enumerate(parcelles, 1):
            parcel_rows.append([
                str(i),
                p.get('numero', 'N/A'),
                p.get('nomCommune', 'N/A')[:20],
                f"{p.get('superficie', 0)} m²",
                p.get('usage', 'N/A')[:15],
                p.get('nomProprio', 'N/A')[:20]
            ])
        
        parcel_table = Table(parcel_rows, colWidths=[0.8*cm, 1.5*cm, 2*cm, 1.8*cm, 1.8*cm, 2.4*cm])
        parcel_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.COLOR_GREEN),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), self.COLOR_LIGHT_GRAY),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        story.append(parcel_table)
        
        # Footer
        story.append(Spacer(1, 0.6 * cm))
        story.append(self._build_footer())
        
        # Build PDF
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(pdf_bytes)
            print(f"[PDF] Rapport complet exporté → {output_path}")
        
        return pdf_bytes
    
    def _build_header(self) -> list:
        """Build PDF header with government branding"""
        story = []
        
        # Title banner
        header_data = [[
            "🇧🇮 SYSTÈME D'INFORMATION GÉOGRAPHIQUE CADASTRAL",
            "BURUNDI 🇧🇮"
        ]]
        header_table = Table(header_data, colWidths=[self.CONTENT_WIDTH])
        header_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.COLOR_RED),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 14),
            ('PADDING', (0, 0), (-1, -1), 10),
        ]))
        story.append(header_table)
        
        return story
    
    def _build_footer(self) -> Paragraph:
        """Build PDF footer with legal text"""
        footer_text = (
            f"<b>SIG Cadastral Burundi v1.1</b> | Généré le {datetime.now().strftime('%d/%m/%Y %H:%M')} | "
            "Conforme aux normes ISO 19152 LADM | "
            "© 2026 — Gouvernement du Burundi"
        )
        return Paragraph(footer_text, self.styles['Normal'])
    
    def _get_table_style(self) -> TableStyle:
        """Get standard table style"""
        return TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), self.COLOR_LIGHT_GRAY),
            ('TEXTCOLOR', (0, 0), (-1, -1), self.COLOR_DARK),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, self.COLOR_LIGHT_GRAY])
        ])
