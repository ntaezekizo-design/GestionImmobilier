"""
Excel Export Module for SIG Cadastral Burundi
Generates Excel workbooks with multiple sheets for cadastral data
"""

from io import BytesIO
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side,
    numbers
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


class ExcelExporter:
    """Generate Excel exports for cadastral data with multiple sheets"""
    
    # Colors (Burundi flag inspired)
    COLOR_HEADER_RED = "CE1126"      # Burundi red
    COLOR_HEADER_GREEN = "007A5E"    # Burundi green
    COLOR_LIGHT_GRAY = "F0F0F0"
    COLOR_WHITE = "FFFFFF"
    
    # Styles
    HEADER_FONT = Font(bold=True, size=12, color="FFFFFF")
    HEADER_FILL_RED = PatternFill(start_color=COLOR_HEADER_RED, end_color=COLOR_HEADER_RED, fill_type="solid")
    HEADER_FILL_GREEN = PatternFill(start_color=COLOR_HEADER_GREEN, end_color=COLOR_HEADER_GREEN, fill_type="solid")
    
    BORDER = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    CENTER_ALIGNMENT = Alignment(horizontal='center', vertical='center', wrap_text=True)
    LEFT_ALIGNMENT = Alignment(horizontal='left', vertical='top', wrap_text=True)
    
    def __init__(self, graphe=None):
        """Initialize Excel exporter with optional graphe instance"""
        self.graphe = graphe
    
    def exporter_parcelles(
        self,
        parcelles: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Export parcels to Excel
        
        Args:
            parcelles: List of parcel dictionaries
            output_path: Optional file path to save Excel
        
        Returns:
            Excel file as bytes
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Parcelles"
        
        # Define columns
        columns = [
            "ID", "Numéro Parcelle", "Usage", "Superficie (m²)", 
            "Commune", "Titre Foncier", "Propriétaire", 
            "Date Acquisition", "Valeur (FBu)"
        ]
        
        # Write header
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = column_title
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL_GREEN
            cell.alignment = self.CENTER_ALIGNMENT
            cell.border = self.BORDER
        
        # Write data
        for row_num, parcel in enumerate(parcelles, 2):
            row_data = [
                parcel.get('id', 'N/A'),
                parcel.get('numero', 'N/A'),
                parcel.get('usage', 'N/A'),
                parcel.get('superficie', 0),
                parcel.get('nomCommune', 'N/A'),
                parcel.get('numTitre', 'N/A'),
                parcel.get('nomProprio', 'N/A'),
                parcel.get('dateAcquisition', ''),
                parcel.get('valeur_fcfa', 0),
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = self.BORDER
                cell.alignment = self.LEFT_ALIGNMENT if col_num <= 2 else self.CENTER_ALIGNMENT
                
                # Format numbers
                if col_num in [4, 9]:  # Superficie and Valeur
                    if isinstance(value, (int, float)):
                        cell.number_format = '#,##0'
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 10
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        ws.column_dimensions['F'].width = 15
        ws.column_dimensions['G'].width = 20
        ws.column_dimensions['H'].width = 15
        ws.column_dimensions['I'].width = 15
        
        # Add summary sheet
        self._add_summary_sheet(wb, len(parcelles))
        
        # Save to bytes
        output = BytesIO()
        wb.save(output)
        excel_bytes = output.getvalue()
        output.close()
        
        # Save to file if path provided
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(excel_bytes)
            print(f"[Excel] Parcelles exportées → {output_path}")
        
        return excel_bytes
    
    def exporter_titres(
        self,
        titres: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Export land titles to Excel
        
        Args:
            titres: List of title dictionaries
            output_path: Optional file path to save Excel
        
        Returns:
            Excel file as bytes
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Titres Fonciers"
        
        # Define columns
        columns = [
            "ID", "Numéro Titre", "Date Enregistrement", "Valeur (FBu)",
            "Propriétaire", "CIN Propriétaire", "Parcelle(s)",
            "Nombre de Parcelles", "Statut"
        ]
        
        # Write header
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = column_title
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL_RED
            cell.alignment = self.CENTER_ALIGNMENT
            cell.border = self.BORDER
        
        # Write data
        for row_num, titre in enumerate(titres, 2):
            parcelles_list = titre.get('parcelles', [])
            if isinstance(parcelles_list, str):
                parcelles_list = [parcelles_list]
            
            row_data = [
                titre.get('id', 'N/A'),
                titre.get('numTitre', 'N/A'),
                titre.get('dateEnreg', ''),
                titre.get('valeur_fcfa', 0),
                titre.get('nomProprio', 'N/A'),
                titre.get('cin', 'N/A'),
                ', '.join(parcelles_list[:3]) if parcelles_list else 'N/A',
                len(parcelles_list),
                titre.get('statut', 'ACTIF'),
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = self.BORDER
                cell.alignment = self.LEFT_ALIGNMENT
                
                # Format numbers
                if col_num == 4:  # Valeur
                    if isinstance(value, (int, float)):
                        cell.number_format = '#,##0'
                elif col_num == 8:  # Nombre de parcelles
                    cell.alignment = self.CENTER_ALIGNMENT
        
        # Adjust column widths
        for i, width in enumerate([10, 15, 18, 15, 20, 15, 20, 15, 12], 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        # Add summary
        self._add_summary_sheet(wb, len(titres), sheet_name="Titres")
        
        # Save
        output = BytesIO()
        wb.save(output)
        excel_bytes = output.getvalue()
        output.close()
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(excel_bytes)
            print(f"[Excel] Titres fonciers exportés → {output_path}")
        
        return excel_bytes
    
    def exporter_proprietaires(
        self,
        proprietaires: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Export property owners to Excel
        
        Args:
            proprietaires: List of owner dictionaries
            output_path: Optional file path to save Excel
        
        Returns:
            Excel file as bytes
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Propriétaires"
        
        # Define columns
        columns = [
            "ID", "Nom", "CIN", "Nationalité", "Téléphone",
            "Email", "Nombre Titres", "Nombre Parcelles",
            "Valeur Totale (FBu)", "Date Création"
        ]
        
        # Write header
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = column_title
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL_GREEN
            cell.alignment = self.CENTER_ALIGNMENT
            cell.border = self.BORDER
        
        # Write data
        for row_num, owner in enumerate(proprietaires, 2):
            row_data = [
                owner.get('id', 'N/A'),
                owner.get('nom', 'N/A'),
                owner.get('cin', 'N/A'),
                owner.get('nationalite', 'Burundaise'),
                owner.get('telephone', ''),
                owner.get('email', ''),
                owner.get('nb_titres', 0),
                owner.get('nb_parcelles', 0),
                owner.get('valeur_totale', 0),
                owner.get('date_creation', ''),
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = self.BORDER
                cell.alignment = self.LEFT_ALIGNMENT
                
                # Format numbers
                if col_num in [7, 8, 9]:
                    cell.alignment = self.CENTER_ALIGNMENT
                    if col_num == 9 and isinstance(value, (int, float)):
                        cell.number_format = '#,##0'
        
        # Adjust column widths
        for i, width in enumerate([10, 20, 15, 15, 15, 20, 12, 15, 18, 15], 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        # Add summary
        self._add_summary_sheet(wb, len(proprietaires), sheet_name="Proprietaires")
        
        # Save
        output = BytesIO()
        wb.save(output)
        excel_bytes = output.getvalue()
        output.close()
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(excel_bytes)
            print(f"[Excel] Propriétaires exportés → {output_path}")
        
        return excel_bytes
    
    def exporter_complet(
        self,
        parcelles: List[Dict[str, Any]],
        titres: List[Dict[str, Any]],
        proprietaires: List[Dict[str, Any]],
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Export complete cadastral data with all sheets
        
        Args:
            parcelles: List of parcel data
            titres: List of title data
            proprietaires: List of owner data
            output_path: Optional file path to save Excel
        
        Returns:
            Excel file as bytes
        """
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet
        
        # Add Parcelles sheet
        ws_parcelles = wb.create_sheet("Parcelles")
        self._write_parcelles_sheet(ws_parcelles, parcelles)
        
        # Add Titres sheet
        ws_titres = wb.create_sheet("Titres Fonciers")
        self._write_titres_sheet(ws_titres, titres)
        
        # Add Propriétaires sheet
        ws_proprio = wb.create_sheet("Propriétaires")
        self._write_proprietaires_sheet(ws_proprio, proprietaires)
        
        # Add Summary sheet
        ws_summary = wb.create_sheet("Résumé", 0)
        self._write_summary_sheet(ws_summary, parcelles, titres, proprietaires)
        
        # Save
        output = BytesIO()
        wb.save(output)
        excel_bytes = output.getvalue()
        output.close()
        
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(excel_bytes)
            print(f"[Excel] Export complet → {output_path}")
        
        return excel_bytes
    
    def _write_parcelles_sheet(self, ws, parcelles):
        """Write parcelles data to worksheet"""
        columns = [
            "ID", "Numéro Parcelle", "Usage", "Superficie (m²)", 
            "Commune", "Titre Foncier", "Propriétaire", 
            "Date Acquisition", "Valeur (FBu)"
        ]
        
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = column_title
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL_GREEN
            cell.alignment = self.CENTER_ALIGNMENT
            cell.border = self.BORDER
        
        for row_num, parcel in enumerate(parcelles, 2):
            row_data = [
                parcel.get('id'), parcel.get('numero'), parcel.get('usage'),
                parcel.get('superficie'), parcel.get('nomCommune'),
                parcel.get('numTitre'), parcel.get('nomProprio'),
                parcel.get('dateAcquisition'), parcel.get('valeur_fcfa')
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = self.BORDER
                if col_num in [4, 9] and isinstance(value, (int, float)):
                    cell.number_format = '#,##0'
        
        for i, width in enumerate([10, 15, 15, 15, 15, 15, 20, 15, 15], 1):
            ws.column_dimensions[get_column_letter(i)].width = width
    
    def _write_titres_sheet(self, ws, titres):
        """Write titres data to worksheet"""
        columns = [
            "ID", "Numéro Titre", "Date Enregistrement", "Valeur (FBu)",
            "Propriétaire", "CIN", "Parcelle(s)", "Nb Parcelles", "Statut"
        ]
        
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = column_title
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL_RED
            cell.alignment = self.CENTER_ALIGNMENT
            cell.border = self.BORDER
        
        for row_num, titre in enumerate(titres, 2):
            parcelles_list = titre.get('parcelles', [])
            if isinstance(parcelles_list, str):
                parcelles_list = [parcelles_list]
            
            row_data = [
                titre.get('id'), titre.get('numTitre'), titre.get('dateEnreg'),
                titre.get('valeur_fcfa'), titre.get('nomProprio'),
                titre.get('cin'), ', '.join(parcelles_list[:3]) if parcelles_list else 'N/A',
                len(parcelles_list), titre.get('statut', 'ACTIF')
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = self.BORDER
                if col_num == 4 and isinstance(value, (int, float)):
                    cell.number_format = '#,##0'
        
        for i, width in enumerate([10, 15, 18, 15, 20, 15, 20, 15, 12], 1):
            ws.column_dimensions[get_column_letter(i)].width = width
    
    def _write_proprietaires_sheet(self, ws, proprietaires):
        """Write proprietaires data to worksheet"""
        columns = [
            "ID", "Nom", "CIN", "Nationalité", "Téléphone",
            "Email", "Nb Titres", "Nb Parcelles", "Valeur Total (FBu)", "Date"
        ]
        
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = column_title
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL_GREEN
            cell.alignment = self.CENTER_ALIGNMENT
            cell.border = self.BORDER
        
        for row_num, owner in enumerate(proprietaires, 2):
            row_data = [
                owner.get('id'), owner.get('nom'), owner.get('cin'),
                owner.get('nationalite'), owner.get('telephone'),
                owner.get('email'), owner.get('nb_titres'),
                owner.get('nb_parcelles'), owner.get('valeur_totale'),
                owner.get('date_creation')
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = self.BORDER
                if col_num == 9 and isinstance(value, (int, float)):
                    cell.number_format = '#,##0'
        
        for i, width in enumerate([10, 20, 15, 15, 15, 20, 12, 15, 18, 15], 1):
            ws.column_dimensions[get_column_letter(i)].width = width
    
    def _write_summary_sheet(self, ws, parcelles, titres=None, proprietaires=None):
        """Write summary statistics to worksheet"""
        ws.title = "Résumé"
        
        # Title
        ws['A1'] = "RÉSUMÉ CADASTRAL"
        ws['A1'].font = Font(bold=True, size=14, color="FFFFFF")
        ws['A1'].fill = PatternFill(start_color=self.COLOR_HEADER_RED, end_color=self.COLOR_HEADER_RED, fill_type="solid")
        ws.merge_cells('A1:B1')
        
        # Data
        row = 3
        summary_data = [
            ("Date du Rapport", datetime.now().strftime("%d/%m/%Y %H:%M")),
            ("Nombre de Parcelles", len(parcelles) if parcelles else 0),
        ]
        
        if titres:
            summary_data.append(("Nombre de Titres", len(titres)))
        if proprietaires:
            summary_data.append(("Nombre de Propriétaires", len(proprietaires)))
            total_value = sum(p.get('valeur_totale', 0) for p in proprietaires)
            summary_data.append(("Valeur Totale", total_value))
        
        for label, value in summary_data:
            ws[f'A{row}'] = label
            ws[f'A{row}'].font = Font(bold=True)
            ws[f'B{row}'] = value
            if isinstance(value, (int, float)) and value > 100:
                ws[f'B{row}'].number_format = '#,##0'
            row += 1
        
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 20
    
    def _add_summary_sheet(self, wb, count, sheet_name="Data"):
        """Add summary sheet to workbook"""
        ws = wb.create_sheet("Résumé", 0)
        
        ws['A1'] = f"RÉSUMÉ - {sheet_name}"
        ws['A1'].font = Font(bold=True, size=12, color="FFFFFF")
        ws['A1'].fill = PatternFill(start_color=self.COLOR_HEADER_RED, end_color=self.COLOR_HEADER_RED, fill_type="solid")
        ws.merge_cells('A1:B1')
        
        ws['A3'] = "Date du Rapport"
        ws['B3'] = datetime.now().strftime("%d/%m/%Y %H:%M")
        ws['A4'] = f"Nombre d'Enregistrements"
        ws['B4'] = count
        
        ws['A3'].font = Font(bold=True)
        ws['A4'].font = Font(bold=True)
        
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 20
