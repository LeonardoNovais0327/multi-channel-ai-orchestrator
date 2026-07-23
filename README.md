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

We use Docker, LocalStack, and `make` commands to simplify the orchestration of the local environment.

### 1. Environment Variables
Create a `.env` file in the project root containing your API keys:
```env
GEMINI_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
```

### 2. Start the Infrastructure
From the project root, spin up the Docker containers, run Terraform on LocalStack, and generate the chatbot configuration:
```bash
make run
```
*This starts the local PostgreSQL, LocalStack (mocking SQS/SNS/SSM), applies the local Terraform setup, and automatically writes the environment configurations to `src/chatbot/.env`.*

### 3. Run Database Migrations
Apply the database schema using Alembic inside Docker:
```bash
make migrate
```

### 4. Start the API Gateway Locally
Start the serverless-offline gateway. This automatically activates your local virtual environment, resolves dependencies, and injects the proper `PYTHONPATH`:
```bash
make serverless-offline
```

*Tip: You can spin up both the infrastructure and the gateway in one command by running `make run-test`.*

### 5. Test the Pipeline
Verify the local stack by posting a test payload to the webhook handler:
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

### Other Makefile Targets
- `make down`: Stop all running containers and destroy volumes.
- `make restart`: Stop containers, spin up the entire stack, generate `.env`, and start serverless offline.
- `make rebuild-mcp`: Rebuild and restart the MCP service container.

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
