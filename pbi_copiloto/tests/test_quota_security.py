"""
test_quota_security.py -- Verifica que UsageCounter lee los limites de credito
desde user_preferences.json (no desde settings.yaml), y que un proveedor sin
configuracion aparece como DESHABILITADO con remaining=0.0.

Ejecucion: python tests/test_quota_security.py
"""
import sys
import json
import os
import shutil
import tempfile
from pathlib import Path

# Apuntar al root del proyecto
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.usage_counter import UsageCounter
import config.preferences as prefs_module


# Settings de referencia (simula settings.yaml)
SETTINGS_YAML_STUB = {
    "llm": {
        "cascade": [
            {"provider": "gemini",   "model": "gemini-1.5-flash", "enabled": True, "daily_request_limit": 1500},
            {"provider": "deepseek", "model": "deepseek-chat",     "enabled": True, "credit_limit_usd": 5.0},
            {"provider": "claude",   "model": "claude-3-haiku",    "enabled": True, "credit_limit_usd": 5.0},
            # OpenAI no esta en settings.yaml
        ]
    }
}


def make_counter(tmpdir, user_prefs_dict):
    """Helper: crea un UsageCounter con prefs temporales apuntando a tmpdir."""
    prefs_path = Path(tmpdir) / "user_preferences.json"
    prefs_path.write_text(json.dumps(user_prefs_dict), encoding="utf-8")
    prefs_module.PREFERENCES_FILE = prefs_path
    db_path = Path(tmpdir) / "test.db"
    return UsageCounter(str(db_path), SETTINGS_YAML_STUB)


# Test 1: user_preferences.json tiene prioridad sobre settings.yaml
def test_prefs_override_settings():
    tmpdir = tempfile.mkdtemp()
    original = prefs_module.PREFERENCES_FILE
    try:
        user_prefs = {
            "cascade": [
                {"provider": "gemini",   "enabled": True,  "daily_request_limit": 1500},
                {"provider": "deepseek", "enabled": True,  "credit_limit_usd": 0.0},  # usuario lo puso a $0
                {"provider": "claude",   "enabled": True,  "credit_limit_usd": 5.0},
            ]
        }
        counter = make_counter(tmpdir, user_prefs)
        quota = counter.get_remaining_quota("deepseek")

        assert quota["disabled"] is True, (
            "FALLO: deepseek deberia estar deshabilitado segun user_preferences.json, "
            f"pero disabled={quota['disabled']}. "
            "Probable causa: UsageCounter leyo credit_limit desde settings.yaml (5.0) en vez de prefs (0.0)."
        )
        assert quota["remaining_usd"] == 0.0, (
            f"FALLO: remaining_usd esperado 0.0, obtenido {quota['remaining_usd']}"
        )
        print("[OK] Test 1: user_preferences.json tiene prioridad sobre settings.yaml para credit_limit_usd.")
    finally:
        prefs_module.PREFERENCES_FILE = original
        shutil.rmtree(tmpdir, ignore_errors=True)


# Test 2: Proveedor no configurado en ningun lado -> deshabilitado por defecto
def test_unknown_provider_disabled():
    tmpdir = tempfile.mkdtemp()
    original = prefs_module.PREFERENCES_FILE
    try:
        # user_preferences.json vacio (recien clonado)
        counter = make_counter(tmpdir, {})
        quota = counter.get_remaining_quota("openai")

        assert quota["disabled"] is True, (
            "FALLO: openai deberia estar deshabilitado (sin configuracion en ningun lado), "
            f"pero disabled={quota['disabled']}. "
            "Probable causa: el else del router asigno un credit_limit por defecto > 0."
        )
        assert quota.get("remaining_usd", 0.0) == 0.0, (
            f"FALLO: remaining_usd deberia ser 0.0 para proveedor desconocido, obtenido {quota.get('remaining_usd')}"
        )
        print("[OK] Test 2: Proveedor no configurado -> disabled=True, remaining_usd=0.0 (sin gasto por defecto).")

        available = counter.is_quota_available("openai")
        assert available is False, f"FALLO: is_quota_available('openai') deberia ser False, obtenido {available}"
        print("[OK] Test 3: is_quota_available('openai') devuelve False correctamente.")
    finally:
        prefs_module.PREFERENCES_FILE = original
        shutil.rmtree(tmpdir, ignore_errors=True)


# Test 4: Gemini con daily_request_limit=0 en prefs -> deshabilitado
def test_gemini_zero_limit_disabled():
    tmpdir = tempfile.mkdtemp()
    original = prefs_module.PREFERENCES_FILE
    try:
        user_prefs = {
            "cascade": [
                {"provider": "gemini", "enabled": False, "daily_request_limit": 0},
            ]
        }
        counter = make_counter(tmpdir, user_prefs)
        quota = counter.get_remaining_quota("gemini")

        assert quota["disabled"] is True, (
            "FALLO: gemini con daily_request_limit=0 deberia estar deshabilitado, "
            f"pero disabled={quota['disabled']}."
        )
        print("[OK] Test 4: Gemini con daily_request_limit=0 -> disabled=True.")
    finally:
        prefs_module.PREFERENCES_FILE = original
        shutil.rmtree(tmpdir, ignore_errors=True)


# Runner
if __name__ == "__main__":
    failures = 0
    tests = [
        test_prefs_override_settings,
        test_unknown_provider_disabled,
        test_gemini_zero_limit_disabled,
    ]
    for t in tests:
        try:
            t()
        except AssertionError as e:
            print(f"[FAIL] {e}")
            failures += 1
        except Exception as e:
            import traceback
            print(f"[ERROR] {t.__name__}: {e}")
            traceback.print_exc()
            failures += 1

    if failures == 0:
        print("\n[PASS] Todos los tests de seguridad de cuotas pasaron.")
    else:
        print(f"\n[FAIL] {failures} test(s) fallaron.")
        sys.exit(1)
