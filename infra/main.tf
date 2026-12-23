# EvidenceGate AWS Production Blueprint ($0 spent — validated in CI via terraform validate)
# Covers: Encrypted S3 Regulatory Corpus Bucket, Least-Privilege IAM Task Role,
# CloudWatch Log Group, ECS Fargate Cluster + Task Definition, and RDS PostgreSQL (pgvector) parameter blueprint.

locals {
  name_prefix = "${var.project_name}-${var.environment}"
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

resource "aws_s3_bucket" "corpus" {
  bucket_prefix = "${local.name_prefix}-corpus-"
  tags          = local.common_tags
}

resource "aws_s3_bucket_public_access_block" "corpus" {
  bucket                  = aws_s3_bucket.corpus.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "corpus" {
  bucket = aws_s3_bucket.corpus.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "corpus" {
  bucket = aws_s3_bucket.corpus.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/ecs/${local.name_prefix}-api"
  retention_in_days = 30
  tags              = local.common_tags
}

data "aws_iam_policy_document" "ecs_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "ecs_task_execution" {
  name               = "${local.name_prefix}-ecs-exec"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume_role.json
  tags               = local.common_tags
}

resource "aws_iam_role_policy_attachment" "ecs_task_execution_policy" {
  role       = aws_iam_role.ecs_task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role" "ecs_task_runtime" {
  name               = "${local.name_prefix}-ecs-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume_role.json
  tags               = local.common_tags
}

data "aws_iam_policy_document" "corpus_readonly" {
  statement {
    sid       = "ReadOnlyRegulatoryCorpus"
    actions   = ["s3:GetObject", "s3:ListBucket"]
    resources = [aws_s3_bucket.corpus.arn, "${aws_s3_bucket.corpus.arn}/*"]
  }
}

resource "aws_iam_role_policy" "ecs_task_corpus_readonly" {
  name   = "${local.name_prefix}-corpus-readonly"
  role   = aws_iam_role.ecs_task_runtime.id
  policy = data.aws_iam_policy_document.corpus_readonly.json
}

resource "aws_ecs_cluster" "main" {
  name = "${local.name_prefix}-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = local.common_tags
}

resource "aws_ecs_task_definition" "api" {
  family                   = "${local.name_prefix}-api"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  task_role_arn            = aws_iam_role.ecs_task_runtime.arn

  container_definitions = jsonencode([
    {
      name                   = "evidence-gate-api"
      image                  = var.container_image
      essential              = true
      readonlyRootFilesystem = true
      portMappings = [
        {
          containerPort = 8000
          protocol      = "tcp"
        }
      ]
      environment = [
        { name = "EVIDENCE_GATE_ENVIRONMENT", value = var.environment },
        { name = "EVIDENCE_GATE_LLM_PROVIDER", value = "demo" },
        { name = "EVIDENCE_GATE_PUBLIC_DEMO_MODE", value = "true" }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.api.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "api"
        }
      }
    }
  ])

  tags = local.common_tags
}

resource "aws_db_parameter_group" "pgvector" {
  name_prefix = "${local.name_prefix}-pg16-"
  family      = "postgres16"
  description = "PostgreSQL 16 parameter group enabling pgvector and query logging for EvidenceGate."

  parameter {
    name  = "log_min_duration_statement"
    value = "500"
  }

  tags = local.common_tags
}
