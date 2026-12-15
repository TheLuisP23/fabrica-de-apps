<#
.SYNOPSIS
  Entrega funcionalidades en lenguaje natural y recibe la URL de la aplicación.
.EXAMPLE
  .\fabrica.ps1 funcionalidades.md
.EXAMPLE
  .\fabrica.ps1 -Funcionalidades 'Anotar tareas con fecha límite', 'Marcar una tarea como hecha'
.EXAMPLE
  .\fabrica.ps1 -Retirar gastos-12
#>
param(
  [Parameter(Position = 0)][string]$Archivo = 'funcionalidades.md',
  [string[]]$Funcionalidades,
  [string]$Retirar
)
$ErrorActionPreference = 'Stop'
$repo = gh repo view (git -C $PSScriptRoot remote get-url origin) --json nameWithOwner --jq .nameWithOwner
if (-not $repo) { throw 'Primero ejecuta .\configurar.ps1' }

function Iniciar([string[]]$argumentos) {
  $salida = gh workflow run @argumentos --repo $repo
  if ($LASTEXITCODE -ne 0) { throw 'GitHub no aceptó la ejecución' }
  if ("$salida" -notmatch 'runs/(\d+)') { throw "Iniciada, pero gh no devolvió su dirección (actualiza gh): $salida" }
  Write-Host "Progreso: https://github.com/$repo/actions/runs/$($Matches[1])"
  return $Matches[1]
}

if ($Retirar) {
  $id = Iniciar @('retirar.yml', '-f', "app=$Retirar")
  gh run watch $id --repo $repo --exit-status
  exit $LASTEXITCODE
}

$temporal = $null
if ($Funcionalidades) {
  $temporal = New-TemporaryFile
  [IO.File]::WriteAllLines($temporal.FullName, [string[]]($Funcionalidades | ForEach-Object { "- $_" }))
  $Archivo = $temporal.FullName
}
if (-not (Test-Path $Archivo)) { throw "No existe $Archivo" }
$titulo = Get-Content $Archivo -Encoding UTF8 | Where-Object { $_ -match '^#\s+\S' } | Select-Object -First 1
$titulo = if ($titulo) { $titulo -replace '^#\s+', '' } else { 'nueva app' }

$id = Iniciar @('fabrica.yml', '-f', "titulo=$titulo", '-F', "funcionalidades=@$((Resolve-Path $Archivo).Path)")
if ($temporal) { Remove-Item $temporal.FullName }
gh run watch $id --repo $repo --exit-status --interval 15
if ($LASTEXITCODE -ne 0) { throw "La fábrica se detuvo. El informe está en https://github.com/$repo/actions/runs/$id" }

$numero = gh run view $id --repo $repo --json number --jq .number
$app = gh api "repos/$repo/contents/apps" --jq '.[].name' | Where-Object { $_ -match "-$numero$" } | Select-Object -First 1
$url = gh api "repos/$repo/contents/apps/$app/URL.txt" -H 'Accept: application/vnd.github.raw+json'
Write-Host "`nTu aplicación está lista: $url" -ForegroundColor Green
