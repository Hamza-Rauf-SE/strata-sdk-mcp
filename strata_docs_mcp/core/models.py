"""
Core models for MCP protocol
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class MCPRequest(BaseModel):
    """MCP JSON-RPC Request model"""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    method: str
    params: Optional[Dict[str, Any]] = None


class MCPResponse(BaseModel):
    """MCP JSON-RPC Response model"""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None


class MCPError(BaseModel):
    """MCP Error model"""
    code: int
    message: str
    data: Optional[Dict[str, Any]] = None


class Resource(BaseModel):
    """MCP Resource model"""
    uri: str
    name: str
    description: Optional[str] = None
    mimeType: Optional[str] = None


class ResourceContents(BaseModel):
    """MCP Resource Contents model"""
    uri: str
    mimeType: str
    text: Optional[str] = None
    blob: Optional[str] = None


class Tool(BaseModel):
    """MCP Tool model"""
    name: str
    description: str
    inputSchema: Dict[str, Any]


class ServerCapabilities(BaseModel):
    """MCP Server Capabilities model"""
    tools: Dict[str, Any] = Field(default_factory=dict)
    resources: Dict[str, Any] = Field(default_factory=dict)
    logging: Dict[str, Any] = Field(default_factory=dict)


class ServerInfo(BaseModel):
    """MCP Server Info model"""
    name: str
    version: str
