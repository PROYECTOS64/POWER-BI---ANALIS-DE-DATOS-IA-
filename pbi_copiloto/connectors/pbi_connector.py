from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

@dataclass
class ConnectionResult:
    """Representa el resultado de un intento de conexión a Power BI."""
    success: bool
    level: str  # 'nivel_a' | 'nivel_c' | 'none'
    message: str
    connector: Optional['PBIConnector'] = None

class PBIConnector(ABC):
    """Interfaz base abstracta para conectores de Power BI."""
    
    @abstractmethod
    def is_available(self) -> bool:
        """Devuelve True si el conector puede establecer conexión y está disponible."""
        pass
    
    @abstractmethod
    def get_schema(self) -> Dict[str, Any]:
        """Retorna el esquema del modelo de datos extraído."""
        pass
    
    @abstractmethod
    def apply_dax(self, dax_code: str, change_type: str, name: str) -> Dict[str, Any]:
        """Aplica el código DAX proporcionado al modelo. Retorna dict con el resultado de la operación."""
        pass
    
    @abstractmethod
    def get_table_data(self, table_name: str, max_rows: int = 1000) -> Optional[Any]:
        """Obtiene datos de una tabla como un DataFrame."""
        pass

def get_best_connector(settings: dict, data_source: str = None) -> ConnectionResult:
    """
    Intenta utilizar el conector de Nivel A primero; si falla,
    cae automáticamente al modo asistido de Nivel C.
    """
    from .pbi_level_a import PBILevelA
    from .pbi_level_c import PBILevelC
    
    connector_a = PBILevelA(settings)
    if connector_a.is_available():
        return ConnectionResult(
            success=True, 
            level='nivel_a', 
            message="Conectado exitosamente en vivo (Nivel A).", 
            connector=connector_a
        )
        
    connector_c = PBILevelC(settings, data_source)
    if connector_c.is_available():
        return ConnectionResult(
            success=True, 
            level='nivel_c', 
            message="No se encontró conexión activa (Nivel A). Cayendo a modo asistido honesto (Nivel C).", 
            connector=connector_c
        )
        
    return ConnectionResult(
        success=False, 
        level='none', 
        message="No se pudo inicializar ninguno de los conectores disponibles.", 
        connector=None
    )
