output "sqs_queue_url" {
  value = aws_sqs_queue.received_message_queue.url
}

output "sqs_queue_arn" {
  value = aws_sqs_queue.received_message_queue.arn
}

output "sns_topic_arn" {
  value = aws_sns_topic.webhook_topic.arn
}
