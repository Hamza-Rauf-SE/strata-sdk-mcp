# Architecture

## System Overview

The Strata Docs MCP Server is a production-ready HTTP-based Model Context Protocol (MCP) server that provides AI-powered
access to Strata SDK documentation and business process plans. It follows a modular, service-oriented architecture with
clear separation of concerns.

## High-Level Architecture

![Architecture Diagram](Architecture.png)

## Component Architecture

### 1. **API Layer** (`strata_docs_mcp/api/`)

**endpoints.py**

-   FastAPI application factory (`create_app()`)
-   Route registration and middleware configuration
-   Main MCP endpoint (`POST /mcp`) for JSON-RPC requests
-   Health check endpoint (`GET /health`)
-   Server info endpoint (`GET /info`)
-   CORS middleware for cross-origin requests
-   Session ID management via HTTP headers

**handlers.py**

-   `MCPHandler`: Core protocol handler
-   Session state management per client
-   JSON-RPC method routing (initialize, tools/list, tools/call)
-   Tool execution orchestration
-   Error handling and response formatting

### 2. **Core Services** (`strata_docs_mcp/core/`)

**plans.py - PlanService**

-   File-based service for business process plans
-   Reads markdown files from local filesystem
-   Validates file existence and type on initialization
-   Provides synchronous file reading interface

**deepwiki.py - DeepWikiClient**

-   Async HTTP client for DeepWiki MCP server
-   Implements SSE (Server-Sent Events) protocol parsing
-   Session management for DeepWiki connections
-   Tool proxy methods:
    -   `get_structure()` → `read_wiki_structure`
    -   `get_contents()` → `read_wiki_contents`
    -   `ask_question()` → `ask_question`
-   Handles SSE message parsing and JSON-RPC response extraction
-   Configurable timeout and error handling

**models.py**

-   Pydantic models for MCP protocol:
    -   `Tool`: Tool definition schema
    -   `MCPRequest` / `MCPResponse`: JSON-RPC models
    -   Protocol data structures

### 3. **Configuration** (`strata_docs_mcp/config/`)

**settings.py - Config**

-   Environment variable management via `python-dotenv`
-   Configuration validation on startup
-   Path resolution (relative → absolute)
-   Feature flags (DeepWiki integration toggle)
-   Server configuration (host, port, CORS, logging)

## Technology Stack

**Runtime & Framework**

-   Python 3.11+
-   FastAPI: Modern async web framework
-   Uvicorn: ASGI server
-   Pydantic: Data validation and settings management

**Protocol & Communication**

-   MCP (Model Context Protocol) 2024-11-05
-   JSON-RPC 2.0 over HTTP
-   HTTP-stream transport type
-   Server-Sent Events (SSE) for DeepWiki integration

**External Dependencies**

-   httpx: Async HTTP client for DeepWiki proxy
-   python-dotenv: Environment configuration

**Infrastructure**

-   Caddy: Reverse proxy with auto TLS
-   systemd: Service management
-   EC2: Compute infrastructure

## Protocol Implementation

### MCP Protocol Flow

1. **Initialization**

    ```
    Client → POST /mcp
    {
      "jsonrpc": "2.0",
      "method": "initialize",
      "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {...}
      }
    }

    Server → Response with session ID
    {
      "jsonrpc": "2.0",
      "result": {
        "protocolVersion": "2024-11-05",
        "capabilities": {"tools": {}, "logging": {}},
        "serverInfo": {"name": "strata-docs-mcp", "version": "2.0.0"}
      }
    }
    ```

2. **Tool Discovery**

    ```
    Client → POST /mcp (with Mcp-Session-Id header)
    {
      "jsonrpc": "2.0",
      "method": "tools/list"
    }

    Server → Available tools list
    {
      "jsonrpc": "2.0",
      "result": {
        "tools": [
          {"name": "get_business_process_plan", ...},
          {"name": "read_wiki_structure", ...},
          ...
        ]
      }
    }
    ```

3. **Tool Execution**

    ```
    Client → POST /mcp
    {
      "jsonrpc": "2.0",
      "method": "tools/call",
      "params": {
        "name": "get_business_process_plan",
        "arguments": {}
      }
    }

    Server → Tool result
    {
      "jsonrpc": "2.0",
      "result": {
        "content": [{"type": "text", "text": "..."}]
      }
    }
    ```

## Service Architecture Patterns

### 1. **Proxy Pattern** (DeepWiki Integration)

-   `DeepWikiClient` acts as a transparent proxy
-   Maintains session state for DeepWiki connections
-   Translates local tool calls to remote DeepWiki MCP calls
-   Handles SSE stream parsing and response extraction

### 2. **Service Layer Pattern**

-   Business logic separated from protocol handling
-   `PlanService`: Local file operations
-   `DeepWikiClient`: External API integration
-   `MCPHandler`: Protocol orchestration

### 3. **Factory Pattern**

-   `create_app()`: Application factory
-   Centralized service initialization
-   Dependency injection via FastAPI app state

## Data Flow

### Local Tool Execution (get_business_process_plan)

```
Client Request
  ↓
MCPHandler._handle_tools_call()
  ↓
PlanService.get_business_process_plan()
  ↓
File System (plans/business_process.md)
  ↓
Return markdown content
  ↓
MCPHandler formats JSON-RPC response
  ↓
Client receives response
```

### Proxy Tool Execution (DeepWiki tools)

```
Client Request
  ↓
MCPHandler._handle_tools_call()
  ↓
DeepWikiClient method (get_structure/get_contents/ask_question)
  ↓
DeepWikiClient._call_tool()
  ├─ Initialize DeepWiki session (SSE)
  ├─ Send tool call request
  ├─ Parse SSE stream for response
  └─ Extract text content
  ↓
Return formatted response
  ↓
MCPHandler formats JSON-RPC response
  ↓
Client receives response
```

## Deployment Architecture

### Infrastructure Components

1. **EC2 Instance**

    - AWS Account: `nava-platform-sdk-mcp`
    - Instance Type: t2.medium (2 vCPU, 4GB RAM)
    - Python runtime environment
    - System dependencies
    - Application code deployment

2. **systemd Service**

    - Service definition: `/etc/systemd/system/strata-docs-mcp.service`
    - Auto-restart on failure
    - Logging to systemd journal
    - Startup after network availability
    - Deployment: SSH into server and run `python main.py`

3. **Caddy Reverse Proxy**

    - Runs on the same EC2 instance
    - HTTPS termination
    - Auto TLS via Let's Encrypt
    - HTTP → HTTPS redirect
    - Domain: `app.18-217-163-164.nip.io` (nip.io hostname resolves to instance public IP)
    - Proxies to localhost:8000

4. **Application Server**
    - Uvicorn ASGI server
    - Listens on `0.0.0.0:8000`
    - Single process (production mode)
    - Configurable logging level

### Deployment Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    AWS EC2 (t2.medium)                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Caddy Reverse Proxy                                  │  │
│  │  - HTTPS Termination (Let's Encrypt)                  │  │
│  │  - Domain: app.18-217-163-164.nip.io                  │  │
│  │  - Proxies to localhost:8000                          │  │
│  └───────────────────────┬──────────────────────────────┘  │
│                          │                                  │
│  ┌───────────────────────▼──────────────────────────────┐  │
│  │  systemd Service (strata-docs-mcp)                     │  │
│  │  - Auto-restart on failure                            │  │
│  │  - Logging to systemd journal                         │  │
│  └───────────────────────┬──────────────────────────────┘  │
│                          │                                  │
│  ┌───────────────────────▼──────────────────────────────┐  │
│  │  FastAPI Application (Uvicorn)                        │  │
│  │  - Listens on 0.0.0.0:8000                            │  │
│  │  - MCP Protocol Handler                               │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Security Considerations

1. **HTTPS/TLS**

    - All external traffic encrypted via Caddy
    - Auto-renewal of Let's Encrypt certificates

2. **CORS Configuration**

    - Configurable via `CORS_ORIGINS` environment variable
    - Default: `*` (all origins) - adjust for production

3. **Session Management**

    - Session IDs generated per client connection
    - No persistent authentication required
    - Stateless request handling

4. **Input Validation**

    - JSON-RPC parameter validation
    - Pydantic model validation
    - File path validation for plan service

5. **Error Handling**
    - Structured error responses
    - No sensitive information leakage
    - Graceful degradation (DeepWiki optional)

## Configuration Management

**Environment Variables** (`.env` file)

-   `SERVER_PORT`: Application port (default: 8000)
-   `SERVER_HOST`: Bind address (default: 0.0.0.0)
-   `CORS_ORIGINS`: Allowed origins (default: \*)
-   `LOG_LEVEL`: Logging verbosity (default: info)
-   `BUSINESS_PROCESS_PLAN_PATH`: Path to plan file
-   `DEEPWIKI_ENABLED`: Toggle DeepWiki integration
-   `DEEPWIKI_BASE_URL`: DeepWiki endpoint URL
-   `DEEPWIKI_REPO`: Repository identifier
-   `DEEPWIKI_TIMEOUT`: Request timeout in seconds

**Configuration Validation**

-   Startup validation of required files
-   Path resolution and existence checks
-   Type validation for configuration values

## Scalability & Performance

1. **Async Architecture**

    - FastAPI async/await throughout
    - Non-blocking I/O for DeepWiki calls
    - Concurrent request handling

2. **Stateless Design**

    - No shared state between requests
    - Session state per client (in-memory)
    - Horizontal scaling potential

3. **Resource Management**

    - HTTP connection pooling (httpx)
    - Configurable timeouts
    - Efficient file reading (streaming for large files)

4. **Caching Opportunities**
    - Plan content could be cached in memory
    - DeepWiki responses could be cached (not implemented)

## Monitoring & Observability

**Health Endpoints**

-   `GET /health`: Basic health check
-   `GET /info`: Server metadata and configuration

**Logging**

-   Uvicorn access logs
-   Application logs via Python logging
-   systemd journal integration

**Metrics** (Potential)

-   Request count
-   Response times
-   Error rates
-   Tool usage statistics

## Extension Points

1. **Additional Tools**

    - Add new tool definitions in `MCPHandler._handle_tools_list()`
    - Implement tool handlers in `MCPHandler._handle_tools_call()`
    - Create service classes in `core/` directory

2. **External Integrations**

    - Follow `DeepWikiClient` pattern for new proxies
    - Implement async HTTP client with SSE support
    - Add configuration in `settings.py`

3. **Protocol Extensions**
    - Add resources protocol support
    - Implement subscriptions
    - Add logging protocol handlers

## Development Workflow

1. **Local Development**

    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    python main.py
    ```

2. **Testing**

    ```bash
    python test_mcp_stream.py
    ```

3. **Deployment**
    - Code deployment to EC2
    - SSH into server
    - Run `python main.py` (or restart systemd service)
    - Caddy reload (if config changed)

## Future Enhancements

1. **Caching Layer**

    - Redis for plan content caching
    - Response caching for DeepWiki calls

2. **Authentication**

    - API key authentication
    - Rate limiting per client

3. **Metrics & Monitoring**

    - Prometheus metrics endpoint
    - Structured logging (JSON)
    - Distributed tracing

4. **High Availability**
    - Load balancer (ALB/ELB)
    - Multiple instance deployment
    - Health check integration
