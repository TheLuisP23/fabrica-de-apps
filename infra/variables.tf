variable "region" {
  type    = string
  default = "us-east-2"
}

variable "sujeto_oidc" {
  type        = string
  description = "Prefijo del claim sub del repo: gh api repos/DUENO/REPO/actions/oidc/customization/sub --jq .sub_claim_prefix"
  validation {
    condition     = can(regex("^repo:[^*?]+/[^*?]+$", var.sujeto_oidc))
    error_message = "Debe tener la forma repo:dueño/repositorio, sin comodines."
  }
}

variable "crear_proveedor_oidc" {
  type        = bool
  default     = false
  description = "true solo si la cuenta aún no tiene el proveedor OIDC de GitHub (es único por cuenta)"
}

variable "tipo_instancia" {
  type    = string
  default = "t3.small"
}

variable "max_apps" {
  type        = number
  default     = 5
  description = "Aplicaciones simultáneas en el servidor (cada una puede usar hasta 256 MB)"
}

variable "dominio" {
  type        = string
  default     = null
  description = "Dominio propio con un registro *.dominio hacia la IP. Sin él se usa sslip.io"
}
