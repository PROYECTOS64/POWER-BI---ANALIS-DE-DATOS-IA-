"""
Módulo para el seguimiento del uso de APIs y costes.
"""
import sys
from pathlib import Path

# Asegurar que el root del proyecto esté en el path antes de importar config
_PROJECT_ROOT = Path(__file__).parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import sqlite3
import datetime
import logging
from config.preferences import get_provider_cascade_config, get_effective_cascade

logger = logging.getLogger(__name__)

class UsageCounter:
    """Contador de uso de LLMs con persistencia en SQLite."""
    
    def __init__(self, db_path: str, settings: dict):
        """
        Inicializa el contador de uso.
        
        Args:
            db_path (str): Ruta a la base de datos SQLite.
            settings (dict): Configuración del sistema.
        """
        self.db_path = db_path
        self.settings = settings
        self._init_db()
        
    def _init_db(self):
        """Inicializa la tabla en la base de datos si no existe."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS contadores_uso (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        provider TEXT NOT NULL,
                        date TEXT NOT NULL,
                        requests INTEGER DEFAULT 0,
                        tokens_in INTEGER DEFAULT 0,
                        tokens_out INTEGER DEFAULT 0,
                        cost_usd REAL DEFAULT 0.0
                    )
                ''')
                conn.commit()
        except Exception as e:
            logger.error(f"Error inicializando DB de uso: {str(e)}")
            
    def _get_effective_date(self, provider: str = 'gemini') -> str:
        """
        Retorna la fecha efectiva de cuota considerando el rollover UTC definido en settings.yaml.
        Para Gemini: el día cambia a las 08:00 UTC (reset_hour_utc: 8).
        Para otros proveedores: usa la fecha UTC actual.
        """
        now_utc = datetime.datetime.utcnow()
        if provider.lower() == 'gemini':
            # Leer reset_hour_utc desde la cascada efectiva de Gemini
            from config.preferences import get_provider_cascade_config
            cfg = get_provider_cascade_config('gemini', self.settings)
            reset_hour = int(cfg.get('reset_hour_utc', 8))
            # Si estamos antes del reset_hour, "seguimos en el día anterior"
            if now_utc.hour < reset_hour:
                effective = now_utc - datetime.timedelta(days=1)
            else:
                effective = now_utc
            return effective.strftime("%Y-%m-%d")
        return now_utc.strftime("%Y-%m-%d")

    def register_usage(self, provider: str, tokens_in: int, tokens_out: int, cost_usd: float = 0.0) -> None:
        """
        Registra el uso de un proveedor.
        
        Args:
            provider (str): Nombre del proveedor.
            tokens_in (int): Tokens de entrada.
            tokens_out (int): Tokens de salida.
            cost_usd (float): Coste en USD.
        """
        date_str = self._get_effective_date(provider)
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id FROM contadores_uso 
                    WHERE provider = ? AND date = ?
                ''', (provider, date_str))
                
                row = cursor.fetchone()
                
                if row:
                    cursor.execute('''
                        UPDATE contadores_uso 
                        SET requests = requests + 1,
                            tokens_in = tokens_in + ?,
                            tokens_out = tokens_out + ?,
                            cost_usd = cost_usd + ?
                        WHERE id = ?
                    ''', (tokens_in, tokens_out, cost_usd, row[0]))
                else:
                    cursor.execute('''
                        INSERT INTO contadores_uso (provider, date, requests, tokens_in, tokens_out, cost_usd)
                        VALUES (?, ?, 1, ?, ?, ?)
                    ''', (provider, date_str, tokens_in, tokens_out, cost_usd))
                conn.commit()
        except Exception as e:
            logger.error(f"Error registrando uso: {str(e)}")
            
    def get_today_usage(self, provider: str) -> dict:
        """
        Obtiene el uso de hoy para un proveedor.
        
        Args:
            provider (str): Proveedor.
            
        Returns:
            dict: Datos de uso.
        """
        date_str = self._get_effective_date(provider)
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT requests, tokens_in, tokens_out, cost_usd 
                    FROM contadores_uso 
                    WHERE provider = ? AND date = ?
                ''', (provider, date_str))
                row = cursor.fetchone()
                if row:
                    return {
                        "requests": row[0],
                        "tokens_in": row[1],
                        "tokens_out": row[2],
                        "cost_usd": row[3]
                    }
        except Exception as e:
            logger.error(f"Error consultando uso: {str(e)}")
            
        return {"requests": 0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
        
    def get_remaining_quota(self, provider: str) -> dict:
        """
        Obtiene la cuota restante para un proveedor.

        La configuración se lee desde la cascada efectiva:
          user_preferences.json (configurado por UI) > settings.yaml
        Si el proveedor no aparece en ninguno de los dos, se considera
        DESHABILITADO con remaining=0 (política de seguridad por defecto).

        Args:
            provider (str): Proveedor.

        Returns:
            dict: remaining_requests|remaining_usd, percentage_used, provider_type, disabled.
        """
        usage = self.get_today_usage(provider)
        # Fuente de verdad única: prefs > settings.yaml
        prov_config = get_provider_cascade_config(provider, self.settings)

        if provider.lower() == 'gemini':
            # Gemini usa límite de peticiones diarias (cuota gratuita)
            daily_limit = int(prov_config.get('daily_request_limit', 0))

            if daily_limit <= 0:
                return {
                    "remaining_requests": 0,
                    "percentage_used": 100.0,
                    "provider_type": "daily_quota",
                    "disabled": True
                }

            remaining = max(0, daily_limit - usage['requests'])
            pct = min(100.0, (usage['requests'] / daily_limit * 100) if daily_limit > 0 else 100.0)
            return {
                "remaining_requests": remaining,
                "percentage_used": pct,
                "provider_type": "daily_quota",
                "disabled": False
            }
        else:
            # Resto de proveedores usan límite de crédito USD.
            # DEFAULT SEGURO: si no hay configuración, credit_limit = 0.0 (nunca 10.0 u otro valor).
            credit_limit = float(prov_config.get('credit_limit_usd', 0.0))

            if credit_limit == 0.0:
                return {
                    "remaining_usd": 0.0,
                    "percentage_used": 100.0,
                    "provider_type": "credit",
                    "disabled": True
                }

            # Costo total acumulado (no solo hoy, porque el crédito no se renueva a diario)
            total_cost = 0.0
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT SUM(cost_usd) FROM contadores_uso WHERE provider = ?', (provider,))
                    row = cursor.fetchone()
                    if row and row[0]:
                        total_cost = row[0]
            except Exception:
                pass

            remaining_usd = max(0.0, credit_limit - total_cost)
            pct = min(100.0, (total_cost / credit_limit * 100) if credit_limit > 0 else 100.0)
            return {
                "remaining_usd": remaining_usd,
                "percentage_used": pct,
                "provider_type": "credit",
                "disabled": False
            }
            
    def get_dashboard_data(self) -> dict:
        """
        Obtiene datos consolidados para el dashboard.
        Lee los proveedores de la cascada efectiva (prefs > settings.yaml)
        para que siempre muestre los mismos proveedores que el router usa.

        Returns:
            dict: Datos del dashboard.
        """
        # Usar la misma cascada efectiva que el router
        cascade = get_effective_cascade(self.settings)
        providers = [c['provider'] for c in cascade] if cascade else ['gemini', 'deepseek', 'claude']
        data = {}
        for p in providers:
            data[p] = {
                "usage_today": self.get_today_usage(p),
                "quota": self.get_remaining_quota(p)
            }
        return data
        
    def is_quota_available(self, provider: str) -> bool:
        """
        Verifica si hay cuota disponible.
        
        Args:
            provider (str): Proveedor a verificar.
            
        Returns:
            bool: True si hay cuota.
        """
        quota = self.get_remaining_quota(provider)
        if quota.get("disabled", False):
            return False
            
        if quota.get("provider_type") == "daily_quota":
            return quota.get("remaining_requests", 0) > 0
        else:
            return quota.get("remaining_usd", 0.0) > 0.0
            
    def reset_daily_counters(self) -> None:
        """
        Verifica y reinicia contadores si es necesario.
        Para Gemini, el rollover ocurre a las 08:00 UTC (reset_hour_utc configurado en settings.yaml).
        El sistema usa fechas efectivas UTC en register_usage/get_today_usage, por lo que
        los contadores se "resetean" implícitamente al cambiar de fecha efectiva.
        Este método elimina registros de fechas anteriores si se desea liberar espacio.
        """
        try:
            now_utc = datetime.datetime.utcnow()
            cutoff = (now_utc - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM contadores_uso WHERE date < ?', (cutoff,))
                conn.commit()
        except Exception as e:
            logger.warning(f"reset_daily_counters: {e}")
