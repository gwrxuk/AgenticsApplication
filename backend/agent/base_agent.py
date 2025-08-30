"""
Base Agent class with core autonomous capabilities.
Demonstrates agent architecture patterns and autonomous decision-making.
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field

import openai
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.tools import Tool
from langchain.memory import ConversationBufferWindowMemory
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.core.config import get_settings


class AgentStatus(Enum):
    """Agent status enumeration."""
    IDLE = "idle"
    WORKING = "working"
    PAUSED = "paused"
    ERROR = "error"
    COMPLETED = "completed"


class TaskPriority(Enum):
    """Task priority levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class AgentTask:
    """Represents a task for an agent to execute."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    created_at: datetime = field(default_factory=datetime.utcnow)
    deadline: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@dataclass
class AgentMemory:
    """Agent memory system for persistent learning."""
    short_term: Dict[str, Any] = field(default_factory=dict)
    long_term: Dict[str, Any] = field(default_factory=dict)
    episodic: List[Dict[str, Any]] = field(default_factory=list)
    semantic: Dict[str, Any] = field(default_factory=dict)
    
    def remember(self, key: str, value: Any, memory_type: str = "short_term"):
        """Store information in agent memory."""
        if memory_type == "short_term":
            self.short_term[key] = value
        elif memory_type == "long_term":
            self.long_term[key] = value
        elif memory_type == "semantic":
            self.semantic[key] = value
        elif memory_type == "episodic":
            self.episodic.append({
                "timestamp": datetime.utcnow(),
                "key": key,
                "value": value
            })
    
    def recall(self, key: str, memory_type: str = "short_term") -> Optional[Any]:
        """Retrieve information from agent memory."""
        if memory_type == "short_term":
            return self.short_term.get(key)
        elif memory_type == "long_term":
            return self.long_term.get(key)
        elif memory_type == "semantic":
            return self.semantic.get(key)
        return None


class BaseAgent(ABC):
    """
    Base class for autonomous AI agents.
    Implements core agent capabilities including task management, memory, and coordination.
    """
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str,
        capabilities: List[str],
        max_concurrent_tasks: int = 3
    ):
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.capabilities = capabilities
        self.max_concurrent_tasks = max_concurrent_tasks
        
        # Agent state
        self.status = AgentStatus.IDLE
        self.created_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        
        # Task management
        self.task_queue: List[AgentTask] = []
        self.active_tasks: Dict[str, AgentTask] = {}
        self.completed_tasks: List[AgentTask] = []
        
        # Memory system
        self.memory = AgentMemory()
        
        # Communication
        self.message_handlers: Dict[str, Callable] = {}
        self.collaboration_partners: List[str] = []
        
        # Performance metrics
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.average_task_duration = 0.0
        
        # LangChain setup
        settings = get_settings()
        self.llm = ChatOpenAI(
            model="gpt-4-1106-preview",
            temperature=0.1,
            openai_api_key=settings.openai_api_key
        )
        
        # Conversation memory for LangChain
        self.conversation_memory = ConversationBufferWindowMemory(
            k=10,
            memory_key="chat_history",
            return_messages=True
        )
        
        # Setup tools and agent
        self.tools = self._setup_tools()
        self.agent_executor = self._setup_agent_executor()
        
        self.logger = logging.getLogger(f"agent.{self.agent_id}")
        self.logger.info(f"Agent {self.name} initialized with capabilities: {capabilities}")
    
    def _setup_tools(self) -> List[Tool]:
        """Setup tools available to the agent."""
        return [
            Tool(
                name="remember",
                description="Store information in agent memory",
                func=self._remember_tool
            ),
            Tool(
                name="recall",
                description="Retrieve information from agent memory",
                func=self._recall_tool
            ),
            Tool(
                name="collaborate",
                description="Send message to another agent for collaboration",
                func=self._collaborate_tool
            ),
            Tool(
                name="update_status",
                description="Update agent status and progress",
                func=self._update_status_tool
            )
        ]
    
    def _setup_agent_executor(self) -> AgentExecutor:
        """Setup LangChain agent executor."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are {self.name}, an autonomous AI agent specialized in {self.description}.
            
Your capabilities include: {', '.join(self.capabilities)}

You can:
1. Execute tasks autonomously
2. Remember and recall information
3. Collaborate with other agents
4. Update your status and progress
5. Make decisions based on available information

Always be proactive, thorough, and collaborative in your approach.
When working on research tasks, focus on accuracy, relevance, and comprehensive analysis.
"""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        agent = create_openai_functions_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.conversation_memory,
            verbose=True,
            max_iterations=10,
            early_stopping_method="generate"
        )
    
    def _remember_tool(self, input_str: str) -> str:
        """Tool for storing information in memory."""
        try:
            parts = input_str.split(":", 1)
            if len(parts) == 2:
                key, value = parts
                self.memory.remember(key.strip(), value.strip())
                return f"Remembered: {key} -> {value}"
            return "Invalid format. Use 'key: value'"
        except Exception as e:
            return f"Error storing memory: {str(e)}"
    
    def _recall_tool(self, key: str) -> str:
        """Tool for retrieving information from memory."""
        try:
            value = self.memory.recall(key.strip())
            return f"Recalled: {key} -> {value}" if value else f"No memory found for: {key}"
        except Exception as e:
            return f"Error retrieving memory: {str(e)}"
    
    def _collaborate_tool(self, input_str: str) -> str:
        """Tool for collaborating with other agents."""
        try:
            parts = input_str.split(":", 1)
            if len(parts) == 2:
                agent_id, message = parts
                # This would integrate with the agent manager for actual collaboration
                self.logger.info(f"Collaboration message to {agent_id}: {message}")
                return f"Message sent to agent {agent_id}"
            return "Invalid format. Use 'agent_id: message'"
        except Exception as e:
            return f"Error sending collaboration message: {str(e)}"
    
    def _update_status_tool(self, status_info: str) -> str:
        """Tool for updating agent status."""
        try:
            self.last_activity = datetime.utcnow()
            self.logger.info(f"Status update: {status_info}")
            return f"Status updated: {status_info}"
        except Exception as e:
            return f"Error updating status: {str(e)}"
    
    async def add_task(self, task: AgentTask) -> bool:
        """Add a task to the agent's queue."""
        if len(self.active_tasks) >= self.max_concurrent_tasks:
            self.task_queue.append(task)
            self.logger.info(f"Task {task.id} queued (queue size: {len(self.task_queue)})")
            return True
        
        self.active_tasks[task.id] = task
        asyncio.create_task(self._execute_task(task))
        self.logger.info(f"Task {task.id} started immediately")
        return True
    
    async def _execute_task(self, task: AgentTask):
        """Execute a task autonomously."""
        start_time = datetime.utcnow()
        
        try:
            self.status = AgentStatus.WORKING
            task.status = "in_progress"
            
            self.logger.info(f"Executing task: {task.description}")
            
            # Use LangChain agent to process the task
            result = await self._process_task_with_agent(task)
            
            task.result = result
            task.status = "completed"
            self.tasks_completed += 1
            
            # Update performance metrics
            duration = (datetime.utcnow() - start_time).total_seconds()
            self._update_performance_metrics(duration)
            
            self.logger.info(f"Task {task.id} completed in {duration:.2f}s")
            
        except Exception as e:
            task.error = str(e)
            task.status = "failed"
            self.tasks_failed += 1
            self.logger.error(f"Task {task.id} failed: {str(e)}")
        
        finally:
            # Move task from active to completed
            if task.id in self.active_tasks:
                del self.active_tasks[task.id]
            self.completed_tasks.append(task)
            
            # Process next task in queue
            await self._process_next_task()
            
            # Update status
            if not self.active_tasks:
                self.status = AgentStatus.IDLE
    
    async def _process_task_with_agent(self, task: AgentTask) -> Dict[str, Any]:
        """Process task using LangChain agent."""
        # Prepare context for the agent
        context = f"""
Task: {task.description}
Priority: {task.priority.name}
Metadata: {task.metadata}
Deadline: {task.deadline}

Please execute this task autonomously. Use your available tools as needed.
Provide a comprehensive result with your findings and any relevant insights.
"""
        
        # Execute with the agent
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.agent_executor.invoke({"input": context})
        )
        
        return {
            "output": result.get("output", ""),
            "intermediate_steps": result.get("intermediate_steps", []),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _process_next_task(self):
        """Process the next task in the queue."""
        if self.task_queue and len(self.active_tasks) < self.max_concurrent_tasks:
            next_task = self.task_queue.pop(0)
            self.active_tasks[next_task.id] = next_task
            asyncio.create_task(self._execute_task(next_task))
    
    def _update_performance_metrics(self, duration: float):
        """Update agent performance metrics."""
        if self.tasks_completed == 1:
            self.average_task_duration = duration
        else:
            # Exponential moving average
            alpha = 0.1
            self.average_task_duration = (
                alpha * duration + (1 - alpha) * self.average_task_duration
            )
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status and metrics."""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "status": self.status.value,
            "capabilities": self.capabilities,
            "active_tasks": len(self.active_tasks),
            "queued_tasks": len(self.task_queue),
            "completed_tasks": self.tasks_completed,
            "failed_tasks": self.tasks_failed,
            "success_rate": (
                self.tasks_completed / (self.tasks_completed + self.tasks_failed)
                if (self.tasks_completed + self.tasks_failed) > 0 else 0
            ),
            "average_task_duration": self.average_task_duration,
            "last_activity": self.last_activity.isoformat(),
            "uptime": (datetime.utcnow() - self.created_at).total_seconds()
        }
    
    @abstractmethod
    async def initialize(self):
        """Initialize agent-specific resources."""
        pass
    
    @abstractmethod
    async def shutdown(self):
        """Cleanup agent resources."""
        pass
