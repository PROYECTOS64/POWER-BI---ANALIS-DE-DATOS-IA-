import json
from pathlib import Path
from typing import List, Dict

# Configuración
PROJECT_ROOT = Path(__file__).parent.parent
PREFERENCES_FILE = PROJECT_ROOT / "data" / "user_preferences.json"

def load_user_preferences() -> dict:
    if PREFERENCES_FILE.exists():
        try:
            with open(PREFERENCES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_user_preferences(prefs: dict):
    PREFERENCES_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(PREFERENCES_FILE, "w", encoding="utf-8") as f:
        json.dump(prefs, f, indent=4)

def get_effective_cascade(settings: dict) -> List[Dict]:
    """
    Retorna la cascada efectiva de proveedores respetando la prioridad:
      user_preferences.json (escrito por UI) > settings.yaml (por defecto del repo)

    Usar esta función en llm_router y usage_counter garantiza que ambos
    lean exactamente la misma fuente de verdad y nunca se desincronicen.

    Un proveedor que no aparece en ningún lado se considera deshabilitado
    (sin margen de gasto por defecto).
    """
    prefs = load_user_preferences()
    base_cascade = settings.get("llm", {}).get("cascade", [])
    if "cascade" not in prefs:
        return base_cascade
    
    # Merge preferences over base_cascade
    user_cascade = prefs["cascade"]
    user_providers = {c.get("provider"): c for c in user_cascade if c.get("provider")}
    
    merged = []
    # Primero agregar todos los del user (respetando su orden)
    for c in user_cascade:
        if c.get("provider"):
            merged.append(c)
            
    # Luego agregar los que estaban en base_cascade pero no en user_cascade
    for c in base_cascade:
        provider = c.get("provider")
        if provider and provider not in user_providers:
            merged.append(c)
            
    return merged

def get_provider_cascade_config(provider: str, settings: dict) -> Dict:
    """
    Retorna la configuración de cascada para un proveedor concreto.
    Si no está configurado en ningún lado, devuelve un dict con
    credit_limit_usd=0.0 y enabled=False (política de seguridad).
    """
    for entry in get_effective_cascade(settings):
        if entry.get("provider", "").lower() == provider.lower():
            return entry
    # Proveedor desconocido → deshabilitado por defecto (seguridad)
    return {"provider": provider, "credit_limit_usd": 0.0, "enabled": False}
