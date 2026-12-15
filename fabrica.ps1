<#
.SYNOPSIS
  Entrega funcionalidades en lenguaje natural y recibe la URL de la aplicación.
.EXAMPLE
  .\fabrica.ps1 funcionalidades.md                       # crear una app nueva
.EXAMPLE
  .\fabrica.ps1 cambios.md -Modificar gastos-12          # cambiar una app: misma URL, mismos datos
.EXAMPLE
  .\fabrica.ps1 -Listar                                  # apps creadas y sus URL
.EXAMPLE
  .\fabrica.ps1 funcionalidades.md -SinEsperar           # iniciar y volver enseguida
  .\fabrica.ps1 -Estado 123456789                        # consultar esa ejecución
.EXAMPLE
  .\fabrica.ps1 -Retirar gastos-12                       # quitar una app del servidor
#>
param(
  [Parameter(Position = 0)][string]$Archivo = 'funcionalidades.md',
  [string[]]$Funcionalidades,
  [string]$Modificar,
  [string]$Retirar,
  [string]$Estado,
  [switch]$Listar,
  [switch]$SinEsperar
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if (-not (Test-Path (Join-Path $PSScriptRoot '.git'))) { throw 'Primero ejecuta .\configurar.ps1' }
$repo = gh repo view (git -C $PSScriptRoot remote get-url origin) --json nameWithOwner --jq .nameWithOwner
if (-not $repo) { throw 'No se pudo leer el repositorio. Revisa la sesión con: gh auth status' }

function Obtener-Apps {
  # La lista de archivos del repo en una sola consulta; vacía si todavía no hay ninguna app.
  $rutas = gh api "repos/$repo/git/trees/main?recursive=1" --jq '.tree[].path'
  if ($LASTEXITCODE -ne 0) { throw 'No se pudo leer el repositorio' }
  $rutas | Where-Object { $_ -match '^apps/([^/]+)/URL\.txt$' } | ForEach-Object { $_.Split('/')[1] }
}
function Obtener-Url($app) {
  gh api "repos/$repo/contents/apps/$app/URL.txt" -H 'Accept: application/vnd.github.raw+json'
}
function Iniciar([string[]]$argumentos) {
  $salida = gh workflow run @argumentos --repo $repo
  if ($LASTEXITCODE -ne 0) { throw 'GitHub no aceptó la ejecución' }
  if ("$salida" -notmatch 'runs/(\d+)') { throw "Iniciada, pero gh no devolvió su dirección (actualiza gh): $salida" }
  $numero = $Matches[1]
  Write-Host "Ejecución $numero - https://github.com/$repo/actions/runs/$numero"
  return $numero
}
function Leer-Ejecucion($id) {
  $datos = gh run view $id --repo $repo --json status,conclusion,number,displayTitle,workflowName,jobs
  if ($LASTEXITCODE -ne 0) { return $null }
  return $datos | ConvertFrom-Json
}
function Describir($e) {
  $partes = foreach ($t in $e.jobs) {
    $paso = $t.steps | Where-Object { $_.status -eq 'in_progress' } | Select-Object -First 1
    if ($t.conclusion) { "$($t.name): $($t.conclusion)" } elseif ($paso) { "$($t.name): $($paso.name)" } else { "$($t.name): $($t.status)" }
  }
  return $partes -join ' | '
}
function Esperar($id) {
  $ultimo = ''; $fallos = 0
  while ($true) {
    $e = Leer-Ejecucion $id
    if ($e) {
      $fallos = 0
      $texto = Describir $e
      if ($texto -ne $ultimo) { Write-Host "$(Get-Date -Format HH:mm:ss)  $texto"; $ultimo = $texto }
      if ($e.status -eq 'completed') { return $e }
    } elseif (++$fallos -ge 10) { throw "No se pudo consultar la ejecución $id. Sigue en GitHub; usa -Estado $id" }
    Start-Sleep -Seconds 15
  }
}
function Entregar($e, $id) {
  if ($e.conclusion -ne 'success') {
    Write-Host "RESULTADO: no se entregó ($($e.conclusion)). Informe: https://github.com/$repo/actions/runs/$id" -ForegroundColor Red
    exit 1
  }
  $app = Obtener-Apps | Where-Object { $_ -match "-$($e.number)`$" } | Select-Object -First 1
  if (-not $app -and $e.displayTitle -match 'modificar (\S+)$') { $app = $Matches[1] }
  if (-not $app) { throw 'La ejecución terminó bien, pero no se encontró la app. Usa -Listar' }
  Write-Host "RESULTADO: $app lista en $(Obtener-Url $app)" -ForegroundColor Green
}

if ($Listar) {
  $apps = @(Obtener-Apps)
  if (-not $apps) { Write-Host 'Todavía no hay aplicaciones.' }
  foreach ($a in $apps) { Write-Host "$a  $(Obtener-Url $a)" }
  exit 0
}
if ($Estado) {
  $e = Leer-Ejecucion $Estado
  if (-not $e) { throw "No existe la ejecución $Estado" }
  if ($e.workflowName -notlike 'F*brica*') { throw "La ejecución $Estado es de '$($e.workflowName)', no de la fábrica" }
  if ($e.status -eq 'completed') { Entregar $e $Estado } else { Write-Host "EN CURSO: $(Describir $e)" }
  exit 0
}
if ($Retirar) {
  $id = Iniciar @('retirar.yml', '-f', "app=$Retirar")
  $e = Esperar $id
  Write-Host "RESULTADO: retirar $Retirar - $($e.conclusion)"
  exit [int]($e.conclusion -ne 'success')
}

$temporal = $null
if ($Funcionalidades) {
  $temporal = New-TemporaryFile
  [IO.File]::WriteAllLines($temporal.FullName, [string[]]($Funcionalidades | ForEach-Object { "- $_" }))
  $Archivo = $temporal.FullName
}
if (-not (Test-Path $Archivo)) { throw "No existe $Archivo" }
$titulo = Get-Content $Archivo -Encoding UTF8 | Where-Object { $_ -match '^#\s+\S' } | Select-Object -First 1
$titulo = if ($titulo) { $titulo -replace '^#\s+', '' -replace '"', '' } else { 'nueva app' }
$argumentos = @('fabrica.yml', '-f', "titulo=$titulo", '-F', "funcionalidades=@$((Resolve-Path $Archivo).Path)")
if ($Modificar) {
  $apps = @(Obtener-Apps)
  if ($apps -notcontains $Modificar) { throw "No existe la app '$Modificar'. Hay: $($apps -join ', ')" }
  $argumentos += @('-f', "app=$Modificar")
}
$id = Iniciar $argumentos
if ($temporal) { Remove-Item $temporal.FullName }
if ($SinEsperar) { Write-Host "Consulta el resultado con: .\fabrica.ps1 -Estado $id"; exit 0 }
Entregar (Esperar $id) $id
