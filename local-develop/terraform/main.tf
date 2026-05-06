provider "aws" {
  region                      = var.aws_region
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  skip_metadata_api_check     = true

  endpoints {
    sqs = "http://localhost:4566"
    sns = "http://localhost:4566"
    ssm = "http://localhost:4566"
  }
}

resource "aws_sns_topic" "webhook_topic" {
  name = "webhook-topic"
}

resource "aws_sqs_queue" "received_message_queue" {
  name = "received-message-queue"
}

resource "aws_sns_topic_subscription" "webhook_sqs_target" {
  topic_arn = aws_sns_topic.webhook_topic.arn
  protocol  = "sqs"
  endpoint  = aws_sqs_queue.received_message_queue.arn
}

# SSM Parameter to satisfy serverless.yml references natively
resource "aws_ssm_parameter" "received_message_queue_arn" {
  name  = "/project-m/dev/received_message_queue_arn"
  type  = "String"
  value = aws_sqs_queue.received_message_queue.arn
}
