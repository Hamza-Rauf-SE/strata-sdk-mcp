"""
Configuration module for Strata Docs MCP Server
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


class Config:
    """Application configuration"""
    
    # Load environment variables
    load_dotenv()
    
    # Project root directory
    ROOT_DIR = Path(__file__).parent.parent.parent
    
    # Server configuration
    SERVER_NAME = "strata-docs-mcp"
    SERVER_VERSION = "2.0.0"
    SERVER_DESCRIPTION = "HTTP-based MCP Server for Strata SDK Documentation"
    
    # Server port configuration
    SERVER_PORT = int(os.getenv('SERVER_PORT', '8000'))
    SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
    
    # MCP Protocol configuration
    MCP_PROTOCOL_VERSION = "2024-11-05"
    
    # CORS configuration
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # Logging configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'info')
    
    # Plans configuration
    BUSINESS_PROCESS_PLAN_PATH: Path = Path(os.getenv('BUSINESS_PROCESS_PLAN_PATH', 'plans/business_process.md'))
    if not BUSINESS_PROCESS_PLAN_PATH.is_absolute():
        BUSINESS_PROCESS_PLAN_PATH = ROOT_DIR / BUSINESS_PROCESS_PLAN_PATH

    # DeepWiki integration
    DEEPWIKI_ENABLED = os.getenv('DEEPWIKI_ENABLED', 'true').lower() in ('1', 'true', 'yes')
    DEEPWIKI_BASE_URL = os.getenv('DEEPWIKI_BASE_URL', 'https://mcp.deepwiki.com/mcp')
    DEEPWIKI_REPO = os.getenv('DEEPWIKI_REPO', 'navapbc/flex-sdk')
    DEEPWIKI_TIMEOUT = float(os.getenv('DEEPWIKI_TIMEOUT', '30'))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration"""
        if not cls.BUSINESS_PROCESS_PLAN_PATH.exists():
            raise FileNotFoundError(f"Business process plan not found: {cls.BUSINESS_PROCESS_PLAN_PATH}")
        if not cls.BUSINESS_PROCESS_PLAN_PATH.is_file():
            raise ValueError(f"Plan path is not a file: {cls.BUSINESS_PROCESS_PLAN_PATH}")
        return True
