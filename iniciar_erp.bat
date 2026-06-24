@echo off
TITLE OTD ERP - SISTEMA DE OPERACIONES
:: Se ubica en la carpeta del ERP
cd /d "%~dp0..\ERP"

echo --- DIAGNOSTICO DE ARRANQUE ---
echo Carpeta actual: "%CD%"

:: Verifica si el archivo existe
if exist "otd_erp.py" (
    echo [OK] Archivo otd_erp.py ENCONTRADO.
    echo Iniciando sistema en puerto 8502...
    echo -----------------------------------
    python -m streamlit run otd_erp.py --server.port 8502 --server.runOnSave false
) else (
    color 4F
    echo [ERROR FATAL] NO ENCUENTRO EL ARCHIVO otd_erp.py en "%CD%"
    echo.
    pause
)
