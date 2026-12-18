# Levanta el backend local contra la rama de Neon `pruebas-multitenant` (nunca contra producción).
#
# Uso, desde Ec-backend:   ./scripts/levantar_pruebas.ps1
# Opcional:                ./scripts/levantar_pruebas.ps1 -Recarga     (con --reload)
#
# Sin esto, `uvicorn` usa la DATABASE_URL de .env, que es PRODUCCIÓN: el código con migraciones aún no
# aplicadas allí falla (p. ej. `column clientes.altura_cm does not exist` tras 0024).
param([switch]$Recarga)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

$linea = Select-String -Path .env -Pattern '^DATABASE_URL_PRUEBAS_APP=(.*)$'
if (-not $linea) {
    Write-Error 'Falta DATABASE_URL_PRUEBAS_APP en Ec-backend/.env.'
}
$env:DATABASE_URL = $linea.Matches.Groups[1].Value.Trim().Trim('"')

Write-Host 'Backend contra pruebas-multitenant en http://0.0.0.0:8000 (Ctrl+C para salir)' -ForegroundColor Green
$argumentos = @('-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000')
if ($Recarga) { $argumentos += '--reload' }
& ./.venv/Scripts/python.exe @argumentos
