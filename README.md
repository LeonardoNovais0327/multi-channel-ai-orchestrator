# Project M - AI Conversational Agent

Project M is a robust Python-based AI conversational middleware and orchestrator. It is designed to handle messaging channels, orchestrate multiple AI models via LiteLLM, manage long-term conversational memory, and dynamically integrate both hardcoded local tools and remote MCP (Model Context Protocol) servers.

## System Architecture

The core of Project M is built around an AI Orchestrator that follows a middleware pipeline execution pattern.

### Key Components

| Component | Description |
|-----------|-------------|
| **Orchestrator** | Manages the conversation flow, retrieves tools, and coordinates with the AI Engine. |
| **AI Engine** | Wraps `LiteLLM` to support multi-provider completions (OpenAI, Gemini, Anthropic) transparently. |
| **MCP Registry** | Handles dynamic tool discovery, maintaining both a map of local Python tools and tools exposed via external MCP servers. |
| **Memory Client** | Manages conversational persistence and context assembly. |
| **Middlewares** | Sequential request processors (e.g., `m00_base`, `m80_AiCompletion`) that form the serverless pipeline for incoming events. |

## Tech Stack & Infrastructure

- **Language**: Python 3.11
- **Architecture**: Serverless Framework (AWS Lambda)
- **Database**: PostgreSQL (SQLAlchemy, Alembic)
- **AI/LLM Routing**: LiteLLM
- **Tool Protocol**: Model Context Protocol (MCP) SDK
- **AWS Infrastructure**: API Gateway (Listeners), SQS (Processors), SNS, Lambda

## Getting Started

### Prerequisites

- Python 3.11
- Serverless Framework (`npm install -g serverless`)
- Docker & Docker Compose (for local development)
- AWS CLI configured (for deployments)

### Installation

1. **Clone the repository:**
   ```bash
   git clone <repo-url> project-m
   cd project-m
   ```

2. **Set up Python Virtual Environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Local Development

We use Docker and LocalStack to emulate the AWS cloud environment and database locally.

1. **Start the Local Environment:**
   Navigate to the `local-develop` directory and spin up the containers:
   ```bash
   cd local-develop
   docker compose up -d
   ```
   *This starts a local PostgreSQL instance and LocalStack (mocking SQS and SNS).*

2. **Run Database Migrations:**
   With the Postgres container running, apply the schema to the local database:
   ```bash
   # From project root
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/project_m alembic upgrade head
   ```

   Other useful Alembic commands:
   ```bash
   # Generate a new migration from schema changes
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/project_m alembic revision --autogenerate -m "description"

   # Check current migration version
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/project_m alembic current

   # Rollback one migration
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/project_m alembic downgrade -1
   ```

3. **Environment Variables:**
   Ensure you have a `.env` file in the project root containing your API keys and local connections:
   ```env
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=postgres
   POSTGRES_DB=project_m
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/project_m
   AWS_ENDPOINT_URL=http://localhost:4566
   RECIEVE_MESSAGE_SNS_TOPIC_ARN=arn:aws:sns:us-east-1:000000000000:webhook-topic
   GEMINI_API_KEY=your_key_here
   OPENAI_API_KEY=your_key_here
   ```

4. **Start the API Gateway Locally:**
   ```bash
   cd src/chatbot
   npx serverless offline
   ```
   *Exposes HTTP endpoints on `http://localhost:3000`.*

5. **Test the Pipeline:**
   ```bash
   curl -X POST http://localhost:3000/custom/ws-webhook \
     -H "Content-Type: application/json" \
     -d '{"instance_id":"test","phone_number":"5511999999999","name":"Test","content":"Hello!","type":"text/plain"}'
   ```

## Deployment

Project M uses the Serverless Framework to package and deploy AWS Lambdas.

```bash
# From the component directory containing serverless.yml (e.g., src/chatbot)
serverless deploy --stage dev
```

Available stages usually include `dev`, `staging`, and `production`.

## What is Missing / Roadmap

### Core Logic & Orchestration
- **Tool Execution Loop**: The `Orchestrator.run()` method iterates 5 times but currently lacks the logic to detect `tool_calls` in the LLM response, execute them via `mcp.call_tool()`, append the results to the message history, and trigger the LLM again.
- **Memory Management**: `MemoryClient.assemble_memory()` is a stub (`pass`). It needs to retrieve past context. Additionally, `save_messages()` needs to be implemented and re-integrated to persist the conversation history.
- **System Prompt Handling**: `AIClient.get_messages_completion()` receives `system_prompt` and `memory` arguments but does not yet inject them into the `messages` array for LiteLLM.

### Integrations & Tools
- **Local Tools Implementation**: The hardcoded tools in `src/core/tools/local/__init__.py` (e.g., `transfer_to_agent`, `end_conversation`) are currently stubs with `pass` and need actual business logic.
- **MCP SDK Dependency**: The `mcp` SDK is imported in `mcp_client.py` but is missing from `requirements.txt`.
- **Complete MCP Server Integration**: While the registry supports fetching remote tools via `mcp` SDK, testing with real external MCP servers is pending.

### Infrastructure & Operations
- **Comprehensive Test Suite:** Unit and integration tests (e.g., `pytest`) are currently missing.
- **Database Migrations Execution Flow:** Alembic is configured, but a standardized migration runner script for local development needs refinement.
- **Improved Local Webhook Simulation:** A script to simulate incoming API Gateway events hitting the local queue automatically.
