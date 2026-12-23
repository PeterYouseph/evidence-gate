variable "project_name" {
  type        = string
  description = "Prefix for all AWS resources."
  default     = "evidence-gate"
}

variable "environment" {
  type        = string
  description = "Deployment environment (dev, staging, prod)."
  default     = "prod"
}

variable "aws_region" {
  type        = string
  description = "Target AWS region."
  default     = "us-east-1"
}

variable "container_image" {
  type        = string
  description = "OCI image URI for the EvidenceGate FastAPI service."
  default     = "ghcr.io/peteryouseph/evidence-gate:latest"
}

variable "db_instance_class" {
  type        = string
  description = "RDS PostgreSQL (pgvector) instance class."
  default     = "db.t4g.micro"
}
