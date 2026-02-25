# Strata Docs MCP Server

A production-ready HTTP-based Model Context Protocol (MCP) server for Strata SDK documentation.

## What is MCP?

MCP, or the Model Context Protocol, is a new open standard for connecting large language models (LLMs) and AI agents to external tools, data, and services (like databases, search engines, or your code) to make them more capable and context-aware, allowing AI to perform real-world tasks beyond just generating text. It acts like a universal translator, enabling AI to fetch current information, interact with apps, and take actions, similar to how an API works but standardized for AI, with MCP servers providing tools and MCP clients consuming them.

## Features

-   **MCP HTTP-stream Protocol**: Full support for MCP `http-stream` transport type
-   **Modular Architecture**: Clean separation of concerns with dedicated modules
-   **Production Ready**: Proper error handling, logging, and configuration management
-   **Streaming Support**: Efficient streaming of large documentation content
-   **Resource Protocol**: Support for MCP Resources with subscription capabilities
-   **FastAPI Integration**: Modern async Python web framework

## Setup

You have two options:

-   Option A (recommended): run the setup script

    ```bash
    chmod +x setup.sh
    ./setup.sh
    ```

-   Option B (manual):

    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cp env.example .env
    python main.py
    ```

The setup script will automatically:

-   Create and activate a Python virtual environment
-   Install all dependencies
-   Create a `.env` file from `env.example` (if missing)
-   Start the MCP server (`python main.py`)

## MCP Configuration

### Production (Recommended)

The server is deployed and available at: `https://app.18-217-163-164.nip.io/mcp`

Add this to your Cursor `mcp.json` configuration:

```json
{
    "mcpServers": {
        "strata-docs": {
            "type": "http-stream",
            "url": "https://app.18-217-163-164.nip.io/mcp",
            "headers": {
                "Content-Type": "application/json"
            }
        }
    }
}
```

### Local Development

For local development, use:

```json
{
    "mcpServers": {
        "strata-docs": {
            "type": "http-stream",
            "url": "http://localhost:8000/mcp",
            "headers": {
                "Content-Type": "application/json"
            }
        }
    }
}
```

## Available Tools

The server provides the following MCP tools:

-   `get_business_process_plan` - Retrieve the passport business process implementation plan
-   `read_wiki_structure` - Proxy to DeepWiki for navapbc/flex-sdk documentation topics
-   `read_wiki_contents` - Proxy to DeepWiki for navapbc/flex-sdk documentation contents
-   `ask_question` - Proxy to DeepWiki to answer repo-specific questions (navapbc/flex-sdk)

### DeepWiki Integration

The server can optionally proxy the public DeepWiki MCP tools for the `navapbc/flex-sdk` repository:

-   `read_wiki_structure`
-   `read_wiki_contents`
-   `ask_question`

This proxy is enabled by default and configured through the following environment variables (`.env`):

| Variable            | Default                        | Description                              |
| ------------------- | ------------------------------ | ---------------------------------------- |
| `DEEPWIKI_ENABLED`  | `true`                         | Toggle the proxy tool on/off             |
| `DEEPWIKI_BASE_URL` | `https://mcp.deepwiki.com/mcp` | DeepWiki MCP endpoint                    |
| `DEEPWIKI_REPO`     | `navapbc/flex-sdk`             | Repository passed to DeepWiki            |
| `DEEPWIKI_TIMEOUT`  | `30`                           | Timeout in seconds for DeepWiki requests |

With the integration enabled, clients will see the `read_wiki_structure`, `read_wiki_contents`, and `ask_question` tools
proxied through DeepWiki while the business process plan remains local.

## Project Structure

```text
strata_docs_mcp/
├── __init__.py
├── api/
│   ├── __init__.py
│   ├── endpoints.py      # FastAPI routes and app factory
│   └── handlers.py       # MCP protocol handlers
├── config/
│   ├── __init__.py
│   └── settings.py       # Configuration management
├── core/
│   ├── __init__.py
│   ├── models.py         # Pydantic models
│   └── services.py       # Business logic services
└── utils/
    └── __init__.py
```

## Development

### Testing

Run the test suite:

```bash
python test_mcp_stream.py
```

### Environment Variables

| Variable                     | Default                     | Description                                |
| ---------------------------- | --------------------------- | ------------------------------------------ |
| `SERVER_PORT`                | `8000`                      | Server port                                |
| `SERVER_HOST`                | `0.0.0.0`                   | Server host                                |
| `CORS_ORIGINS`               | `*`                         | CORS allowed origins                       |
| `LOG_LEVEL`                  | `info`                      | Logging level                              |
| `BUSINESS_PROCESS_PLAN_PATH` | `plans/business_process.md` | Path to the passport business process plan |

## Architecture

For detailed architectural documentation, see [Architecture.md](Architecture.md).

The server follows a modular, service-oriented architecture with:
- FastAPI-based HTTP server
- MCP protocol handler for JSON-RPC requests
- Service layer for business logic (PlanService, DeepWikiClient)
- Caddy reverse proxy for HTTPS termination
- systemd service management

## Production Deployment

### Current Deployment

The server is deployed on **AWS EC2** in the `nava-platform-sdk-mcp` account:

- **Instance**: t2.medium (2 vCPU, 4GB RAM)
- **Domain**: `app.18-217-163-164.nip.io` (nip.io hostname resolves to instance public IP)
- **Reverse Proxy**: Caddy (runs on the same EC2 instance)
  - HTTPS termination with Let's Encrypt auto TLS
  - HTTP → HTTPS redirect
  - Proxies to localhost:8000
- **Service Management**: systemd
  - Service file: `/etc/systemd/system/strata-docs-mcp.service`
  - Auto-restart on failure
  - Logging to systemd journal

### Deployment Process

1. **SSH into the EC2 instance**
2. **Navigate to the application directory**
3. **Deploy code** (git pull, or copy files)
4. **Restart the service**:
   ```bash
   sudo systemctl restart strata-docs-mcp
   ```
   Or run directly:
   ```bash
   python main.py
   ```
5. **Reload Caddy** (if proxy configuration changed):
   ```bash
   sudo systemctl reload caddy
   ```

### Health Check

```bash
curl -i https://app.18-217-163-164.nip.io/health
```

### Docker (Optional)

For containerized deployment, create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "main.py"]
```
