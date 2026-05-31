# Envs
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=project_m
POSTGRES_LOCAL=localhost:5433
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
AWS_REGION=us-east-1

up:
	@echo "Iniciando containers..."
	POSTGRES_USER=$(POSTGRES_USER) POSTGRES_PASSWORD=$(POSTGRES_PASSWORD) POSTGRES_DB=$(POSTGRES_DB) POSTGRES_LOCAL=$(POSTGRES_LOCAL) docker compose up --build -d

down:
	docker compose down -v

migrate:
	@echo "Rodando db-migrate..."
	POSTGRES_USER=$(POSTGRES_USER) POSTGRES_PASSWORD=$(POSTGRES_PASSWORD) POSTGRES_DB=$(POSTGRES_DB) POSTGRES_LOCAL=$(POSTGRES_LOCAL) docker compose up --build db-migrate

init:
	@echo "Aguardando LocalStack iniciar..."
	@until curl -s http://localhost:4566/_localstack/health | grep -q '"services"'; do \
		echo "Aguardando LocalStack..."; \
		sleep 2; \
	done
	cd terraform && AWS_PROFILE= terraform init -reconfigure

apply:
	@echo "Aplicando todos os recursos Terraform..."
	cd terraform && AWS_PROFILE= terraform apply -auto-approve

generate-env:
	@echo "Gerando ou atualizando arquivo .env com outputs do Terraform..."
	@echo "RECIEVE_MESSAGE_SNS_TOPIC_ARN=$$(cd terraform && AWS_PROFILE= terraform output -raw sns_topic_arn)" > ../src/chatbot/.env
	@echo "SQS_QUEUE_URL=$$(cd terraform && AWS_PROFILE= terraform output -raw sqs_queue_url)" >> ../src/chatbot/.env
	@echo "SQS_QUEUE_ARN=$$(cd terraform && AWS_PROFILE= terraform output -raw sqs_queue_arn)" >> ../src/chatbot/.env
	@echo "AWS_ACCESS_KEY_ID=$(AWS_ACCESS_KEY_ID)" >> ../src/chatbot/.env
	@echo "AWS_SECRET_ACCESS_KEY=$(AWS_SECRET_ACCESS_KEY)" >> ../src/chatbot/.env
	@echo "AWS_REGION=$(AWS_REGION)" >> ../src/chatbot/.env
	@echo "POSTGRES_USER=$(POSTGRES_USER)" >> ../src/chatbot/.env
	@echo "POSTGRES_PASSWORD=$(POSTGRES_PASSWORD)" >> ../src/chatbot/.env
	@echo "POSTGRES_DB=$(POSTGRES_DB)" >> ../src/chatbot/.env
	@echo "DATABASE_URL=postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@$(POSTGRES_LOCAL)/$(POSTGRES_DB)" >> ../src/chatbot/.env
	@echo "AWS_ENDPOINT_URL=http://localhost:4566" >> ../src/chatbot/.env
	@echo "Arquivo .env gerado com sucesso em src/chatbot/.env."

serverless-offline:
	@echo "Iniciando serverless offline..."
	cd ../src/chatbot && npm install
	@echo "Instalando dependencias do python na .venv..."
	cd .. && . .venv/bin/activate && pip install -r requirements.txt
	cd ../src/chatbot && . ../../.venv/bin/activate && PYTHONPATH=../.. npm run start:offline

run: up init apply generate-env
run-test: run serverless-offline
restart: down run-test

rebuild-mcp:
	@echo "Rebuildando container mcp-server..."
	docker compose up --build -d mcp-server

.PHONY: up down init apply generate-env serverless-offline run run-test restart migrate rebuild-mcp

