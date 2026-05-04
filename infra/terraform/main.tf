provider "aws" {
  region = var.aws_region
}

# --- 1. NETWORKING ---
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags = {
    Name        = "${var.project}-vpc-${var.stage}"
    Environment = var.stage
  }
}

resource "aws_subnet" "private" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.1.0/24"
  availability_zone = "${var.aws_region}a"
  tags = {
    Name        = "${var.project}-private-${var.stage}"
    Environment = var.stage
  }
}

resource "aws_security_group" "lambda_sg" {
  name        = "lambda-processor-sg-${var.stage}"
  vpc_id      = aws_vpc.main.id
  description = "Security group for processing lambdas accessing RDS"
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# --- 2. API GATEWAY ---
resource "aws_apigatewayv2_api" "http_api" {
  name          = "${var.project}-api-${var.stage}"
  protocol_type = "HTTP"
}

# --- 3. QUEUES & TOPICS ---
resource "aws_sns_topic" "webhook_events" {
  name = "webhook-events-topic-${var.stage}"
}

resource "aws_sqs_queue" "message_processor_queue" {
  name                       = "message-processor-queue-${var.stage}"
  visibility_timeout_seconds = 180 # Should be >= lambda timeout
}

# Allow SNS to publish to SQS
resource "aws_sqs_queue_policy" "sns_to_sqs_policy" {
  queue_url = aws_sqs_queue.message_processor_queue.id
  policy    = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = "*"
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.message_processor_queue.arn
        Condition = {
          ArnEquals = {
            "aws:SourceArn" = aws_sns_topic.webhook_events.arn
          }
        }
      }
    ]
  })
}

resource "aws_sns_topic_subscription" "queue_target" {
  topic_arn = aws_sns_topic.webhook_events.arn
  protocol  = "sqs"
  endpoint  = aws_sqs_queue.message_processor_queue.arn
}

# --- 4. SSM EXPORTS FOR SERVERLESS FRAMEWORK ---
resource "aws_ssm_parameter" "private_subnet" {
  name  = "/${var.project}/${var.stage}/subnets/private"
  type  = "String"
  value = aws_subnet.private.id
}

resource "aws_ssm_parameter" "security_groups" {
  name  = "/${var.project}/${var.stage}/security_groups"
  type  = "String"
  value = aws_security_group.lambda_sg.id
}

resource "aws_ssm_parameter" "api_gateway_id" {
  name  = "/${var.project}/${var.stage}/api_gateway_id"
  type  = "String"
  value = aws_apigatewayv2_api.http_api.id
}

resource "aws_ssm_parameter" "message_queue_arn" {
  name  = "/${var.project}/${var.stage}/received_message_queue_arn"
  type  = "String"
  value = aws_sqs_queue.message_processor_queue.arn
}
