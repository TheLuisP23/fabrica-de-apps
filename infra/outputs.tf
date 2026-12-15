output "dominio" { value = local.dominio }
output "ip" { value = aws_eip.servidor.public_ip }
output "instancia" { value = aws_instance.servidor.id }
output "repositorio_ecr" { value = aws_ecr_repository.apps.repository_url }
output "rol_github" { value = aws_iam_role.github.arn }
output "documento_ssm" { value = aws_ssm_document.gestionar.name }
