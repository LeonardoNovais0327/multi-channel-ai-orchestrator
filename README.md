# Project M

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![AWS Serverless](https://img.shields.io/badge/AWS-Serverless-FF9900?logo=amazonaws&logoColor=white)](https://aws.amazon.com/serverless/)
[![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC?logo=terraform&logoColor=white)](https://www.terraform.io/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![MCP](https://img.shields.io/badge/Tools-MCP-111827)](https://modelcontextprotocol.io/)

Project M is an event-driven backend for AI agents on AWS. It receives messages from multiple channels, orchestrates models through LiteLLM, calls remote MCP tools, and stores state in PostgreSQL.

## Key Features

- **Event-driven ingestion**: The API Gateway receives webhooks and publishes events to SNS and SQS with `ReportBatchItemFailures` for batch retries.
- **Composable middleware pipeline**: The message processor runs 10 async middleware stages in sequence to parse, enrich, generate, validate, and send replies.
- **Multi-provider LLM routing**: The AI engine uses LiteLLM so that each tenant instance can configure its own model.
- **Remote MCP tool execution**: The MCP registry connects to external servers over Streamable HTTP and runs up to 5 tool rounds.
- **Structured memory frames**: The memory client combines master prompts, injection guardrails, recent chat history, and JSONB context frames for users and chats.
- **Channel-scoped identity resolution**: The database layer maps channel-specific IDs to unified `contacts` records through `contacts_identities`.
- **Local cloud parity**: Terraform, LocalStack, Docker Compose, and Alembic run the full AWS and PostgreSQL stack on one machine.

## Architecture

The system separates webhook ingestion from AI execution so that slow model responses do not block incoming webhooks.

```mermaid
flowchart LR
    Channels["Messaging Channels (Instagram, WebSocket)"] --> APIGW["AWS API Gateway"]
    APIGW --> Listeners["Lambda Listeners"]
    Listeners --> PG[("PostgreSQL")]
    Listeners --> SNS["AWS SNS Topic"]
    SNS --> SQS["AWS SQS Queue"]
    SQS --> Processor["Message Processor Lambda"]
    Processor --> Pipeline["10-Stage Middleware Pipeline"]
    Pipeline --> LiteLLM["LiteLLM (OpenAI, Gemini, Anthropic)"]
    Pipeline --> MCP["Remote MCP Servers (Streamable HTTP)"]
    Pipeline --> PG
    Pipeline --> Providers["Channel Providers (Meta Graph API, Relay)"]
```

## Middleware Pipeline

The processor in `src/chatbot/handlers/messageProcessor.py` runs the composed pipeline from `src/chatbot/middlewares/config.py` for each SQS record.

| Stage | Module | Responsibility |
| --- | --- | --- |
| 1 | `m10_parseMessage` | It parses the SQS and SNS envelope into a `Message` model. |
| 2 | `m20_identifyChannel` | It loads the `Channel` and `Instance` records by pre-resolved ID. |
| 3 | `m21_identifyInstanceOrAttendant` | It identifies the bot ID and checks for attendant messages. |
| 4 | `m40_identifyPersonAndChat` | It resolves the contact identity, loads the chat, and stops banned users. |
| 5 | `m60_fetchExistingMessages` | It loads chat history and skips stale messages when newer ones exist. |
| 6 | `m70_buildChatMessages` | It converts database messages into normalized core messages for the LLM. |
| 7 | `m80_AiCompletion` | It builds the agent, assembles memory, and requests the first completion. |
| 8 | `m90_processFunctionCalls` | It runs MCP tool calls for up to 5 rounds and saves results. |
| 9 | `m92_chatMessageValidation` | It extracts the reply text and applies instance formatting rules. |
| 10 | `m100_sendSaveReply` | It splits the reply into paragraphs, sends each part, and saves it. |

## Tech Stack

| Layer | Technology |
| --- | --- |
| Runtime | Python 3.11, AWS Lambda, AWS Lambda Powertools |
| Compute and Messaging | Serverless Framework v3, API Gateway, SNS, SQS, SSM |
| AI and Tools | LiteLLM, Model Context Protocol (MCP) Python SDK |
| Data and Migrations | PostgreSQL 15, asyncpg, SQLAlchemy, Alembic, Pydantic |
| Infrastructure and Local Development | Terraform, Docker Compose, LocalStack, Serverless Offline |

## HTTP Endpoints

| Method | Path | Handler | Status |
| --- | --- | --- | --- |
| `GET` | `/health` | `handlers.health.handler` | Active |
| `GET` | `/meta/ig-webhook` | `handlers.listeners.listenerMetaInstagram.get_handler` | Active |
| `POST` | `/meta/ig-webhook` | `handlers.listeners.listenerMetaInstagram.post_handler` | Active |
| `POST` | `/custom/ws-webhook` | `handlers.listeners.listenerWebsocket.handler` | Active |
| `GET` / `POST` | `/meta/wa-webhook` | `handlers.listeners.listenerMetaWhatsapp` | Planned |

## Project Structure

```text
.
├── infra/terraform/          # AWS VPC, API Gateway, SNS, SQS, and SSM modules
├── local-develop/            # Docker Compose, LocalStack Terraform, and Makefile
├── migrations/               # Alembic database migrations
└── src/
    ├── chatbot/
    │   ├── handlers/         # Health check, webhook listeners, and SQS processor
    │   ├── middlewares/      # 10-stage async processing pipeline
    │   ├── services/         # Channel providers (Meta Instagram, WebSocket)
    │   └── serverless.yml    # Serverless Framework service definition
    ├── core/
    │   ├── agents/           # BaseAgent, subagents, and AgentFactory
    │   ├── engine/           # LiteLLM client wrapper
    │   ├── memory/           # Context frame and prompt assembly
    │   ├── services/         # Core message normalization and SNS publisher
    │   └── tools/            # MCP Streamable HTTP client and tool registry
    └── shared/
        ├── db/               # asyncpg adapter, schema, mappers, and repositories
        └── models/           # Pydantic domain models
```

## Getting Started

### Prerequisites

- Python 3.11
- Node.js and npm
- Docker and Docker Compose
- Terraform
- AWS CLI (required for AWS deployments)

### Installation

1. Clone the repository.
   ```bash
   git clone <repo-url> project-m
   cd project-m
   ```
2. Create a virtual environment with Python 3.11.
   ```bash
   python3.11 -m venv .venv
   ```
3. Activate the virtual environment.
   ```bash
   source .venv/bin/activate
   ```
4. Install the Python dependencies.
   ```bash
   pip install -r requirements.txt
   ```
5. Install the Serverless Offline plugins in `src/chatbot`.
   ```bash
   cd src/chatbot && npm install && cd ../..
   ```

## Local Development

Note: `local-develop/docker-compose.yml` builds an optional `mcp-server` container from `../project-M-mcp`.

1. Create a `.env` file in the repository root with your model API keys.
   ```env
   GEMINI_API_KEY=your_key_here
   OPENAI_API_KEY=your_key_here
   ```
2. Start the local infrastructure and generate `src/chatbot/.env` with `make run`.
   ```bash
   make run
   ```
3. Apply the Alembic database migrations with `make migrate`.
   ```bash
   make migrate
   ```
4. Start the local API Gateway with `make serverless-offline`.
   ```bash
   make serverless-offline
   ```
5. Send a request to the health endpoint to verify the server.
   ```bash
   curl http://localhost:3000/health
   ```
6. Send a sample payload to `/custom/ws-webhook` to test the pipeline.
   ```bash
   curl -X POST http://localhost:3000/custom/ws-webhook \
     -H "Content-Type: application/json" \
     -d '{
       "from": "5511999999999@wa.gw.msging.net",
       "to": "test-instance@wa.gw.msging.net",
       "type": "text/plain",
       "content": "Hello!",
       "metadata": {
         "instance_id": "BotTeste123",
         "phone_number": "5511999999999",
         "name": "Test"
       }
     }'
   ```

### Makefile Targets

| Target | Action |
| --- | --- |
| `make run` | It starts containers, initializes LocalStack Terraform, applies resources, and writes `src/chatbot/.env`. |
| `make migrate` | It runs `alembic upgrade head` against the local PostgreSQL container. |
| `make serverless-offline` | It installs dependencies and starts the local API Gateway and SQS listener. |
| `make run-test` | It runs `make run` and starts Serverless Offline. |
| `make restart` | It stops containers, removes volumes, and runs `make run-test`. |
| `make down` | It stops all local containers and removes volumes. |
| `make rebuild-mcp` | It rebuilds and restarts the `mcp-server` container. |

## Deployment

1. Provision the AWS VPC, API Gateway, SNS topic, SQS queue, and SSM parameters with Terraform in `infra/terraform`.
   ```bash
   cd infra/terraform
   terraform init
   terraform apply -var="stage=dev"
   ```
2. Deploy the Lambda functions from `src/chatbot` with the Serverless Framework.
   ```bash
   cd src/chatbot
   serverless deploy --stage dev
   ```

## Roadmap

- Implement the webhook listener and channel provider for Meta WhatsApp.
- Add unit tests with `pytest` and a CI workflow in GitHub Actions.
- Add semantic retrieval (RAG) to `MemoryClient`.
- Move context frames in `ContextFrameRepository` to Redis for lower latency.
- Add Instagram echo handling for human attendants and typing status support.
