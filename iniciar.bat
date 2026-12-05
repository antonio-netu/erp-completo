@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado. Instale Python 3.11 ou superior.
  pause
  exit /b 1
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo Python 3.11 ou superior e necessario.
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo Node.js/npm nao encontrado. Instale Node.js 20 ou superior.
  pause
  exit /b 1
)

node -e "process.exit(Number(process.versions.node.split('.')[0]) >= 20 ? 0 : 1)"
if errorlevel 1 (
  echo Node.js 20 ou superior e necessario.
  pause
  exit /b 1
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo Criando ambiente Python...
  python -m venv backend\.venv
)
echo Instalando/verificando dependencias do backend...
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 (
  echo Falha ao instalar dependencias Python.
  pause
  exit /b 1
)

if not exist "frontend\node_modules" (
  echo Instalando dependencias do frontend...
  cd frontend
  call npm install
  cd ..
)
if errorlevel 1 (
  echo Falha ao instalar dependencias Node.
  pause
  exit /b 1
)

if not exist "backend\data" mkdir backend\data
echo Iniciando ERP local...
start "ERP Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul
start "ERP Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 3 /nobreak >nul
start "" http://localhost:5173
echo.
echo ERP iniciado. Mantenha as duas janelas de terminal abertas enquanto utilizar.
echo Acesso neste computador: http://localhost:5173
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do for /f "tokens=* delims= " %%b in ("%%a") do echo Acesso em outros dispositivos: http://%%b:5173
echo DNS personalizado: http://portalizzabrands.local.com:5173 (veja o README para configurar)
echo Se outro dispositivo nao conectar, permita o Node.js no Firewall do Windows para redes privadas.
