variable "aws_region" {
  type    = string
  default = "ap-south-2"
}
variable "project_name" {
  type    = string
  default = "waypoint-travel"
}
variable "github_owner" {
  type        = string
  description = "GitHub username or organization that owns the repository"
}
variable "github_repo" {
  type        = string
  description = "Repository name, without owner"
}
variable "github_branch" {
  type    = string
  default = "main"
}
variable "kubernetes_version" {
  type    = string
  default = "1.34"
}
variable "node_instance_types" {
  type    = list(string)
  default = ["m7i-flex.large"]
}
variable "desired_nodes" {
  type    = number
  default = 2
}
variable "min_nodes" {
  type    = number
  default = 1
}
variable "max_nodes" {
  type    = number
  default = 3
}
variable "create_github_oidc_provider" {
  type        = bool
  default     = true
  description = "Create the GitHub OIDC provider. Set false when this AWS account already has one."
}
variable "github_oidc_provider_arn" {
  type        = string
  default     = ""
  description = "Existing GitHub OIDC provider ARN, required when create_github_oidc_provider is false."
}
