@echo off
REM PBI-Copiloto — Script de arranque rápido para Windows
REM Ejecutar haciendo doble clic en este archivo.

title PBI-Copiloto

echo.
echo  ============================================================
echo   PBI-Copiloto ^| Agente de IA para Power BI
echo  ============================================================
echo.

REM Verificar Python
if not exist "C:\Python311\python.exe" (
    echo [ERROR] Python no encontrado en C:\Python311\
    echo         Ejecuta el instalador de Python 3.11 primero.
    pause
    exit /b 1
)

REM Verificar .env
if not exist ".env" (
    echo [AVISO] Archivo .env no encontrado.
    echo         Copiando .env.example como .env...
    copy .env.example .env
    echo.
    echo  ^> Abre el archivo .env y agrega tu GEMINI_API_KEY
    echo  ^> Luego vuelve a ejecutar este script.
    echo.
    notepad .env
    pause
    exit /b 1
)

REM Verificar dependencias instaladas
C:\Python311\python.exe -c "import streamlit" 2>nul
if errorlevel 1 (
    echo [INFO] Instalando dependencias (primera vez, puede tardar varios minutos)...
    C:\Python311\python.exe -m pip install -r requirements.txt --quiet
)

REM Generar dataset de muestra si no existe
if not exist "data\sample\ventas.csv" (
    echo [INFO] Generando dataset de muestra...
    C:\Python311\python.exe data\generate_sample.py
)

REM Copiar .docx al directorio de conocimiento si existe
if exist "..\ANALISIS DE DATOS DE POWER BI.docx" (
    if not exist "data\knowledge" mkdir data\knowledge
    if not exist "data\knowledge\ANALISIS_DE_DATOS_DE_POWER_BI.docx" (
        echo [INFO] Copiando base de conocimiento...
        copy "..\ANALISIS DE DATOS DE POWER BI.docx" "data\knowledge\ANALISIS_DE_DATOS_DE_POWER_BI.docx"
    )
)

echo.
echo [OK] Iniciando PBI-Copiloto en http://localhost:8501
echo      Presiona Ctrl+C para detener.
echo.

C:\Python311\python.exe -m streamlit run ui/app.py ^
    --server.port=8501 ^
    --server.headless=false ^
    --browser.gatherUsageStats=false

pause
