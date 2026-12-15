<#
.SYNOPSIS
  Elimina de AWS el servidor, las aplicaciones y sus datos para dejar de pagar. Terraform pide confirmación.
.DESCRIPTION
  Conserva el repositorio de GitHub y el bucket del estado. Con .\configurar.ps1 se vuelve a crear todo.
#>
param([string]$Region = 'us-east-2')
Set-Location $PSScriptRoot
# El sujeto OIDC no influye al destruir, pero la variable es obligatoria.
terraform '-chdir=infra' destroy "-var=region=$Region" '-var=sujeto_oidc=repo:x/x'
exit $LASTEXITCODE
