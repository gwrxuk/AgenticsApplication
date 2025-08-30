"""
Agent management API routes.
Demonstrates RESTful API design and agent orchestration endpoints.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field

from agent.base_agent import AgentTask, TaskPriority
from app.services.agent_manager import AgentManager


router = APIRouter()

# Global agent manager instance (would be injected in production)
agent_manager: Optional[AgentManager] = None


def get_agent_manager() -> AgentManager:
    """Dependency to get agent manager instance."""
    global agent_manager
    if not agent_manager:
        raise HTTPException(status_code=503, detail="Agent manager not initialized")
    return agent_manager


# Pydantic models for API
class CreateAgentRequest(BaseModel):
    """Request model for creating a new agent."""
    agent_type: str = Field(..., description="Type of agent to create")
    config: Dict[str, Any] = Field(default_factory=dict, description="Agent configuration")


class CreateAgentResponse(BaseModel):
    """Response model for agent creation."""
    agent_id: str
    message: str
    status: str


class AssignTaskRequest(BaseModel):
    """Request model for assigning a task to an agent."""
    description: str = Field(..., description="Task description")
    priority: str = Field(default="medium", description="Task priority (low, medium, high, critical)")
    agent_id: Optional[str] = Field(default=None, description="Preferred agent ID")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Task metadata")
    deadline: Optional[datetime] = Field(default=None, description="Task deadline")


class TaskResponse(BaseModel):
    """Response model for task operations."""
    task_id: str
    status: str
    message: str


class AgentStatusResponse(BaseModel):
    """Response model for agent status."""
    agent_id: str
    name: str
    status: str
    capabilities: List[str]
    active_tasks: int
    completed_tasks: int
    success_rate: float
    uptime_seconds: float
    last_activity: str


class SystemStatusResponse(BaseModel):
    """Response model for system status."""
    timestamp: str
    total_agents: int
    active_agents: int
    queued_tasks: int
    total_tasks_completed: int
    average_success_rate: float
    system_load: int


@router.get("/", response_model=List[AgentStatusResponse])
async def list_agents(manager: AgentManager = Depends(get_agent_manager)):
    """List all active agents with their status."""
    try:
        system_status = manager.get_system_status()
        agents = []
        
        for agent_data in system_status["agents"]:
            agents.append(AgentStatusResponse(
                agent_id=agent_data["agent_id"],
                name=agent_data["name"],
                status=agent_data["status"],
                capabilities=agent_data["capabilities"],
                active_tasks=agent_data["active_tasks"],
                completed_tasks=agent_data["completed_tasks"],
                success_rate=agent_data["success_rate"],
                uptime_seconds=0.0,  # Would be calculated from agent details
                last_activity=datetime.utcnow().isoformat()
            ))
        
        return agents
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing agents: {str(e)}")


@router.post("/", response_model=CreateAgentResponse)
async def create_agent(
    request: CreateAgentRequest,
    background_tasks: BackgroundTasks,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Create a new agent."""
    try:
        agent_id = await manager.create_agent(request.agent_type, request.config)
        
        return CreateAgentResponse(
            agent_id=agent_id,
            message=f"Agent created successfully",
            status="created"
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating agent: {str(e)}")


@router.get("/{agent_id}")
async def get_agent_details(
    agent_id: str,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Get detailed information about a specific agent."""
    try:
        details = await manager.get_agent_details(agent_id)
        
        if not details:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        return details
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting agent details: {str(e)}")


@router.delete("/{agent_id}")
async def remove_agent(
    agent_id: str,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Remove an agent from the system."""
    try:
        success = await manager.remove_agent(agent_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        return {"message": f"Agent {agent_id} removed successfully", "status": "removed"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error removing agent: {str(e)}")


@router.post("/{agent_id}/tasks", response_model=TaskResponse)
async def assign_task_to_agent(
    agent_id: str,
    request: AssignTaskRequest,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Assign a task to a specific agent."""
    try:
        # Convert priority string to enum
        priority_map = {
            "low": TaskPriority.LOW,
            "medium": TaskPriority.MEDIUM,
            "high": TaskPriority.HIGH,
            "critical": TaskPriority.CRITICAL
        }
        
        priority = priority_map.get(request.priority.lower(), TaskPriority.MEDIUM)
        
        # Create task
        task = AgentTask(
            description=request.description,
            priority=priority,
            metadata=request.metadata,
            deadline=request.deadline
        )
        
        # Assign task
        success = await manager.assign_task(task, agent_id)
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to assign task")
        
        return TaskResponse(
            task_id=task.id,
            status="assigned",
            message=f"Task assigned to agent {agent_id}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error assigning task: {str(e)}")


@router.post("/tasks", response_model=TaskResponse)
async def assign_task_auto(
    request: AssignTaskRequest,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Assign a task to the best available agent automatically."""
    try:
        # Convert priority string to enum
        priority_map = {
            "low": TaskPriority.LOW,
            "medium": TaskPriority.MEDIUM,
            "high": TaskPriority.HIGH,
            "critical": TaskPriority.CRITICAL
        }
        
        priority = priority_map.get(request.priority.lower(), TaskPriority.MEDIUM)
        
        # Create task
        task = AgentTask(
            description=request.description,
            priority=priority,
            metadata=request.metadata,
            deadline=request.deadline
        )
        
        # Assign task (let manager choose best agent)
        success = await manager.assign_task(task, request.agent_id)
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to assign task")
        
        return TaskResponse(
            task_id=task.id,
            status="assigned",
            message="Task assigned to best available agent"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error assigning task: {str(e)}")


@router.get("/system/status", response_model=SystemStatusResponse)
async def get_system_status(manager: AgentManager = Depends(get_agent_manager)):
    """Get overall system status and metrics."""
    try:
        status = manager.get_system_status()
        
        return SystemStatusResponse(
            timestamp=status["timestamp"],
            total_agents=status["agent_manager"]["total_agents"],
            active_agents=status["agent_manager"]["active_agents"],
            queued_tasks=status["agent_manager"]["queued_tasks"],
            total_tasks_completed=status["metrics"]["total_tasks_completed"],
            average_success_rate=status["metrics"]["average_success_rate"],
            system_load=status["metrics"]["system_load"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting system status: {str(e)}")


@router.post("/{agent_id}/pause")
async def pause_agent(
    agent_id: str,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Pause an agent's operations."""
    try:
        if agent_id not in manager.active_agents:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Send pause command via Redis
        command_data = {
            "agent_id": agent_id,
            "command": "pause",
            "parameters": {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await manager.redis_client.publish("agentics:agent_commands", json.dumps(command_data))
        
        return {"message": f"Pause command sent to agent {agent_id}", "status": "command_sent"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error pausing agent: {str(e)}")


@router.post("/{agent_id}/resume")
async def resume_agent(
    agent_id: str,
    manager: AgentManager = Depends(get_agent_manager)
):
    """Resume an agent's operations."""
    try:
        if agent_id not in manager.active_agents:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Send resume command via Redis
        command_data = {
            "agent_id": agent_id,
            "command": "resume",
            "parameters": {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await manager.redis_client.publish("agentics:agent_commands", json.dumps(command_data))
        
        return {"message": f"Resume command sent to agent {agent_id}", "status": "command_sent"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error resuming agent: {str(e)}")


# Initialize agent manager when module is imported
async def init_agent_manager():
    """Initialize the global agent manager."""
    global agent_manager
    if not agent_manager:
        agent_manager = AgentManager()
        await agent_manager.initialize()


# This would be called during app startup
import json
