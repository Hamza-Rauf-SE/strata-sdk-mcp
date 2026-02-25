"""
MCP Protocol handlers for HTTP-stream transport
"""
import time
from typing import Dict, Any, Optional
from ..core.models import Tool
from ..core.plans import PlanService
from ..core.deepwiki import DeepWikiClient
from ..config.settings import Config


class MCPHandler:
    """Handler for MCP protocol operations"""
    
    def __init__(self, plan_service: PlanService, deepwiki_client: Optional[DeepWikiClient] = None):
        self.plan_service = plan_service
        self.deepwiki_client = deepwiki_client
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
    
    async def handle_request(self, body: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """Handle MCP JSON-RPC request"""
        try:
            method = body.get("method")
            request_id = body.get("id")
            
            if method == "initialize":
                return await self._handle_initialize(body, session_id)
            elif method == "tools/list":
                return await self._handle_tools_list(body)
            elif method == "tools/call":
                return await self._handle_tools_call(body)
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"}
                }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "error": {"code": -32603, "message": f"Internal error: {str(e)}"}
            }
    
    async def _handle_initialize(self, body: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """Handle MCP initialize request"""
        if session_id not in self.active_sessions:
            self.active_sessions[session_id] = {
                "created_at": time.time(),
                "initialized": False,
                "capabilities": {}
            }
        
        self.active_sessions[session_id]["initialized"] = True
        self.active_sessions[session_id]["capabilities"] = body.get("capabilities", {})
        
        return {
            "jsonrpc": "2.0",
            "id": body.get("id"),
            "result": {
                "protocolVersion": Config.MCP_PROTOCOL_VERSION,
                "capabilities": {
                    "tools": {},
                    "logging": {}
                },
                "serverInfo": {
                    "name": Config.SERVER_NAME,
                    "version": Config.SERVER_VERSION
                }
            }
        }
    
    async def _handle_tools_list(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/list request"""
        tools = [
            Tool(
                name="get_business_process_plan",
                description="Get the full business process implementation plan for passport applications",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            )
        ]

        # DeepWiki tools commented out - keeping implementation intact
        if self.deepwiki_client:
            tools.extend([
                Tool(
                    name="read_wiki_structure",
                    description="Get DeepWiki's navapbc/flex-sdk documentation structure",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                Tool(
                    name="read_wiki_contents",
                    description="Get DeepWiki's navapbc/flex-sdk documentation contents",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                Tool(
                    name="ask_question",
                    description="Ask any question about navapbc/flex-sdk via DeepWiki",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "question": {
                                "type": "string",
                                "description": "Question about the Flex SDK repository"
                            }
                        },
                        "required": ["question"]
                    }
                )
            ])
        
        return {
            "jsonrpc": "2.0",
            "id": body.get("id"),
            "result": {"tools": [tool.dict() for tool in tools]}
        }
    
    async def _handle_tools_call(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/call request"""
        params = body.get("params", {})
        if "name" not in params:
            return {
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "error": {"code": -32602, "message": "Invalid params: missing 'name'"}
            }
        
        tool_name = params["name"]
        arguments = params.get("arguments", {})
        
        try:
            if tool_name == "get_business_process_plan":
                result = await self._get_business_process_plan()
            # DeepWiki tools commented out - keeping implementation intact
            elif tool_name == "read_wiki_structure":
                if not self.deepwiki_client:
                    return {
                        "jsonrpc": "2.0",
                        "id": body.get("id"),
                        "error": {"code": -32601, "message": "Tool not available"}
                    }
                result = await self._read_wiki_structure()
            elif tool_name == "read_wiki_contents":
                if not self.deepwiki_client:
                    return {
                        "jsonrpc": "2.0",
                        "id": body.get("id"),
                        "error": {"code": -32601, "message": "Tool not available"}
                    }
                result = await self._read_wiki_contents()
            elif tool_name == "ask_question":
                if not self.deepwiki_client:
                    return {
                        "jsonrpc": "2.0",
                        "id": body.get("id"),
                        "error": {"code": -32601, "message": "Tool not available"}
                    }
                result = await self._ask_deepwiki_question(arguments.get("question", ""))
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": body.get("id"),
                    "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"}
                }
            
            return {
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": result
                        }
                    ]
                }
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "error": {"code": -32603, "message": f"Tool execution error: {str(e)}"}
            }
    
    async def _get_business_process_plan(self) -> str:
        """Return the passport business process implementation plan"""
        return self.plan_service.get_business_process_plan()

    async def _read_wiki_structure(self) -> str:
        """Proxy to DeepWiki read_wiki_structure tool"""
        if not self.deepwiki_client:
            raise RuntimeError("DeepWiki integration is not configured")
        return await self.deepwiki_client.get_structure()

    async def _read_wiki_contents(self) -> str:
        """Proxy to DeepWiki read_wiki_contents tool"""
        if not self.deepwiki_client:
            raise RuntimeError("DeepWiki integration is not configured")
        return await self.deepwiki_client.get_contents()

    async def _ask_deepwiki_question(self, question: str) -> str:
        """Forward question to the DeepWiki ask_question tool"""
        if not self.deepwiki_client:
            raise RuntimeError("DeepWiki integration is not configured")
        return await self.deepwiki_client.ask_question(question)
