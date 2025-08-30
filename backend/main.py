"""
Main FastAPI application for the Decentralized Research Assistant Agent.
Demonstrates real-time systems, async processing, and WebSocket capabilities.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import start_http_server

from app.core.config import get_settings
from app.core.database import init_db
from app.core.redis_client import init_redis
from app.api.routes import research, agents, knowledge_graph, websocket
from app.services.agent_manager import AgentManager
from app.services.websocket_manager import WebSocketManager

# Prometheus metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration')

# Global managers
agent_manager: AgentManager = None
websocket_manager: WebSocketManager = None

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    global agent_manager, websocket_manager
    
    settings = get_settings()
    
    # Startup
    logger.info("Starting Decentralized Research Assistant Agent API...")
    
    # Initialize database
    await init_db()
    
    # Initialize Redis
    await init_redis()
    
    # Initialize managers
    agent_manager = AgentManager()
    websocket_manager = WebSocketManager()
    
    # Start Prometheus metrics server
    start_http_server(8002)
    
    # Start background tasks
    asyncio.create_task(agent_manager.start_monitoring())
    
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    
    if agent_manager:
        await agent_manager.shutdown()
    
    if websocket_manager:
        await websocket_manager.shutdown()
    
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Decentralized Research Assistant Agent",
    description="Autonomous AI agents for scientific research discovery and collaboration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time_header(request, call_next):
    """Add request processing time and metrics."""
    import time
    
    start_time = time.time()
    
    # Count request
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path
    ).inc()
    
    response = await call_next(request)
    
    # Record duration
    process_time = time.time() - start_time
    REQUEST_DURATION.observe(process_time)
    
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for container orchestration."""
    return {
        "status": "healthy",
        "service": "research-agent-api",
        "version": "1.0.0",
        "agents_active": len(agent_manager.active_agents) if agent_manager else 0,
        "websocket_connections": websocket_manager.connection_count if websocket_manager else 0
    }


# Metrics endpoint
@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# WebSocket endpoint for real-time updates
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time agent updates."""
    await websocket_manager.connect(websocket, client_id)
    
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            
            # Echo back for now (can be extended for bidirectional communication)
            await websocket_manager.send_personal_message(
                f"Echo: {data}", client_id
            )
            
    except WebSocketDisconnect:
        websocket_manager.disconnect(client_id)
        logger.info(f"Client {client_id} disconnected")


# Include API routes
app.include_router(research.router, prefix="/api/v1/research", tags=["research"])
app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
app.include_router(knowledge_graph.router, prefix="/api/v1/knowledge", tags=["knowledge"])


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Decentralized Research Assistant Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "metrics": "/metrics",
        "websocket": "/ws/{client_id}",
        "features": [
            "Autonomous research paper discovery",
            "Real-time agent collaboration",
            "Decentralized knowledge graph",
            "WebSocket live updates",
            "Blockchain integration",
            "Scalable infrastructure"
        ]
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
