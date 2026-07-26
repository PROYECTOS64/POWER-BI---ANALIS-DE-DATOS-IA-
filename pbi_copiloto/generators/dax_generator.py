import re
import pandas as pd
from typing import Optional, Dict

class DAXGenerator:
    """Clase para generar código DAX desde preguntas en lenguaje natural y metadatos."""
    
    def __init__(self, settings: dict):
        """Inicializa el generador DAX con la configuración provista."""
        self.settings = settings
        
    def parse_schema_from_dataframe(self, df_dict: Dict[str, pd.DataFrame]) -> str:
        """
        Recibe un diccionario de {nombre_tabla: DataFrame} y devuelve 
        una representación de texto del esquema: tablas, columnas, tipos.
        """
        schema_lines = []
        for table_name, df in df_dict.items():
            schema_lines.append(f"Tabla: {table_name}")
            for col in df.columns:
                dtype = str(df[col].dtype)
                schema_lines.append(f"  - {col} ({dtype})")
        return "\n".join(schema_lines)
        
    def extract_dax_from_response(self, llm_response: str) -> Optional[str]:
        """Extrae el bloque de código DAX de la respuesta del LLM (busca bloques ```dax o backticks)."""
        match = re.search(r'```(?:dax)?\s*(.*?)\s*```', llm_response, re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
        match = re.search(r'`(.*?)`', llm_response, re.DOTALL)
        if match:
            return match.group(1).strip()
        return None
        
    def validate_dax_syntax(self, dax_code: str) -> dict:
        """
        Realiza una validación básica de la sintaxis DAX.
        Verifica paréntesis y palabras clave.
        """
        result = {'valid': True, 'warnings': [], 'suggestions': []}
        if not dax_code:
            result['valid'] = False
            result['warnings'].append("El código DAX está vacío.")
            return result
            
        if dax_code.count('(') != dax_code.count(')'):
            result['valid'] = False
            result['warnings'].append("Paréntesis desbalanceados en el código DAX.")
            
        keywords = ['CALCULATE', 'SUM', 'AVERAGE', 'SUMX', 'DIVIDE', 'FILTER', 'ALL', 'VAR', 'RETURN']
        dax_upper = dax_code.upper()
        found_keywords = [kw for kw in keywords if kw in dax_upper]
        if not found_keywords:
            result['warnings'].append("No se encontraron palabras clave DAX comunes en el código.")
            
        return result
        
    def build_dax_prompt(self, user_request: str, schema: str, kb_fragments: str, language: str) -> str:
        """Carga el template del prompt y lo rellena con los parámetros."""
        from pathlib import Path
        try:
            prompts_dir = Path(self.settings.get('paths', {}).get('prompts', 'config/prompts'))
            prompt_path = Path(__file__).parent.parent / prompts_dir / 'dax_generation.txt'
            template = prompt_path.read_text(encoding='utf-8')
            kb_text = kb_fragments if kb_fragments else "No se encontraron fragmentos relevantes."
            schema_ctx = schema if schema else "No se proporcionó esquema."
            
            prompt = template.replace('{language}', language)
            prompt = prompt.replace('{schema_context}', schema_ctx)
            prompt = prompt.replace('{kb_fragments}', kb_text)
            prompt = prompt.replace('{user_request}', user_request)
            return prompt.strip()
        except Exception:
            prompt = f"""
            Actúa como un experto en DAX.
            Idioma de respuesta: {language}
            
            Esquema de datos:
            {schema}
            
            Fragmentos de conocimiento base:
            {kb_fragments}
            
            Requerimiento del usuario:
            {user_request}
            
            Por favor, genera el código DAX correspondiente a la solicitud. 
            Asegúrate de envolver el código DAX en bloques ```dax ... ```.
            """
            return prompt.strip()
        
    def generate_date_table_dax(self) -> str:
        """Devuelve el DAX estándar para crear una tabla de fechas/calendario."""
        return """Calendario = 
VAR _minFecha = MIN(Ventas[fecha])
VAR _maxFecha = MAX(Ventas[fecha])
RETURN
ADDCOLUMNS(
    CALENDAR(_minFecha, _maxFecha),
    "Año", YEAR([Date]),
    "Mes", MONTH([Date]),
    "NombreMes", FORMAT([Date], "MMMM"),
    "Trimestre", "T" & ROUNDUP(MONTH([Date])/3, 0),
    "Semana", WEEKNUM([Date])
)"""
