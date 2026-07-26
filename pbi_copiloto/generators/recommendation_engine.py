import pandas as pd

class RecommendationEngine:
    """Motor para generar reglas de recomendación para los segmentos de clientes."""
    
    def __init__(self, settings: dict):
        """Inicializa el motor con la configuración provista."""
        self.settings = settings
        
    def generate_recommendation_rules_dax(self, segments: list, segment_field: str = "Segmentos_RFM") -> str:
        """Genera la columna calculada DAX con reglas de recomendación dinámicas basadas en los segmentos detectados."""
        
        # Reglas predefinidas para los segmentos más comunes
        rules_map = {
            "Premium": '"Acceso anticipado + Productos exclusivos"',
            "Campeón": '"Programa de fidelidad + Descuento especial"',
            "Leal": '"Puntos dobles + Newsletter VIP"',
            "En Riesgo": '"Oferta de reactivación + Cupón 15%"',
            "Nuevo": '"Guía de bienvenida + Descuento primera compra"',
            "Perdido": '"Email de recuperación + Oferta especial"',
        }
        
        switch_lines = [f"SWITCH([{segment_field}],"]
        
        for seg in segments:
            # Buscar coincidencia (ignorando mayúsculas/minúsculas o acentos si es necesario, 
            # pero por ahora directo o un fallback genérico)
            rule = rules_map.get(seg, '"Newsletter estándar + Recomendación general"')
            switch_lines.append(f'    "{seg}", {rule},')
            
        # Añadir fallback
        switch_lines.append('    "Revisión manual"')
        switch_lines.append(")")
        
        dax = "Recomendacion = \n" + "\n".join(switch_lines)
        return dax

    def calculate_recommendation_metrics(self, df_ventas: pd.DataFrame) -> dict:
        """Calcula métricas básicas en caso de existir datos de ventas/interacciones."""
        try:
            total_recs = len(df_ventas)
            conversion = 0.05 # Simulando tasa de conversión
            revenue = df_ventas.get('total', pd.Series([0])).sum() * conversion
            
            return {
                "total_recomendaciones": total_recs,
                "conversion_rate": conversion,
                "revenue_por_segmento": {"General": revenue}
            }
        except Exception as e:
            print(f"Error calculando métricas de recomendación: {e}")
            return {}

    def generate_metrics_dax(self, schema: str) -> dict:
        """Genera el código DAX de las medidas para la evaluación del sistema de recomendación."""
        return {
            "tasa_conversion_dax": "Tasa_Conversion = DIVIDE([Recomendaciones_Exitosas], [Total_Recomendaciones], 0)",
            "revenue_incremental_dax": "Revenue_Incremental = [Ingresos_Recomendaciones] - [Ingresos_Base]"
        }
