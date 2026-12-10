<#
.SYNOPSIS
    Script todo-en-uno para inicializar y ejecutar el Portal Corporativo en Windows.
    Crea el entorno virtual, instala dependencias, configura PostgreSQL (db_corporativa),
    aplica migraciones internas de Django y arranca el servidor de desarrollo.
#>

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== Portal Corporativo - Arranque Automatico (Windows) ===" -ForegroundColor Cyan

# 1. Verificar Python 3.12
$pythonCmd = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    try {
        $ver = & py -3.12 --version 2>$null
        if ($LASTEXITCODE -eq 0) { $pythonCmd = @("py", "-3.12") }
    } catch {}
}
if (-not $pythonCmd -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $pythonCmd = @("python")
}
if (-not $pythonCmd) {
    Write-Error "No se encontro Python 3.12 en el sistema. Instalalo desde python.org marcando 'Add Python to PATH'."
}

# 2. Crear entorno virtual e instalar dependencias
if (-not (Test-Path "venv\Scripts\python.exe")) {
    Write-Host "[1/4] Creando entorno virtual (venv)..." -ForegroundColor Yellow
    if ($pythonCmd.Count -eq 2) {
        & $pythonCmd[0] $pythonCmd[1] -m venv venv
    } else {
        & $pythonCmd[0] -m venv venv
    }
}

$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
$venvPip = Join-Path $PSScriptRoot "venv\Scripts\pip.exe"

Write-Host "[2/4] Instalando dependencias de requirements.txt..." -ForegroundColor Yellow
& $venvPip install -q -r requirements.txt

# 3. Buscar psql.exe en PATH o en Program Files\PostgreSQL
$psqlExe = (Get-Command psql -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
if (-not $psqlExe) {
    $psqlExe = Get-ChildItem "C:\Program Files\PostgreSQL\*\bin\psql.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        Select-Object -First 1 -ExpandProperty FullName
}

if (-not $psqlExe) {
    Write-Warning "No se encontro psql.exe. Asegurate de tener PostgreSQL instalado y la BD db_corporativa creada."
} else {
    Write-Host "[3/4] Verificando base de datos db_corporativa en PostgreSQL..." -ForegroundColor Yellow
    if (-not $env:PGPASSWORD) {
        Write-Host "Si PostgreSQL solicita clave, ingresa la contraseña del usuario 'postgres'." -ForegroundColor DarkGray
    }

    $roleExists = & $psqlExe -U postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='corp_app';" 2>$null
    if ($roleExists -ne "1") {
        & $psqlExe -U postgres -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
    }

    $dbExists = & $psqlExe -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='db_corporativa';" 2>$null
    if ($dbExists -ne "1") {
        & $psqlExe -U postgres -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
    }

    & $psqlExe -U postgres -d db_corporativa -f "database\01_schema.sql" | Out-Null
    & $psqlExe -U postgres -d db_corporativa -f "database\02_seed.sql" | Out-Null
}

# 4. Migrar tablas internas de Django (django_session, auth, etc.) y arrancar
Write-Host "[4/4] Aplicando migraciones internas de Django y arrancando servidor..." -ForegroundColor Yellow
& $venvPython manage.py migrate --noinput

Write-Host "`nServidor listo en http://127.0.0.1:8000/" -ForegroundColor Green
& $venvPython manage.py runserver
