<#
.SYNOPSIS
  Configuración única de la fábrica: repositorio, infraestructura en AWS, variables y credencial de Claude.
.DESCRIPTION
  Se puede volver a ejecutar: solo crea o cambia lo que falte. Terraform muestra el plan y pide "yes".
.EXAMPLE
  .\configurar.ps1
.EXAMPLE
  .\configurar.ps1 -SoloCredencial   # reemplaza el token de Claude y no toca nada más
#>
param(
  [string]$Repositorio = 'fabrica-de-apps',
  [string]$Region = 'us-east-2',
  [switch]$Publico,
  [switch]$SoloCredencial
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Paso($texto) { Write-Host "`n== $texto" -ForegroundColor Cyan }
function Comprobar($texto) { if ($LASTEXITCODE -ne 0) { throw "Falló: $texto" } }

function Guardar-Credencial($repo) {
  Write-Host '  Suscripción Claude Pro o Max: ejecuta "npx @anthropic-ai/claude-code setup-token" en otra ventana'
  Write-Host '  API key (pago por uso): créala en platform.claude.com'
  Write-Host '  COPIA la credencial, aunque ocupe varias líneas, y NO la pegues aquí.'
  # Se lee del portapapeles: pegada en la consola, cada salto de línea la partiría en dos.
  while ($true) {
    [void](Read-Host '  Con la credencial copiada, pulsa Enter')
    $valor = "$(Get-Clipboard -Raw)" -replace '\s', ''
    if ($valor -match '^sk-ant-(oat|api)\d\d-[\w-]{80,}$') { break }
    Write-Host '  El portapapeles no contiene una credencial completa (empieza por sk-ant-). Cópiala de nuevo.' -ForegroundColor Yellow
  }
  $nombre = if ($Matches[1] -eq 'api') { 'ANTHROPIC_API_KEY' } else { 'CLAUDE_CODE_OAUTH_TOKEN' }
  $OutputEncoding = [Text.Encoding]::ASCII
  $valor | gh secret set $nombre --repo $repo; Comprobar 'guardar el secreto'
  Set-Clipboard -Value ' '
}

Paso 'Herramientas y sesiones'
foreach ($h in 'git', 'gh', 'aws', 'terraform') {
  if (-not (Get-Command $h -ErrorAction SilentlyContinue)) { throw "Falta instalar $h" }
}
$usuario = gh api user --jq .login; Comprobar 'sesión de GitHub (gh auth login)'
$repo = "$usuario/$Repositorio"
if ($SoloCredencial) { Guardar-Credencial $repo; exit 0 }
$cuenta = aws sts get-caller-identity --query Account --output text; Comprobar 'sesión de AWS (aws configure)'
if (-not (git config user.email)) { throw 'Configura git: git config --global user.email "tu-correo"' }
Write-Host "GitHub: $repo   AWS: $cuenta ($Region)"

Paso 'Repositorio en GitHub'
if (-not (Test-Path .git)) { git init -q -b main; Comprobar 'git init' }
$existentes = gh repo list $usuario --limit 1000 --json name --jq '.[].name'; Comprobar 'listar repositorios'
if ($existentes -notcontains $Repositorio) {
  $visibilidad = if ($Publico) { '--public' } else { '--private' }
  gh repo create $repo $visibilidad --description 'Funcionalidades en lenguaje natural -> app desplegada en AWS'
  Comprobar 'crear el repositorio'
}
if ((git remote) -notcontains 'origin') { git remote add origin "https://github.com/$repo.git" }
gh label create nueva-app --repo $repo --color 0B6B55 --description 'Pedido para la fábrica' --force
Comprobar 'crear la etiqueta'
# Los repositorios nuevos incluyen ids numéricos en el "sub" de OIDC: se pregunta, no se supone.
$sujeto = gh api "repos/$repo/actions/oidc/customization/sub" --jq .sub_claim_prefix; Comprobar 'leer el sujeto OIDC'
if (-not $sujeto) { $sujeto = "repo:$repo" }

Paso 'Infraestructura en AWS (Terraform)'
$bucket = "fabrica-tfstate-$cuenta"
$buckets = (aws s3api list-buckets --query 'Buckets[].Name' --output text) -split '\s+'; Comprobar 'listar buckets'
if ($buckets -notcontains $bucket) {
  aws s3 mb "s3://$bucket" --region $Region; Comprobar 'crear el bucket del estado'
  aws s3api put-bucket-versioning --bucket $bucket --versioning-configuration Status=Enabled
  Comprobar 'versionar el bucket'
}
terraform '-chdir=infra' init -input=false -reconfigure "-backend-config=bucket=$bucket" '-backend-config=key=fabrica.tfstate' "-backend-config=region=$Region"
Comprobar 'terraform init'
# El proveedor OIDC de GitHub es único por cuenta: se crea solo si no existe o si ya lo administra este estado.
$proveedores = aws iam list-open-id-connect-providers --query 'OpenIDConnectProviderList[].Arn' --output text
$propio = (terraform '-chdir=infra' state list) -match 'openid_connect_provider'
$crearOidc = if ($propio -or ("$proveedores" -notmatch 'token\.actions\.githubusercontent\.com')) { 'true' } else { 'false' }
terraform '-chdir=infra' apply "-var=region=$Region" "-var=sujeto_oidc=$sujeto" "-var=crear_proveedor_oidc=$crearOidc"
Comprobar 'terraform apply'

Paso 'Variables del repositorio'
$s = terraform '-chdir=infra' output -json | ConvertFrom-Json
$variables = [ordered]@{
  AWS_REGION      = $Region
  AWS_ROL         = $s.rol_github.value
  ECR_REPOSITORIO = $s.repositorio_ecr.value
  EC2_INSTANCIA   = $s.instancia.value
  SSM_DOCUMENTO   = $s.documento_ssm.value
  FABRICA_DOMINIO = $s.dominio.value
}
foreach ($v in $variables.GetEnumerator()) {
  gh variable set $v.Key --repo $repo --body $v.Value; Comprobar "variable $($v.Key)"
}

Paso 'Credencial de Claude'
$secretos = gh secret list --repo $repo --json name --jq '.[].name'
if (($secretos -contains 'CLAUDE_CODE_OAUTH_TOKEN') -or ($secretos -contains 'ANTHROPIC_API_KEY')) {
  Write-Host 'Ya está guardada.'
} else {
  Guardar-Credencial $repo
}

Paso 'Subir el código'
git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -q -m 'Actualiza la fábrica de aplicaciones'; Comprobar 'git commit' }
# La fábrica guarda cada app en el repositorio: se integra eso antes de subir.
if (git ls-remote --heads origin main) { git pull -q --rebase origin main; Comprobar 'git pull' }
git push -q -u origin HEAD:main; Comprobar 'git push'

Write-Host "`nLista. Servidor: http://$($s.ip.value)" -ForegroundColor Green
Write-Host 'Pide tu primera aplicación:  .\fabrica.ps1 ejemplos\gastos\funcionalidades.md'
