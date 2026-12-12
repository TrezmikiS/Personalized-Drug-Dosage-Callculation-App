@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Klinik Doz Hesaplama Uygulaması

echo ================================================================
echo   Kişiselleştirilmiş İlaç Dozu Hesaplama Uygulaması (FE401)
echo ================================================================
echo.

cd /d "%~dp0"

:: Python yorumlayıcısını tespit et (venv veya sistem Python)
set "PYTHON_CMD="
if exist "%~dp0backend\venv\Scripts\python.exe" (
    set "PYTHON_CMD=%~dp0backend\venv\Scripts\python.exe"
) else if exist "%~dp0venv\Scripts\python.exe" (
    set "PYTHON_CMD=%~dp0venv\Scripts\python.exe"
) else if exist "%~dp0.venv\Scripts\python.exe" (
    set "PYTHON_CMD=%~dp0.venv\Scripts\python.exe"
) else (
    where python >nul 2>&1
    if !errorlevel! equ 0 (
        python -c "import sys" >nul 2>&1
        if !errorlevel! equ 0 set "PYTHON_CMD=python"
    )
)

if not defined PYTHON_CMD (
    where py >nul 2>&1
    if !errorlevel! equ 0 (
        py -3 -c "import sys" >nul 2>&1
        if !errorlevel! equ 0 set "PYTHON_CMD=py -3"
    )
)

if not defined PYTHON_CMD (
    echo [HATA] Python bulunamadı! Lütfen Python 3.10+ kurun veya backend\venv oluşturun.
    pause
    exit /b 1
)

:: Uvicorn kontrolü, eksikse bağımlılıkları kur
"%PYTHON_CMD%" -m uvicorn --version >nul 2>&1
if errorlevel 1 (
    echo [Bilgi] Backend bağımlılıkları kuruluyor...
    "%PYTHON_CMD%" -m pip install -r "%~dp0backend\requirements.txt"
    if errorlevel 1 (
        echo [HATA] Backend bağımlılıkları kurulamadı!
        pause
        exit /b 1
    )
)

echo [1/3] Backend (FastAPI) sunucusu başlatılıyor (http://127.0.0.1:8000)...
start "Pharmacy Backend (FastAPI)" cmd /k "cd /d "%~dp0" && "%PYTHON_CMD%" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000"

:: Node.js / npm kontrolü
where npm >nul 2>&1
if errorlevel 1 (
    echo [UYARI] Node.js / npm bulunamadı! Frontend başlatılamadı.
    echo         Lütfen Node.js kurun ve frontend klasöründe "npm install && npm run dev" çalıştırın.
) else (
    if not exist "%~dp0frontend\node_modules" (
        echo [Bilgi] Frontend bağımlılıkları ilk kez kuruluyor...
        pushd "%~dp0frontend"
        call npm install
        popd
    )
    echo [2/3] Frontend - React + Vite sunucusu başlatılıyor - Port 5173...
    start "Pharmacy Frontend (React)" cmd /k "cd /d "%~dp0frontend" && npm run dev"
)

echo [3/3] Backend sunucusunun hazır olması bekleniyor...
powershell -Command "for ($i=0; $i -lt 30; $i++) { try { $r = Invoke-RestMethod -Uri http://127.0.0.1:8000/health/db -TimeoutSec 2 -ErrorAction Stop; if ($r.status -eq 'healthy') { break } } catch { Start-Sleep -Milliseconds 500 } }" >nul 2>&1

:: Başlangıç dar terapötik ilaçlarını (Vankomisin, Digoksin, Lityum, Gentamisin) tohumla (seed)
powershell -Command "try { Invoke-RestMethod -Uri http://127.0.0.1:8000/api/seed-drugs -Method Post -ErrorAction SilentlyContinue } catch {}" >nul 2>&1

:: Tarayıcıyı otomatik olarak aç
start http://localhost:5173

echo.
echo ================================================================
echo  ✅ Uygulama başarıyla başlatıldı!
echo  🌐 Web Arayüzü : http://localhost:5173
echo  📚 API Docs    : http://127.0.0.1:8000/docs
echo.
echo  Pencereleri kapatarak uygulamayı dilediğiniz zaman durdurabilirsiniz.
echo ================================================================
echo.
pause
