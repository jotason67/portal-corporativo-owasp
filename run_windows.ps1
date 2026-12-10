<#
.SYNOPSIS
    Script todo-en-uno para inicializar y ejecutar el Portal Corporativo en Windows.
    Crea el entorno virtual, instala dependencias, configura PostgreSQL (db_corporativa),
    aplica migraciones internas de Django y arranca el servidor de desarrollo.
#>

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== Portal Corporativo - Arranque Automatico (Windows) ===" -ForegroundColor Cyan

# 1. Localizar Python 3.12 real (evitando el alias de Microsoft Store en WindowsApps)
$pythonExe = $null
$pythonArgs = @()

if (Get-Command py -ErrorAction SilentlyContinue) {
    try {
        & py -3.12 --version *> $null
        if ($LASTEXITCODE -eq 0) {
            $pythonExe = "py"
            $pythonArgs = @("-3.12")
        }
    } catch {}
}

if (-not $pythonExe) {
    $candidatos = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "C:\Program Files\Python312\python.exe",
        "C:\Python312\python.exe"
    )
    foreach ($ruta in $candidatos) {
        if (Test-Path $ruta) {
            $pythonExe = $ruta
            break
        }
    }
}

if (-not $pythonExe) {
    $cmdPython = Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
    if ($cmdPython -and ($cmdPython -notlike "*WindowsApps*")) {
        $pythonExe = $cmdPython
    }
}

if (-not $pythonExe) {
    Write-Error "No se encontro Python 3.12 en el sistema. Instalalo desde python.org marcando 'Add Python to PATH'."
}

Write-Host "Usando Python: $pythonExe $($pythonArgs -join ' ')" -ForegroundColor DarkGray

# 2. Crear entorno virtual e instalar dependencias
$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    if (Test-Path "venv") {
        Remove-Item -Recurse -Force "venv"
    }
    Write-Host "[1/4] Creando entorno virtual (venv)..." -ForegroundColor Yellow
    & $pythonExe @pythonArgs -m venv venv
}

if (-not (Test-Path $venvPython)) {
    Write-Error "No se pudo crear el entorno virtual en venv\Scripts\python.exe."
}

& $venvPython -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    & $venvPython -m ensurepip --upgrade
}

Write-Host "[2/4] Instalando dependencias de requirements.txt..." -ForegroundColor Yellow
& $venvPython -m pip install -q -r requirements.txt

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

    # Primero probar si corp_app ya puede conectarse a db_corporativa sin pedir clave de postgres
    $prevErrorPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $env:PGPASSWORD = "CorpLab2026!"
    & $psqlExe -h 127.0.0.1 -U corp_app -d db_corporativa -tAc "SELECT 1 FROM roles LIMIT 1;" *> $null
    $corpReady = ($LASTEXITCODE -eq 0)

    if (-not $corpReady) {
        $secPass = Read-Host "Ingresa la contraseña del usuario 'postgres' de tu PostgreSQL" -AsSecureString
        $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secPass)
        $env:PGPASSWORD = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)

        $roleExists = & $psqlExe -h 127.0.0.1 -U postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='corp_app';" 2>$null
        if ($LASTEXITCODE -ne 0) {
            $env:PGPASSWORD = $null
            $ErrorActionPreference = $prevErrorPref
            Write-Error "No se pudo autenticar como 'postgres' en 127.0.0.1:5432. Verifica la contraseña de postgres o crea la BD manualmente desde pgAdmin 4."
        }

        if ($roleExists -ne "1") {
            & $psqlExe -h 127.0.0.1 -U postgres -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
        }

        $dbExists = & $psqlExe -h 127.0.0.1 -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='db_corporativa';" 2>$null
        if ($dbExists -ne "1") {
            & $psqlExe -h 127.0.0.1 -U postgres -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
        }

        & $psqlExe -h 127.0.0.1 -U postgres -d db_corporativa -f "database\01_schema.sql" | Out-Null
        & $psqlExe -h 127.0.0.1 -U postgres -d db_corporativa -f "database\02_seed.sql" | Out-Null
    } else {
        Write-Host "Base de datos db_corporativa lista y accesible con corp_app." -ForegroundColor DarkGray
    }

    $env:PGPASSWORD = $null
    $ErrorActionPreference = $prevErrorPref
}

# 4. Migrar tablas internas de Django (django_session, auth, etc.) y arrancar
Write-Host "[4/4] Aplicando migraciones internas de Django y arrancando servidor..." -ForegroundColor Yellow
& $venvPython manage.py migrate --noinput

Write-Host "`nServidor listo en http://127.0.0.1:8000/" -ForegroundColor Green
& $venvPython manage.py runserver
