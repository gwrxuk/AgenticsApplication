"""
Configuration management for the research agent application.
Demonstrates environment-based configuration and settings management.
"""

from functools import lru_cache
from typing import Optional, List
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Application
    app_name: str = "Decentralized Research Assistant Agent"
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # Database
    database_url: str = Field(..., env="DATABASE_URL")
    
    # Redis
    redis_url: str = Field(..., env="REDIS_URL")
    
    # AI/ML APIs
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    
    # Research APIs
    arxiv_api_url: str = Field(
        default="http://export.arxiv.org/api/query",
        env="ARXIV_API_URL"
    )
    pubmed_api_url: str = Field(
        default="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/",
        env="PUBMED_API_URL"
    )
    semantic_scholar_api_key: Optional[str] = Field(
        default=None,
        env="SEMANTIC_SCHOLAR_API_KEY"
    )
    
    # Blockchain
    ethereum_rpc_url: str = Field(..., env="ETHEREUM_RPC_URL")
    polygon_rpc_url: Optional[str] = Field(default=None, env="POLYGON_RPC_URL")
    private_key: str = Field(..., env="PRIVATE_KEY")
    
    # IPFS
    ipfs_api_url: str = Field(
        default="http://localhost:5001",
        env="IPFS_API_URL"
    )
    ipfs_gateway_url: str = Field(
        default="http://localhost:8080",
        env="IPFS_GATEWAY_URL"
    )
    
    # Agent Configuration
    max_concurrent_agents: int = Field(default=5, env="MAX_CONCURRENT_AGENTS")
    agent_timeout_seconds: int = Field(default=300, env="AGENT_TIMEOUT_SECONDS")
    research_batch_size: int = Field(default=10, env="RESEARCH_BATCH_SIZE")
    
    # WebSocket
    websocket_heartbeat_interval: int = Field(default=30, env="WS_HEARTBEAT_INTERVAL")
    max_websocket_connections: int = Field(default=100, env="MAX_WS_CONNECTIONS")
    
    # Monitoring
    prometheus_port: int = Field(default=8002, env="PROMETHEUS_PORT")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Security
    allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "http://frontend:3000"],
        env="ALLOWED_ORIGINS"
    )
    
    # Rate Limiting
    rate_limit_requests_per_minute: int = Field(default=100, env="RATE_LIMIT_RPM")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
