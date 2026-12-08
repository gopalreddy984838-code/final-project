output "aws_region" {
  value = var.aws_region
}
output "cluster_name" {
  value = aws_eks_cluster.this.name
}
output "cluster_endpoint" {
  value = aws_eks_cluster.this.endpoint
}
output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}
output "backend_ecr_repository_url" {
  value = aws_ecr_repository.images["${var.project_name}-backend"].repository_url
}
output "frontend_ecr_repository_url" {
  value = aws_ecr_repository.images["${var.project_name}-frontend"].repository_url
}
output "ecr_registry" {
  value = split("/", aws_ecr_repository.images["${var.project_name}-backend"].repository_url)[0]
}
