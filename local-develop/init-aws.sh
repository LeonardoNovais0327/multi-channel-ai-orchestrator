#!/bin/bash
echo "Configuring LocalStack SQS and SNS..."

# Create SNS Topics (if you use SNS to receive webhooks)
awslocal sns create-topic --name webhook-topic

# Create SQS Queues (which your messageProcessor Lambda consumes)
awslocal sqs create-queue --queue-name received-message-queue

echo "LocalStack AWS resources created."
