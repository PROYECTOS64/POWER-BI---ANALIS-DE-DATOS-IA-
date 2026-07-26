#!/usr/bin/env python3
"""
PBI-Copiloto — Punto de entrada principal.
Ejecuta: python run.py
"""
import subprocess
import sys
import os
from pathlib import Path

def main():
    # Asegurar que estamos en el directorio del proyecto
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    # Verificar .env
    if not Path(".env").exists():
        print("⚠️  Archivo .env no encontrado.")
        print("   Copia .env.example → .env y agrega tu GEMINI_API_KEY")
        sys.exit(1)
    
    # Lanzar Streamlit
    print("[INFO] Iniciando PBI-Copiloto...")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "ui/app.py",
        "--server.port=8501",
        "--server.headless=false",
        "--browser.gatherUsageStats=false"
    ])

if __name__ == "__main__":
    main()
