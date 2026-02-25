"""
FastAPI application factory and endpoints
"""
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from ..config.settings import Config
from ..core.plans import PlanService
from ..core.deepwiki import DeepWikiClient
from .handlers import MCPHandler


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    
    # Initialize services
    Config.validate()
    plan_service = PlanService(Config.BUSINESS_PROCESS_PLAN_PATH)
    deepwiki_client = None
    if Config.DEEPWIKI_ENABLED:
        deepwiki_client = DeepWikiClient(
            base_url=Config.DEEPWIKI_BASE_URL,
            repo_name=Config.DEEPWIKI_REPO,
            timeout=Config.DEEPWIKI_TIMEOUT,
        )
    mcp_handler = MCPHandler(
        plan_service=plan_service,
        deepwiki_client=deepwiki_client
    )
    
    # Create FastAPI app
    app = FastAPI(
        title=Config.SERVER_NAME,
        version=Config.SERVER_VERSION,
        description=Config.SERVER_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=Config.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Store services in app state
    app.state.mcp_handler = mcp_handler
    
    # Register routes
    register_routes(app)
    
    return app


def register_routes(app: FastAPI) -> None:
    """Register all application routes"""
    
    @app.post("/mcp")
    async def mcp_endpoint(request: Request):
        """Main MCP protocol endpoint with HTTP-stream support"""
        try:
            # Get session ID from headers
            session_id = request.headers.get("Mcp-Session-Id")
            if not session_id:
                session_id = str(uuid.uuid4())
            # The session ID is echoed back so clients can correlate requests
            
            # Parse JSON-RPC request
            try:
                body = await request.json()
            except Exception:
                return JSONResponse(
                    status_code=400,
                    content={"error": "Invalid JSON"}
                )
            
            # Handle the request
            response = await app.state.mcp_handler.handle_request(body, session_id)
            
            # Return response with session ID header
            return JSONResponse(
                content=response,
                headers={"Mcp-Session-Id": session_id}
            )
            
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": f"Internal error: {str(e)}"}
            )
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint"""
        return {
            "status": "healthy",
            "server": Config.SERVER_NAME,
            "version": Config.SERVER_VERSION,
            "protocol": "MCP HTTP-stream"
        }
    
    @app.get("/info")
    async def server_info():
        """Server information endpoint"""
        return {
            "name": Config.SERVER_NAME,
            "version": Config.SERVER_VERSION,
            "protocol": "MCP HTTP-stream",
            "capabilities": [
                "tools"
            ],
            "plan_path": str(Config.BUSINESS_PROCESS_PLAN_PATH),
            "mcp_protocol_version": Config.MCP_PROTOCOL_VERSION
        }
