#!/bin/bash
echo "Configuring LocalStack SQS and SNS..."

# Create SNS Topic
awslocal sns create-topic --name webhook-topic

# Create SQS Queue
awslocal sqs create-queue --queue-name received-message-queue

# Subscribe SQS to SNS (so published messages flow into the queue)
awslocal sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:000000000000:webhook-topic \
  --protocol sqs \
  --notification-endpoint arn:aws:sqs:us-east-1:000000000000:received-message-queue

echo "LocalStack AWS resources created."
