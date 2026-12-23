output "corpus_bucket_name" {
  description = "Encrypted S3 bucket storing regulatory Markdown/PDF source corpora."
  value       = aws_s3_bucket.corpus.bucket
}

output "ecs_cluster_arn" {
  description = "ECS Fargate cluster ARN hosting the EvidenceGate API."
  value       = aws_ecs_cluster.main.arn
}

output "ecs_task_role_arn" {
  description = "Least-privilege runtime IAM role ARN for ECS tasks."
  value       = aws_iam_role.ecs_task_runtime.arn
}
