import os
import time
import pandas as pd
from typing import Optional, Dict, Any
from pathlib import Path
from .pbi_connector import PBIConnector

class PBILevelC(PBIConnector):
    """
    Modo asistido de Power BI.
    Analiza archivos fuente y genera scripts DAX/M para ser copiados.
    """
    
    def __init__(self, settings: dict, data_source: str = None):
        """Inicializa el conector con el archivo de datos si es proveído."""
        self.settings = settings
        self.data_source = data_source
        self.dataframes = {}
        if self.data_source:
            self.dataframes = self.load_data(self.data_source)
            
    def is_available(self) -> bool:
        """El Nivel C es offline y asistido, por ende, siempre está disponible."""
        return True
        
    def load_data(self, file_path: str) -> Dict[str, pd.DataFrame]:
        """Carga un archivo Excel o CSV detectando automáticamente el formato (insensible a mayúsculas)."""
        dfs = {}
        try:
            ext = Path(file_path).suffix.lower()
            if ext == '.csv':
                dfs[Path(file_path).stem] = pd.read_csv(file_path)
            elif ext in ('.xls', '.xlsx'):
                dfs = pd.read_excel(file_path, sheet_name=None)
        except Exception as e:
            print(f"Error durante la carga de datos del archivo {file_path}: {e}")
        return dfs
        
    def get_schema(self) -> Dict[str, Any]:
        """Analiza los DataFrames cargados y construye un esquema representativo."""
        schema = {"tables": []}
        for name, df in self.dataframes.items():
            cols = []
            for col in df.columns:
                cols.append({
                    "name": col,
                    "dtype": str(df[col].dtype),
                    "sample_values": df[col].head(3).tolist(),
                    "null_count": int(df[col].isnull().sum())
                })
            schema["tables"].append({
                "name": name,
                "columns": cols,
                "row_count": len(df)
            })
        return schema
        
    def analyze_data_quality(self, df: pd.DataFrame, table_name: str) -> dict:
        """Detecta diferentes problemas de calidad en los datos del DataFrame."""
        issues = {
            "duplicates": int(df.duplicated().sum()),
            "nulls": df.isnull().sum().to_dict(),
            "inconsistent_types": [],
            "mixed_dates": [],
            "negative_values": []
        }
        for col in df.select_dtypes(include=['number']).columns:
            if (df[col] < 0).any():
                issues["negative_values"].append(col)
        return issues
        
    def apply_dax(self, dax_code: str, change_type: str, name: str) -> Dict[str, Any]:
        """
        No se aplica automáticamente. 
        Genera instrucciones detalladas y un archivo con el código DAX.
        """
        output_dir = "data/output"
        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.join(output_dir, f"{int(time.time())}_{name}.dax")
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(dax_code)
        except Exception as e:
            return {
                "success": False, 
                "message": f"Error escribiendo archivo: {e}", 
                "applied_via": "nivel_c"
            }
            
        return {
            "success": True,
            "message": "instrucciones generadas",
            "instructions": [
                f"1. Abre Power BI Desktop.",
                f"2. Ve a la vista de Modelado y selecciona 'Nueva {change_type}'.",
                f"3. Copia y pega el código del archivo generado: {filename}."
            ],
            "file_path": filename,
            "applied_via": "nivel_c"
        }
        
    def get_table_data(self, table_name: str, max_rows: int = 1000) -> Optional[pd.DataFrame]:
        """Devuelve una vista previa de la tabla solicitada."""
        df = self.dataframes.get(table_name)
        if df is not None:
            return df.head(max_rows)
        return None
        
    def generate_power_query_steps(self, quality_issues: dict) -> str:
        """Genera código M (Power Query) para tratar los problemas de calidad de la data."""
        steps = []
        steps.append('    Source = Csv.Document(File.Contents("ruta_al_archivo"),[Delimiter=",", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.None])')
        
        last_step_name = "Source"
        
        # 1. Eliminar duplicados
        if quality_issues.get("duplicates", 0) > 0:
            next_step = '#"Filas duplicadas quitadas"'
            steps.append(f'    {next_step} = Table.Distinct({last_step_name})')
            last_step_name = next_step
            
        # 2. Manejar nulos
        nulls_dict = quality_issues.get("nulls", {})
        cols_with_nulls = [col for col, count in nulls_dict.items() if count > 0]
        
        if cols_with_nulls:
            # Reemplazar nulls por 0 en numéricas, o quitar filas si no se sabe
            # Para este MVP vamos a filtrar los nulos
            next_step = '#"Filas filtradas nulos"'
            # M condition for each col <> null
            conditions = " and ".join([f"[{col}] <> null" for col in cols_with_nulls])
            steps.append(f'    {next_step} = Table.SelectRows({last_step_name}, each {conditions})')
            last_step_name = next_step
            
        # 3. Reportar negativos como comentario separado
        comments = []
        negative_cols = quality_issues.get("negative_values", [])
        if negative_cols:
            cols_str = ", ".join(negative_cols)
            comments.append(f'    // IMPORTANTE: Revisar valores negativos encontrados en: {cols_str}')
            
        # Unir pasos reales con comas
        steps_str = ",\n".join(steps)
        # Unir comentarios sin comas
        comments_str = "\n".join(comments) if comments else ""
        
        return f"""let
{steps_str}
{comments_str}
in
    {last_step_name}"""
