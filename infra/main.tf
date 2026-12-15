terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  # bucket, key y region los pasa configurar.ps1 con -backend-config
  backend "s3" {
    use_lockfile = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Proyecto = "fabrica" }
  }
}

data "aws_caller_identity" "yo" {}

locals {
  dominio = coalesce(var.dominio, "${replace(aws_eip.servidor.public_ip, ".", "-")}.sslip.io")
  oidc    = "token.actions.githubusercontent.com"
}

# --- Red: una subred pública ----------------------------------------------------------------

resource "aws_vpc" "red" {
  cidr_block           = "10.40.0.0/16"
  enable_dns_hostnames = true
  tags                 = { Name = "fabrica" }
}

resource "aws_internet_gateway" "salida" {
  vpc_id = aws_vpc.red.id
}

resource "aws_subnet" "publica" {
  vpc_id     = aws_vpc.red.id
  cidr_block = "10.40.1.0/24"
  tags       = { Name = "fabrica-publica" }
}

resource "aws_route_table" "publica" {
  vpc_id = aws_vpc.red.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.salida.id
  }
}

resource "aws_route_table_association" "publica" {
  subnet_id      = aws_subnet.publica.id
  route_table_id = aws_route_table.publica.id
}

# Solo entra HTTP. No hay puerto 22: las órdenes llegan por SSM, que es tráfico de salida.
resource "aws_security_group" "web" {
  name        = "fabrica-web"
  description = "HTTP publico"
  vpc_id      = aws_vpc.red.id
}

resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_egress_rule" "todo" {
  security_group_id = aws_security_group.web.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

# --- Imágenes -------------------------------------------------------------------------------

resource "aws_ecr_repository" "apps" {
  name                 = "fabrica-apps"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true
}

resource "aws_ecr_lifecycle_policy" "apps" {
  repository = aws_ecr_repository.apps.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Conservar las 20 imagenes mas recientes"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 20 }
      action       = { type = "expire" }
    }]
  })
}

# --- Servidor EC2 ---------------------------------------------------------------------------

data "aws_ssm_parameter" "ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

resource "aws_iam_role" "servidor" {
  name = "fabrica-servidor"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ec2.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.servidor.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "servidor_ecr" {
  name = "descargar-imagenes"
  role = aws_iam_role.servidor.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
      {
        Effect   = "Allow"
        Action   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"]
        Resource = aws_ecr_repository.apps.arn
      },
    ]
  })
}

resource "aws_iam_instance_profile" "servidor" {
  name = "fabrica-servidor"
  role = aws_iam_role.servidor.name
}

resource "aws_instance" "servidor" {
  ami                         = data.aws_ssm_parameter.ami.value
  instance_type               = var.tipo_instancia
  subnet_id                   = aws_subnet.publica.id
  vpc_security_group_ids      = [aws_security_group.web.id]
  iam_instance_profile        = aws_iam_instance_profile.servidor.name
  associate_public_ip_address = true # salida a internet mientras se asocia la IP fija
  user_data                   = replace(file("${path.module}/servidor.sh"), "\r\n", "\n")

  # Con un solo salto, los contenedores no alcanzan las credenciales del servidor.
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type = "gp3"
    volume_size = 20
    encrypted   = true
  }

  tags       = { Name = "fabrica" }
  depends_on = [aws_route_table_association.publica, aws_vpc_security_group_egress_rule.todo]

  # Una AMI nueva no debe recrear el servidor: se perderían las apps y sus datos.
  # associate_public_ip_address cambia solo al asociar la IP fija.
  lifecycle {
    ignore_changes = [ami, user_data, associate_public_ip_address]
  }
}

resource "aws_eip" "servidor" {
  domain     = "vpc"
  tags       = { Name = "fabrica" }
  depends_on = [aws_internet_gateway.salida]
}

resource "aws_eip_association" "servidor" {
  instance_id   = aws_instance.servidor.id
  allocation_id = aws_eip.servidor.id
}

# --- Despliegue: el único comando que GitHub puede ejecutar en el servidor --------------------

resource "aws_ssm_document" "gestionar" {
  name            = "fabrica-gestionar-app"
  document_type   = "Command"
  document_format = "JSON"
  content = jsonencode({
    schemaVersion = "2.2"
    description   = "Despliega o retira una aplicacion de la fabrica"
    parameters = {
      Accion   = { type = "String", allowedValues = ["desplegar", "retirar"] }
      App      = { type = "String", allowedPattern = "^[a-z][a-z0-9-]{1,40}$" }
      Etiqueta = { type = "String", default = "ninguna", allowedPattern = "^[a-z0-9-]{1,60}$" }
    }
    mainSteps = [{
      action = "aws:runShellScript"
      name   = "gestionar"
      inputs = {
        timeoutSeconds = "420"
        runCommand = concat(
          [
            "#!/bin/bash",
            "REGION='${var.region}'",
            "REPOSITORIO='${aws_ecr_repository.apps.repository_url}'",
            "DOMINIO='${local.dominio}'",
            "MAX_APPS='${var.max_apps}'",
          ],
          split("\n", replace(file("${path.module}/gestionar.sh"), "\r\n", "\n")),
        )
      }
    }]
  })
}

# --- Identidad de GitHub Actions (OIDC, sin access keys) --------------------------------------

resource "aws_iam_openid_connect_provider" "github" {
  count          = var.crear_proveedor_oidc ? 1 : 0
  url            = "https://${local.oidc}"
  client_id_list = ["sts.amazonaws.com"]
}

resource "aws_iam_role" "github" {
  name = "fabrica-github"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = "arn:aws:iam::${data.aws_caller_identity.yo.account_id}:oidc-provider/${local.oidc}" }
      Condition = {
        StringEquals = {
          "${local.oidc}:aud" = "sts.amazonaws.com"
          "${local.oidc}:sub" = "${var.sujeto_oidc}:ref:refs/heads/main"
        }
      }
    }]
  })
  depends_on = [aws_iam_openid_connect_provider.github]
}

resource "aws_iam_role_policy" "github" {
  name = "desplegar"
  role = aws_iam_role.github.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
      {
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer",
          "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage",
        ]
        Resource = aws_ecr_repository.apps.arn
      },
      {
        Effect   = "Allow"
        Action   = "ssm:SendCommand"
        Resource = [aws_ssm_document.gestionar.arn, aws_instance.servidor.arn]
      },
      # Esta acción no admite restringirse por recurso.
      { Effect = "Allow", Action = "ssm:GetCommandInvocation", Resource = "*" },
    ]
  })
}
