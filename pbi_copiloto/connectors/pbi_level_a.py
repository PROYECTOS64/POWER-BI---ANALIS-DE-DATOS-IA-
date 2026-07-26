import os
import sys
import subprocess
import pandas as pd
from typing import Optional, Dict, Any
from pathlib import Path
from .pbi_connector import PBIConnector

# Add bin folder to sys.path so pythonnet can find the DLLs
bin_path = str(Path(__file__).parent.parent / "bin")
if bin_path not in sys.path:
    sys.path.append(bin_path)

class PBILevelA(PBIConnector):
    """
    Conector de Nivel A.
    Realiza una conexión en vivo a Power BI Desktop a través de Analysis Services y TOM/AMO.
    """
    
    def __init__(self, settings: dict):
        """Inicializa los valores del conector."""
        self.settings = settings
        self.port = None
        self.connected = False
        self.server = None
        
    def is_available(self) -> bool:
        """
        Verifica la disponibilidad conectándose al proceso msmdsrv.exe 
        generado por Power BI Desktop.
        """
        self.port = self._find_as_port()
        if self.port:
            return self._connect()
        return False
        
    def _find_as_port(self) -> Optional[int]:
        """
        En Windows, enumera las conexiones del proceso msmdsrv.exe usando psutil.
        Retorna el puerto activo si es encontrado.
        """
        try:
            import psutil
            for proc in psutil.process_iter(['name']):
                if proc.info['name'] and 'msmdsrv' in proc.info['name'].lower():
                    # Obtener las conexiones del proceso
                    conns = proc.connections(kind='inet')
                    for conn in conns:
                        if conn.status == 'LISTEN':
                            return conn.laddr.port
            return None
        except ImportError:
            print("psutil no está disponible.")
            return None
        except Exception as e:
            print(f"No se pudo encontrar el puerto de AS: {e}")
            return None
            
    def _connect(self) -> bool:
        """
        Intenta establecer la conexión vía pythonnet utilizando librerías TOM/AMO.
        """
        if self.connected and self.server and getattr(self.server, 'Connected', False):
            return True
            
        try:
            import clr
            clr.AddReference('Microsoft.AnalysisServices.Tabular')
            from Microsoft.AnalysisServices.Tabular import Server
            
            self.server = Server()
            self.server.Connect(f"localhost:{self.port}")
            self.connected = True
            return True
        except ImportError:
            print("pythonnet o librerías TOM/AMO no disponibles. Fallback mode activado.")
            self.connected = False
            return False
        except Exception as e:
            print(f"Fallo conectando al modelo tabular: {e}")
            self.connected = False
            return False
            
    def get_schema(self) -> Dict[str, Any]:
        """
        Lee el modelo tabular desde TOM para extraer tablas y columnas en vivo.
        """
        if not self.connected or not self.server:
            return {"error": "El servicio no está conectado vía TOM.", "tables": []}
            
        try:
            if self.server.Databases.Count == 0:
                return {"error": "No hay bases de datos en el servidor local.", "tables": []}
                
            db = self.server.Databases[0]
            model = db.Model
            
            schema = {"tables": []}
            for table in model.Tables:
                # Excluir tablas de fecha automáticas internas si lo deseas
                if table.Name.startswith("LocalDateTable_"):
                    continue
                    
                cols = []
                for col in table.Columns:
                    cols.append({
                        "name": col.Name,
                        "dtype": str(col.DataType),
                        "sample_values": [], # TOM no da sample sin query ADOMD
                        "null_count": 0
                    })
                
                # También extraer medidas existentes
                for mes in table.Measures:
                    cols.append({
                        "name": f"[{mes.Name}] (Medida)",
                        "dtype": "Measure",
                        "sample_values": [mes.Expression],
                        "null_count": 0
                    })
                    
                schema["tables"].append({
                    "name": table.Name,
                    "columns": cols,
                    "row_count": -1 # Require ADOMD query to count rows
                })
                
            return schema
        except Exception as e:
            return {"error": f"Error leyendo esquema de TOM: {e}", "tables": []}
        
    def apply_dax(self, dax_code: str, change_type: str, name: str, target_table: str = None) -> Dict[str, Any]:
        """
        Aplica el cambio directamente en Power BI empleando TOM.
        Crea una Medida en la tabla especificada (target_table) o en la primera tabla fact visible como fallback.
        """
        if not self.connected or not self.server:
            return {
                "success": False, 
                "message": "No se puede aplicar DAX porque no se está conectado a un modelo local vivo.", 
                "applied_via": "nivel_a"
            }
            
        try:
            if self.server.Databases.Count == 0:
                raise Exception("No hay bases de datos activas en el archivo PBIDesktop.")
                
            db = self.server.Databases[0]
            model = db.Model
            
            selected_table = None
            if target_table:
                selected_table = model.Tables.Find(target_table)
                
            if not selected_table:
                # Fallback: primera visible
                for t in model.Tables:
                    if not t.IsHidden and not t.Name.startswith("LocalDateTable_"):
                        selected_table = t
                        break
                    
            if not selected_table:
                raise Exception("No se encontró una tabla visible para alojar la medida.")
                
            # Limpiar nombre y expresión (Asume: NombreMedida = Expresion)
            parts = dax_code.split("=", 1)
            if len(parts) == 2:
                measure_name = parts[0].strip()
                expression = parts[1].strip()
            else:
                measure_name = name or "NuevaMedida"
                expression = dax_code
                
            from Microsoft.AnalysisServices.Tabular import Measure
            
            # Verificar si ya existe y borrarla
            existing_measure = selected_table.Measures.Find(measure_name)
            if existing_measure:
                selected_table.Measures.Remove(existing_measure)
                
            new_measure = Measure()
            new_measure.Name = measure_name
            new_measure.Expression = expression
            
            selected_table.Measures.Add(new_measure)
            model.SaveChanges()
            
            return {
                "success": True, 
                "message": f"Medida '{measure_name}' inyectada exitosamente en la tabla '{selected_table.Name}' de tu Power BI.", 
                "applied_via": "nivel_a"
            }
            
        except Exception as e:
            return {
                "success": False, 
                "message": f"Hubo un error al inyectar DAX en Power BI: {e}", 
                "applied_via": "nivel_a"
            }
            
    def rename_table(self, old_name: str, new_name: str) -> dict:
        """Cambia el nombre de una tabla en el modelo de Power BI."""
        if not self.connected:
            return {"success": False, "message": "No hay conexión viva con Power BI (Nivel A)."}
            
        try:
            import clr
            from Microsoft.AnalysisServices.Tabular import Server
            
            if not self.server or not getattr(self.server, 'Connected', False):
                self._connect()
                
            if self.server.Databases.Count == 0:
                return {"success": False, "message": "No se encontraron bases de datos en el servidor local de PBI."}
                
            db = self.server.Databases[0]
            model = db.Model
            
            table = model.Tables.Find(old_name)
            if not table:
                return {"success": False, "message": f"No se encontró la tabla original '{old_name}' en tu Power BI."}
                
            table.RequestRename(new_name)
            model.SaveChanges()
            
            return {
                "success": True, 
                "message": f"Se ha cambiado el nombre de la tabla de '{old_name}' a '{new_name}' exitosamente.", 
                "applied_via": "nivel_a"
            }
            
        except Exception as e:
            return {
                "success": False, 
                "message": f"Hubo un error al intentar cambiar el nombre: {e}", 
                "applied_via": "nivel_a"
            }
        
    def get_table_data(self, table_name: str, max_rows: int = 1000) -> Optional[pd.DataFrame]:
        """
        Ejecuta una consulta EVALUATE TOPN y devuelve un DataFrame con los datos de Power BI.
        Requiere ADOMD.NET que se implementará en una fase posterior.
        """
        if not self.connected:
            return None
        return pd.DataFrame()
