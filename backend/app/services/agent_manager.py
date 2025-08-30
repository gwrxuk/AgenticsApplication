"""
Agent Manager for coordinating multiple autonomous agents.
Demonstrates multi-agent systems and distributed coordination.
"""

import asyncio
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

import redis.asyncio as redis

from agent.base_agent import BaseAgent, AgentTask, TaskPriority, AgentStatus
from agent.research_agent import ResearchAgent
from app.services.websocket_manager import WebSocketManager, AgentActivity
from app.core.config import get_settings


@dataclass
class AgentMetrics:
    """Agent performance metrics."""
    agent_id: str
    tasks_completed: int
    tasks_failed: int
    average_response_time: float
    uptime_seconds: float
    last_activity: datetime
    success_rate: float
    current_load: int


class AgentManager:
    """
    Manages multiple autonomous agents and coordinates their activities.
    Demonstrates agent orchestration, load balancing, and system monitoring.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.active_agents: Dict[str, BaseAgent] = {}
        self.agent_metrics: Dict[str, AgentMetrics] = {}
        self.task_queue: List[AgentTask] = []
        self.websocket_manager: Optional[WebSocketManager] = None
        self.redis_client: Optional[redis.Redis] = None
        
        # Agent management
        self.max_agents = self.settings.max_concurrent_agents
        self.agent_timeout = self.settings.agent_timeout_seconds
        
        # Monitoring
        self.monitoring_task: Optional[asyncio.Task] = None
        self.command_listener_task: Optional[asyncio.Task] = None
        
        self.logger = logging.getLogger("agent_manager")
    
    async def initialize(self):
        """Initialize the agent manager."""
        try:
            # Initialize Redis connection
            self.redis_client = redis.from_url(
                self.settings.redis_url,
                decode_responses=True
            )
            
            # Initialize WebSocket manager
            self.websocket_manager = WebSocketManager()
            await self.websocket_manager.initialize()
            
            # Start command listener
            self.command_listener_task = asyncio.create_task(self._listen_for_commands())
            
            # Create initial research agents
            await self._create_initial_agents()
            
            self.logger.info("Agent manager initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize agent manager: {str(e)}")
            raise
    
    async def shutdown(self):
        """Shutdown the agent manager and all agents."""
        # Cancel monitoring tasks
        if self.monitoring_task:
            self.monitoring_task.cancel()
        
        if self.command_listener_task:
            self.command_listener_task.cancel()
        
        # Shutdown all agents
        for agent in self.active_agents.values():
            try:
                await agent.shutdown()
            except Exception as e:
                self.logger.error(f"Error shutting down agent {agent.agent_id}: {str(e)}")
        
        # Shutdown WebSocket manager
        if self.websocket_manager:
            await self.websocket_manager.shutdown()
        
        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()
        
        self.logger.info("Agent manager shutdown complete")
    
    async def _create_initial_agents(self):
        """Create initial set of research agents."""
        research_domains = [
            ["machine_learning", "artificial_intelligence"],
            ["biotechnology", "genomics"],
            ["blockchain", "decentralized_systems"],
            ["quantum_computing", "cryptography"],
            ["renewable_energy", "sustainability"]
        ]
        
        for i, domains in enumerate(research_domains[:3]):  # Start with 3 agents
            agent_id = str(uuid.uuid4())
            agent = ResearchAgent(agent_id, domains)
            
            await agent.initialize()
            self.active_agents[agent_id] = agent
            
            # Initialize metrics
            self.agent_metrics[agent_id] = AgentMetrics(
                agent_id=agent_id,
                tasks_completed=0,
                tasks_failed=0,
                average_response_time=0.0,
                uptime_seconds=0.0,
                last_activity=datetime.utcnow(),
                success_rate=0.0,
                current_load=0
            )
            
            # Broadcast agent creation
            await self._broadcast_agent_activity(
                agent_id,
                "agent_created",
                f"Research agent created for domains: {', '.join(domains)}",
                "active"
            )
            
            self.logger.info(f"Created research agent {agent_id} for domains: {domains}")
    
    async def create_agent(
        self,
        agent_type: str,
        config: Dict[str, Any]
    ) -> str:
        """Create a new agent dynamically."""
        if len(self.active_agents) >= self.max_agents:
            raise ValueError(f"Maximum number of agents ({self.max_agents}) reached")
        
        agent_id = str(uuid.uuid4())
        
        if agent_type == "research":
            domains = config.get("domains", ["general"])
            agent = ResearchAgent(agent_id, domains)
        else:
            raise ValueError(f"Unknown agent type: {agent_type}")
        
        await agent.initialize()
        self.active_agents[agent_id] = agent
        
        # Initialize metrics
        self.agent_metrics[agent_id] = AgentMetrics(
            agent_id=agent_id,
            tasks_completed=0,
            tasks_failed=0,
            average_response_time=0.0,
            uptime_seconds=0.0,
            last_activity=datetime.utcnow(),
            success_rate=0.0,
            current_load=0
        )
        
        await self._broadcast_agent_activity(
            agent_id,
            "agent_created",
            f"New {agent_type} agent created",
            "active"
        )
        
        self.logger.info(f"Created new {agent_type} agent: {agent_id}")
        return agent_id
    
    async def remove_agent(self, agent_id: str) -> bool:
        """Remove an agent from the system."""
        if agent_id not in self.active_agents:
            return False
        
        agent = self.active_agents[agent_id]
        
        # Shutdown agent
        await agent.shutdown()
        
        # Remove from tracking
        del self.active_agents[agent_id]
        if agent_id in self.agent_metrics:
            del self.agent_metrics[agent_id]
        
        await self._broadcast_agent_activity(
            agent_id,
            "agent_removed",
            "Agent removed from system",
            "inactive"
        )
        
        self.logger.info(f"Removed agent: {agent_id}")
        return True
    
    async def assign_task(
        self,
        task: AgentTask,
        preferred_agent_id: Optional[str] = None
    ) -> bool:
        """Assign a task to an agent."""
        # If preferred agent specified and available, use it
        if preferred_agent_id and preferred_agent_id in self.active_agents:
            agent = self.active_agents[preferred_agent_id]
            success = await agent.add_task(task)
            
            if success:
                await self._broadcast_agent_activity(
                    preferred_agent_id,
                    "task_assigned",
                    f"Task assigned: {task.description}",
                    "working"
                )
                return True
        
        # Otherwise, find the best available agent
        best_agent = await self._find_best_agent_for_task(task)
        
        if not best_agent:
            # Queue task if no agent available
            self.task_queue.append(task)
            self.logger.info(f"Task queued: {task.description}")
            return True
        
        success = await best_agent.add_task(task)
        
        if success:
            await self._broadcast_agent_activity(
                best_agent.agent_id,
                "task_assigned",
                f"Task assigned: {task.description}",
                "working"
            )
        
        return success
    
    async def _find_best_agent_for_task(self, task: AgentTask) -> Optional[BaseAgent]:
        """Find the best agent to handle a specific task."""
        if not self.active_agents:
            return None
        
        # Simple load balancing: find agent with least active tasks
        best_agent = None
        min_load = float('inf')
        
        for agent in self.active_agents.values():
            if agent.status == AgentStatus.ERROR:
                continue
            
            current_load = len(agent.active_tasks)
            
            # Consider agent capabilities for research tasks
            if hasattr(agent, 'research_domains') and task.metadata.get('domain'):
                task_domain = task.metadata['domain']
                if task_domain in agent.research_domains:
                    current_load -= 1  # Prefer specialized agents
            
            if current_load < min_load:
                min_load = current_load
                best_agent = agent
        
        return best_agent
    
    async def start_monitoring(self):
        """Start monitoring agent performance and system health."""
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("Started agent monitoring")
    
    async def _monitoring_loop(self):
        """Main monitoring loop for agent performance."""
        while True:
            try:
                await self._update_agent_metrics()
                await self._check_agent_health()
                await self._process_queued_tasks()
                await self._broadcast_system_status()
                
                # Wait before next monitoring cycle
                await asyncio.sleep(30)  # Monitor every 30 seconds
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {str(e)}")
                await asyncio.sleep(5)  # Short delay before retry
    
    async def _update_agent_metrics(self):
        """Update performance metrics for all agents."""
        for agent_id, agent in self.active_agents.items():
            if agent_id in self.agent_metrics:
                metrics = self.agent_metrics[agent_id]
                
                # Update from agent status
                agent_status = agent.get_status()
                
                metrics.tasks_completed = agent_status['completed_tasks']
                metrics.tasks_failed = agent_status['failed_tasks']
                metrics.success_rate = agent_status['success_rate']
                metrics.average_response_time = agent_status['average_task_duration']
                metrics.current_load = agent_status['active_tasks']
                metrics.uptime_seconds = agent_status['uptime']
                metrics.last_activity = datetime.fromisoformat(agent_status['last_activity'])
    
    async def _check_agent_health(self):
        """Check health of all agents and handle issues."""
        current_time = datetime.utcnow()
        
        for agent_id, agent in list(self.active_agents.items()):
            # Check if agent is responsive
            last_activity = self.agent_metrics[agent_id].last_activity
            time_since_activity = (current_time - last_activity).total_seconds()
            
            if time_since_activity > self.agent_timeout:
                self.logger.warning(f"Agent {agent_id} appears unresponsive")
                
                await self._broadcast_agent_activity(
                    agent_id,
                    "health_check_failed",
                    f"Agent unresponsive for {time_since_activity:.0f} seconds",
                    "error"
                )
                
                # Could implement agent restart logic here
    
    async def _process_queued_tasks(self):
        """Process tasks in the queue."""
        while self.task_queue:
            task = self.task_queue[0]
            
            # Try to assign the task
            best_agent = await self._find_best_agent_for_task(task)
            
            if best_agent and len(best_agent.active_tasks) < best_agent.max_concurrent_tasks:
                # Remove from queue and assign
                self.task_queue.pop(0)
                await best_agent.add_task(task)
                
                await self._broadcast_agent_activity(
                    best_agent.agent_id,
                    "task_assigned_from_queue",
                    f"Queued task assigned: {task.description}",
                    "working"
                )
            else:
                # No available agents, stop processing queue
                break
    
    async def _broadcast_system_status(self):
        """Broadcast system status to connected clients."""
        if not self.websocket_manager:
            return
        
        status_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_agents": len(self.active_agents),
            "active_agents": len([a for a in self.active_agents.values() if a.status != AgentStatus.ERROR]),
            "queued_tasks": len(self.task_queue),
            "total_tasks_completed": sum(m.tasks_completed for m in self.agent_metrics.values()),
            "system_uptime": (datetime.utcnow() - datetime.utcnow()).total_seconds(),  # Placeholder
            "agent_metrics": [
                {
                    "agent_id": agent_id,
                    "status": self.active_agents[agent_id].status.value,
                    "tasks_completed": metrics.tasks_completed,
                    "current_load": metrics.current_load,
                    "success_rate": metrics.success_rate
                }
                for agent_id, metrics in self.agent_metrics.items()
            ]
        }
        
        await self.websocket_manager.broadcast_system_status(status_data)
    
    async def _broadcast_agent_activity(
        self,
        agent_id: str,
        activity_type: str,
        description: str,
        status: str,
        progress: float = 0.0,
        metadata: Dict[str, Any] = None
    ):
        """Broadcast agent activity to WebSocket clients."""
        if not self.websocket_manager:
            return
        
        activity = AgentActivity(
            agent_id=agent_id,
            activity_type=activity_type,
            description=description,
            status=status,
            progress=progress,
            metadata=metadata or {}
        )
        
        await self.websocket_manager.broadcast_agent_activity(activity)
    
    async def _listen_for_commands(self):
        """Listen for agent commands from WebSocket clients."""
        if not self.redis_client:
            return
        
        try:
            pubsub = self.redis_client.pubsub()
            await pubsub.subscribe("agentics:agent_commands")
            
            self.logger.info("Started listening for agent commands")
            
            async for message in pubsub.listen():
                if message["type"] == "message":
                    await self._handle_agent_command(message)
                    
        except asyncio.CancelledError:
            self.logger.info("Agent command listener cancelled")
        except Exception as e:
            self.logger.error(f"Error in command listener: {str(e)}")
    
    async def _handle_agent_command(self, message):
        """Handle agent command received via Redis."""
        try:
            import json
            data = json.loads(message["data"])
            
            agent_id = data.get("agent_id")
            command = data.get("command")
            parameters = data.get("parameters", {})
            client_id = data.get("client_id")
            
            if agent_id not in self.active_agents:
                self.logger.warning(f"Command for unknown agent: {agent_id}")
                return
            
            agent = self.active_agents[agent_id]
            
            # Handle different commands
            if command == "pause":
                agent.status = AgentStatus.PAUSED
                await self._broadcast_agent_activity(
                    agent_id, "paused", "Agent paused by user", "paused"
                )
                
            elif command == "resume":
                agent.status = AgentStatus.IDLE
                await self._broadcast_agent_activity(
                    agent_id, "resumed", "Agent resumed by user", "active"
                )
                
            elif command == "assign_task":
                task_description = parameters.get("description", "User-assigned task")
                task = AgentTask(
                    description=task_description,
                    priority=TaskPriority.HIGH,
                    metadata=parameters
                )
                
                await agent.add_task(task)
                await self._broadcast_agent_activity(
                    agent_id, "task_assigned", f"User assigned task: {task_description}", "working"
                )
                
            elif command == "get_status":
                status = agent.get_status()
                # Send status back via WebSocket (implementation depends on client_id handling)
                
            self.logger.info(f"Executed command '{command}' for agent {agent_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling agent command: {str(e)}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "agent_manager": {
                "total_agents": len(self.active_agents),
                "active_agents": len([a for a in self.active_agents.values() if a.status != AgentStatus.ERROR]),
                "queued_tasks": len(self.task_queue),
                "max_agents": self.max_agents
            },
            "agents": [
                {
                    "agent_id": agent_id,
                    "name": agent.name,
                    "status": agent.status.value,
                    "capabilities": agent.capabilities,
                    "active_tasks": len(agent.active_tasks),
                    "completed_tasks": agent.tasks_completed,
                    "success_rate": (
                        agent.tasks_completed / (agent.tasks_completed + agent.tasks_failed)
                        if (agent.tasks_completed + agent.tasks_failed) > 0 else 0
                    )
                }
                for agent_id, agent in self.active_agents.items()
            ],
            "metrics": {
                "total_tasks_completed": sum(m.tasks_completed for m in self.agent_metrics.values()),
                "total_tasks_failed": sum(m.tasks_failed for m in self.agent_metrics.values()),
                "average_success_rate": (
                    sum(m.success_rate for m in self.agent_metrics.values()) / len(self.agent_metrics)
                    if self.agent_metrics else 0
                ),
                "system_load": sum(m.current_load for m in self.agent_metrics.values())
            }
        }
    
    async def get_agent_details(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific agent."""
        if agent_id not in self.active_agents:
            return None
        
        agent = self.active_agents[agent_id]
        metrics = self.agent_metrics.get(agent_id)
        
        details = {
            "agent_id": agent_id,
            "name": agent.name,
            "description": agent.description,
            "status": agent.status.value,
            "capabilities": agent.capabilities,
            "created_at": agent.created_at.isoformat(),
            "last_activity": agent.last_activity.isoformat(),
            "tasks": {
                "active": len(agent.active_tasks),
                "queued": len(agent.task_queue),
                "completed": agent.tasks_completed,
                "failed": agent.tasks_failed
            }
        }
        
        if metrics:
            details["metrics"] = {
                "success_rate": metrics.success_rate,
                "average_response_time": metrics.average_response_time,
                "uptime_seconds": metrics.uptime_seconds,
                "current_load": metrics.current_load
            }
        
        # Add agent-specific details
        if isinstance(agent, ResearchAgent):
            details["research_domains"] = agent.research_domains
            details["discovered_papers"] = len(agent.discovered_papers)
            details["domain_expertise"] = agent.domain_expertise
        
        return details
