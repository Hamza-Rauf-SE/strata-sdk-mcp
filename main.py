"""
Main application entry point
"""
import sys
import uvicorn
from strata_docs_mcp.config.settings import Config
from strata_docs_mcp.api.endpoints import create_app


def main():
    """Main application entry point"""
    try:
        print(f"✓ Starting {Config.SERVER_NAME} v{Config.SERVER_VERSION}", flush=True)
        print("✓ HTTP-based MCP Server with streaming capabilities", flush=True)
        print(f"✓ Server will be available at: http://localhost:{Config.SERVER_PORT}", flush=True)
        print(f"✓ MCP endpoint: http://localhost:{Config.SERVER_PORT}/mcp", flush=True)
        print(f"✓ Health check: http://localhost:{Config.SERVER_PORT}/health", flush=True)
        print(f"✓ Server info: http://localhost:{Config.SERVER_PORT}/info", flush=True)
        print(f"✓ Business process plan: {Config.BUSINESS_PROCESS_PLAN_PATH}", flush=True)
        print(f"✓ MCP Protocol Version: {Config.MCP_PROTOCOL_VERSION}", flush=True)
        print("", flush=True)
        
        # Create FastAPI app
        app = create_app()
        
        # Run the HTTP server
        uvicorn.run(
            app,
            host=Config.SERVER_HOST,
            port=Config.SERVER_PORT,
            reload=False,
            log_level=Config.LOG_LEVEL
        )
    except KeyboardInterrupt:
        print("\n✓ Server stopped gracefully", flush=True)
        sys.exit(0)
    except Exception as e:
        print(f"✗ Error: {e}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()