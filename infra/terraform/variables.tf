variable "aws_region" {
  description = "AWS Region defining where resources are deployed"
  type        = string
  default     = "us-east-1"
}

variable "stage" {
  description = "Application deployment stage (e.g., dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project" {
  description = "Project name"
  type        = string
  default     = "project-m"
}