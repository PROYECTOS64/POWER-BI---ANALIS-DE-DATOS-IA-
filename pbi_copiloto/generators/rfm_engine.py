import pandas as pd

class RFMEngine:
    """Calcula el modelo RFM y genera código DAX para Power BI."""
    
    def __init__(self, settings: dict):
        """Inicializa el motor RFM con la configuración."""
        self.settings = settings
        rfm_cfg = settings.get('rfm', {}).get('premium_segment', {})
        self.min_monetary = rfm_cfg.get('min_monetary_value', 1000.0)
        self.max_recency_days = rfm_cfg.get('max_recency_days', 30)
        self.premium_desc = rfm_cfg.get('description', 'Clientes de alto valor y compra reciente')
        
    def calculate_rfm_from_dataframe(self, df_ventas: pd.DataFrame, id_col: str = 'id_cliente', 
                                     fecha_col: str = 'fecha', monto_col: str = 'total') -> pd.DataFrame:
        """Calcula R, F y M desde un DataFrame de ventas asignando scores por quintiles."""
        try:
            df_ventas[fecha_col] = pd.to_datetime(df_ventas[fecha_col], format='mixed', errors='coerce')
            df_ventas = df_ventas.dropna(subset=[fecha_col])
            max_date = df_ventas[fecha_col].max()
            
            rfm = df_ventas.groupby(id_col).agg({
                fecha_col: lambda x: (max_date - x.max()).days,
                id_col: 'count',
                monto_col: 'sum'
            }).rename(columns={
                fecha_col: 'recencia',
                id_col: 'frecuencia',
                monto_col: 'monetario'
            }).reset_index()
            
            # Scores de 1 a 5 usando pd.qcut (usar rank para evitar ValueError por duplicados)
            rfm['r_score'] = pd.qcut(rfm['recencia'].rank(method='first', ascending=False), 5, labels=[5, 4, 3, 2, 1]).astype(int)
            rfm['f_score'] = pd.qcut(rfm['frecuencia'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
            rfm['m_score'] = pd.qcut(rfm['monetario'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
            
            rfm['rfm_score'] = rfm['r_score'].astype(str) + rfm['f_score'].astype(str) + rfm['m_score'].astype(str)
            
            rfm['segmento'] = rfm.apply(lambda row: self.classify_segment(row['r_score'], row['f_score'], row['m_score']), axis=1)
            
            return rfm
        except Exception as e:
            print(f"Error calculando RFM desde DataFrame: {e}")
            return pd.DataFrame()
            
    def classify_segment(self, r_score: int, f_score: int, m_score: int) -> str:
        """Clasifica al cliente en un segmento según los scores de RFM."""
        if r_score >= 4 and f_score >= 4:
            return "Campeón"
        elif r_score >= 3 and f_score >= 3:
            return "Leal"
        elif r_score <= 2 and f_score >= 3:
            return "En Riesgo"
        elif r_score >= 4 and f_score <= 2:
            return "Nuevo"
        elif r_score <= 2 and f_score <= 2:
            return "Perdido"
        return "Otros"
        
    def generate_rfm_dax(self, schema: str, table_name: str = 'Ventas', client_table: str = 'Clientes') -> dict:
        """Genera y devuelve diccionario con el código DAX de medidas y columnas para el RFM."""
        import re
        if schema:
            match = re.search(r"Tabla:\s*([^\n]+)", schema)
            if match:
                table_name = match.group(1).strip()
                
        return {
            "recencia_dax": f"Recencia = DATEDIFF(MAX({table_name}[fecha]), TODAY(), DAY)",
            "frecuencia_dax": f"Frecuencia = COUNTROWS({table_name})",
            "monetario_dax": f"Monetario = SUM({table_name}[total])",
            "r_score_dax": f"""R_Score = 
VAR RankRecencia = RANKX(ALL({client_table}), [Recencia], , ASC, DENSE)
VAR TotalClientes = COUNTROWS(ALL({client_table}))
RETURN
    ROUNDUP(RankRecencia / (TotalClientes / 5.0), 0)""",
            "f_score_dax": f"""F_Score = 
VAR RankFrecuencia = RANKX(ALL({client_table}), [Frecuencia], , DESC, DENSE)
VAR TotalClientes = COUNTROWS(ALL({client_table}))
RETURN
    6 - ROUNDUP(RankFrecuencia / (TotalClientes / 5.0), 0)""",
            "m_score_dax": f"""M_Score = 
VAR RankMonetario = RANKX(ALL({client_table}), [Monetario], , DESC, DENSE)
VAR TotalClientes = COUNTROWS(ALL({client_table}))
RETURN
    6 - ROUNDUP(RankMonetario / (TotalClientes / 5.0), 0)""",
            "segmento_premium_dax": f"""Segmento_Premium = 
    SWITCH(TRUE(),
        AND([Monetario] >= {self.min_monetary}, [Recencia] <= {self.max_recency_days}), "Premium",
        [R_Score] >= 4 && [F_Score] >= 4, "Campeón",
        [R_Score] >= 3 && [F_Score] >= 3, "Leal",
        [R_Score] <= 2 && [F_Score] >= 3, "En Riesgo",
        [R_Score] >= 4 && [F_Score] <= 2, "Nuevo",
        [R_Score] <= 2 && [F_Score] <= 2, "Perdido",
        "Otros"
    )""",
            "segmentos_rfm_dax": f"""Segmentos_RFM = 
    SWITCH(TRUE(),
        [R_Score] >= 4 && [F_Score] >= 4, "Campeón",
        [R_Score] >= 3 && [F_Score] >= 3, "Leal",
        [R_Score] <= 2 && [F_Score] >= 3, "En Riesgo",
        [R_Score] >= 4 && [F_Score] <= 2, "Nuevo",
        [R_Score] <= 2 && [F_Score] <= 2, "Perdido",
        "Otros"
    )"""
        }
        
    def update_premium_thresholds(self, min_monetary: float, max_recency_days: int, description: str = None) -> None:
        """Actualiza los umbrales para clasificar al segmento Premium de manera dinámica."""
        self.min_monetary = min_monetary
        self.max_recency_days = max_recency_days
        if description:
            self.premium_desc = description
            
    def get_premium_config(self) -> dict:
        """Devuelve la configuración actual utilizada para el segmento Premium."""
        return {
            "min_monetary": self.min_monetary,
            "max_recency_days": self.max_recency_days,
            "description": self.premium_desc
        }
