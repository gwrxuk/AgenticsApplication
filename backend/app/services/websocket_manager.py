"""
WebSocket Manager for real-time communication and agent activity visualization.
Demonstrates real-time systems and event-driven architecture.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

from fastapi import WebSocket, WebSocketDisconnect
import redis.asyncio as redis

from app.core.config import get_settings


@dataclass
class WebSocketMessage:
    """Represents a WebSocket message."""
    type: str
    data: Dict[str, Any]
    timestamp: str = None
    client_id: Optional[str] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat()


@dataclass
class AgentActivity:
    """Represents an agent activity event."""
    agent_id: str
    activity_type: str
    description: str
    status: str
    progress: float = 0.0
    metadata: Dict[str, Any] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat()
        if self.metadata is None:
            self.metadata = {}


class WebSocketManager:
    """
    Manages WebSocket connections and real-time communication.
    Provides pub/sub functionality for agent activity broadcasting.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.connections: Dict[str, WebSocket] = {}
        self.client_subscriptions: Dict[str, List[str]] = {}
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub_task: Optional[asyncio.Task] = None
        
        self.logger = logging.getLogger("websocket_manager")
        
        # Message handlers
        self.message_handlers = {
            "subscribe": self._handle_subscribe,
            "unsubscribe": self._handle_unsubscribe,
            "ping": self._handle_ping,
            "agent_command": self._handle_agent_command
        }
    
    async def initialize(self):
        """Initialize WebSocket manager and Redis connection."""
        try:
            # Initialize Redis for pub/sub
            self.redis_client = redis.from_url(
                self.settings.redis_url,
                decode_responses=True
            )
            
            # Start pub/sub listener
            self.pubsub_task = asyncio.create_task(self._listen_to_redis())
            
            self.logger.info("WebSocket manager initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize WebSocket manager: {str(e)}")
            raise
    
    async def shutdown(self):
        """Shutdown WebSocket manager and cleanup resources."""
        # Cancel pub/sub task
        if self.pubsub_task:
            self.pubsub_task.cancel()
            try:
                await self.pubsub_task
            except asyncio.CancelledError:
                pass
        
        # Close all connections
        for client_id, websocket in self.connections.items():
            try:
                await websocket.close()
            except Exception as e:
                self.logger.error(f"Error closing connection {client_id}: {str(e)}")
        
        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()
        
        self.logger.info("WebSocket manager shutdown complete")
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.connections[client_id] = websocket
        self.client_subscriptions[client_id] = []
        
        # Send welcome message
        welcome_message = WebSocketMessage(
            type="connection_established",
            data={
                "client_id": client_id,
                "server_time": datetime.utcnow().isoformat(),
                "available_channels": [
                    "agent_activities",
                    "research_updates",
                    "system_status",
                    "collaboration_events"
                ]
            },
            client_id=client_id
        )
        
        await self._send_message(websocket, welcome_message)
        
        self.logger.info(f"Client {client_id} connected")
    
    def disconnect(self, client_id: str):
        """Handle client disconnection."""
        if client_id in self.connections:
            del self.connections[client_id]
        
        if client_id in self.client_subscriptions:
            del self.client_subscriptions[client_id]
        
        self.logger.info(f"Client {client_id} disconnected")
    
    async def handle_message(self, client_id: str, message: str):
        """Handle incoming WebSocket message from client."""
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type in self.message_handlers:
                await self.message_handlers[message_type](client_id, data)
            else:
                await self.send_error(client_id, f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            await self.send_error(client_id, "Invalid JSON message")
        except Exception as e:
            self.logger.error(f"Error handling message from {client_id}: {str(e)}")
            await self.send_error(client_id, "Internal server error")
    
    async def _handle_subscribe(self, client_id: str, data: Dict[str, Any]):
        """Handle subscription to channels."""
        channels = data.get("channels", [])
        
        for channel in channels:
            if channel not in self.client_subscriptions[client_id]:
                self.client_subscriptions[client_id].append(channel)
        
        response = WebSocketMessage(
            type="subscription_confirmed",
            data={
                "subscribed_channels": self.client_subscriptions[client_id]
            },
            client_id=client_id
        )
        
        await self.send_personal_message(response, client_id)
        
        self.logger.info(f"Client {client_id} subscribed to channels: {channels}")
    
    async def _handle_unsubscribe(self, client_id: str, data: Dict[str, Any]):
        """Handle unsubscription from channels."""
        channels = data.get("channels", [])
        
        for channel in channels:
            if channel in self.client_subscriptions[client_id]:
                self.client_subscriptions[client_id].remove(channel)
        
        response = WebSocketMessage(
            type="unsubscription_confirmed",
            data={
                "subscribed_channels": self.client_subscriptions[client_id]
            },
            client_id=client_id
        )
        
        await self.send_personal_message(response, client_id)
        
        self.logger.info(f"Client {client_id} unsubscribed from channels: {channels}")
    
    async def _handle_ping(self, client_id: str, data: Dict[str, Any]):
        """Handle ping message for connection health check."""
        response = WebSocketMessage(
            type="pong",
            data={
                "server_time": datetime.utcnow().isoformat(),
                "client_time": data.get("client_time")
            },
            client_id=client_id
        )
        
        await self.send_personal_message(response, client_id)
    
    async def _handle_agent_command(self, client_id: str, data: Dict[str, Any]):
        """Handle agent command from client."""
        command = data.get("command")
        agent_id = data.get("agent_id")
        
        if not command or not agent_id:
            await self.send_error(client_id, "Missing command or agent_id")
            return
        
        # Publish command to Redis for agent manager to handle
        command_data = {
            "client_id": client_id,
            "agent_id": agent_id,
            "command": command,
            "parameters": data.get("parameters", {}),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.publish_to_redis("agent_commands", command_data)
        
        response = WebSocketMessage(
            type="command_sent",
            data={
                "agent_id": agent_id,
                "command": command,
                "status": "sent"
            },
            client_id=client_id
        )
        
        await self.send_personal_message(response, client_id)
    
    async def send_personal_message(self, message: WebSocketMessage, client_id: str):
        """Send message to a specific client."""
        if client_id in self.connections:
            websocket = self.connections[client_id]
            await self._send_message(websocket, message)
    
    async def broadcast_to_channel(self, channel: str, message: WebSocketMessage):
        """Broadcast message to all clients subscribed to a channel."""
        for client_id, subscriptions in self.client_subscriptions.items():
            if channel in subscriptions and client_id in self.connections:
                websocket = self.connections[client_id]
                await self._send_message(websocket, message)
    
    async def broadcast_agent_activity(self, activity: AgentActivity):
        """Broadcast agent activity to subscribed clients."""
        message = WebSocketMessage(
            type="agent_activity",
            data=asdict(activity)
        )
        
        await self.broadcast_to_channel("agent_activities", message)
        
        # Also publish to Redis for persistence and cross-instance communication
        await self.publish_to_redis("agent_activities", asdict(activity))
    
    async def broadcast_research_update(self, update_data: Dict[str, Any]):
        """Broadcast research update to subscribed clients."""
        message = WebSocketMessage(
            type="research_update",
            data=update_data
        )
        
        await self.broadcast_to_channel("research_updates", message)
        await self.publish_to_redis("research_updates", update_data)
    
    async def broadcast_system_status(self, status_data: Dict[str, Any]):
        """Broadcast system status to subscribed clients."""
        message = WebSocketMessage(
            type="system_status",
            data=status_data
        )
        
        await self.broadcast_to_channel("system_status", message)
    
    async def send_error(self, client_id: str, error_message: str):
        """Send error message to client."""
        error_msg = WebSocketMessage(
            type="error",
            data={
                "message": error_message,
                "timestamp": datetime.utcnow().isoformat()
            },
            client_id=client_id
        )
        
        await self.send_personal_message(error_msg, client_id)
    
    async def _send_message(self, websocket: WebSocket, message: WebSocketMessage):
        """Send message through WebSocket connection."""
        try:
            await websocket.send_text(json.dumps(asdict(message)))
        except Exception as e:
            self.logger.error(f"Error sending WebSocket message: {str(e)}")
    
    async def publish_to_redis(self, channel: str, data: Dict[str, Any]):
        """Publish message to Redis channel."""
        if self.redis_client:
            try:
                await self.redis_client.publish(
                    f"agentics:{channel}",
                    json.dumps(data)
                )
            except Exception as e:
                self.logger.error(f"Error publishing to Redis channel {channel}: {str(e)}")
    
    async def _listen_to_redis(self):
        """Listen to Redis pub/sub channels."""
        if not self.redis_client:
            return
        
        try:
            pubsub = self.redis_client.pubsub()
            
            # Subscribe to relevant channels
            await pubsub.subscribe(
                "agentics:agent_activities",
                "agentics:research_updates",
                "agentics:system_events"
            )
            
            self.logger.info("Started listening to Redis pub/sub channels")
            
            async for message in pubsub.listen():
                if message["type"] == "message":
                    await self._handle_redis_message(message)
                    
        except asyncio.CancelledError:
            self.logger.info("Redis pub/sub listener cancelled")
        except Exception as e:
            self.logger.error(f"Error in Redis pub/sub listener: {str(e)}")
    
    async def _handle_redis_message(self, message):
        """Handle message received from Redis pub/sub."""
        try:
            channel = message["channel"].decode("utf-8")
            data = json.loads(message["data"].decode("utf-8"))
            
            # Route message based on channel
            if channel == "agentics:agent_activities":
                ws_message = WebSocketMessage(
                    type="agent_activity",
                    data=data
                )
                await self.broadcast_to_channel("agent_activities", ws_message)
                
            elif channel == "agentics:research_updates":
                ws_message = WebSocketMessage(
                    type="research_update",
                    data=data
                )
                await self.broadcast_to_channel("research_updates", ws_message)
                
            elif channel == "agentics:system_events":
                ws_message = WebSocketMessage(
                    type="system_event",
                    data=data
                )
                await self.broadcast_to_channel("system_status", ws_message)
                
        except Exception as e:
            self.logger.error(f"Error handling Redis message: {str(e)}")
    
    @property
    def connection_count(self) -> int:
        """Get current number of active connections."""
        return len(self.connections)
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get detailed connection statistics."""
        channel_stats = {}
        
        for client_id, subscriptions in self.client_subscriptions.items():
            for channel in subscriptions:
                channel_stats[channel] = channel_stats.get(channel, 0) + 1
        
        return {
            "total_connections": len(self.connections),
            "channel_subscriptions": channel_stats,
            "connected_clients": list(self.connections.keys())
        }
