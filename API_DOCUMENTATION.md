# API Documentation

## Overview

The Agentics API provides comprehensive endpoints for managing autonomous AI agents, research tasks, and real-time collaboration. This RESTful API is built with FastAPI and includes WebSocket support for real-time updates.

**Base URL**: `http://localhost:8000` (development) or your deployed domain
**API Version**: v1
**Authentication**: Bearer token (extensible)

## Quick Start

### Health Check
```bash
curl http://localhost:8000/health
```

### Get System Status
```bash
curl http://localhost:8000/api/v1/agents/system/status
```

## Agent Management API

### List All Agents
**GET** `/api/v1/agents/`

Returns a list of all active agents with their current status.

**Response:**
```json
[
  {
    "agent_id": "agent-001",
    "name": "Research Agent Alpha",
    "status": "idle",
    "capabilities": ["arxiv_search", "paper_analysis"],
    "active_tasks": 0,
    "completed_tasks": 15,
    "success_rate": 0.93,
    "uptime_seconds": 3600.0,
    "last_activity": "2024-01-15T10:30:00Z"
  }
]
```

### Create New Agent
**POST** `/api/v1/agents/`

Creates a new autonomous agent with specified configuration.

**Request Body:**
```json
{
  "agent_type": "research",
  "config": {
    "domains": ["machine_learning", "artificial_intelligence"],
    "max_concurrent_tasks": 3,
    "specialization": "deep_learning"
  }
}
```

**Response:**
```json
{
  "agent_id": "agent-004",
  "message": "Agent created successfully",
  "status": "created"
}
```

### Get Agent Details
**GET** `/api/v1/agents/{agent_id}`

Retrieves detailed information about a specific agent.

**Parameters:**
- `agent_id` (string): Unique identifier for the agent

**Response:**
```json
{
  "agent_id": "agent-001",
  "name": "Research Agent Alpha",
  "description": "Specialized in machine learning research",
  "status": "working",
  "capabilities": ["arxiv_search", "paper_analysis", "content_summarization"],
  "created_at": "2024-01-15T09:00:00Z",
  "last_activity": "2024-01-15T10:30:00Z",
  "tasks": {
    "active": 2,
    "queued": 1,
    "completed": 15,
    "failed": 1
  },
  "metrics": {
    "success_rate": 0.9375,
    "average_response_time": 45.2,
    "uptime_seconds": 5400.0,
    "current_load": 2
  },
  "research_domains": ["machine_learning", "artificial_intelligence"],
  "discovered_papers": 127,
  "domain_expertise": {
    "machine_learning": 0.85,
    "artificial_intelligence": 0.78
  }
}
```

### Remove Agent
**DELETE** `/api/v1/agents/{agent_id}`

Removes an agent from the system after completing current tasks.

**Response:**
```json
{
  "message": "Agent agent-001 removed successfully",
  "status": "removed"
}
```

### Pause Agent
**POST** `/api/v1/agents/{agent_id}/pause`

Pauses an agent's operations temporarily.

**Response:**
```json
{
  "message": "Pause command sent to agent agent-001",
  "status": "command_sent"
}
```

### Resume Agent
**POST** `/api/v1/agents/{agent_id}/resume`

Resumes a paused agent's operations.

**Response:**
```json
{
  "message": "Resume command sent to agent agent-001",
  "status": "command_sent"
}
```

## Task Management API

### Assign Task to Specific Agent
**POST** `/api/v1/agents/{agent_id}/tasks`

Assigns a task to a specific agent.

**Request Body:**
```json
{
  "description": "Analyze recent papers on transformer architectures",
  "priority": "high",
  "metadata": {
    "domain": "machine_learning",
    "keywords": ["transformer", "attention", "neural networks"],
    "max_papers": 20
  },
  "deadline": "2024-01-16T18:00:00Z"
}
```

**Response:**
```json
{
  "task_id": "task-12345",
  "status": "assigned",
  "message": "Task assigned to agent agent-001"
}
```

### Auto-Assign Task
**POST** `/api/v1/agents/tasks`

Automatically assigns a task to the best available agent.

**Request Body:**
```json
{
  "description": "Discover papers on quantum computing applications",
  "priority": "medium",
  "metadata": {
    "domain": "quantum_computing",
    "sources": ["arxiv", "ieee"],
    "date_range": "last_30_days"
  }
}
```

**Response:**
```json
{
  "task_id": "task-12346",
  "status": "assigned",
  "message": "Task assigned to best available agent"
}
```

## Research API

### Discover Research Papers
**POST** `/api/v1/research/discover`

Initiates research paper discovery using autonomous agents.

**Request Body:**
```json
{
  "query": "CRISPR gene editing applications",
  "sources": ["arxiv", "pubmed"],
  "max_results": 50,
  "filters": {
    "date_range": "2023-01-01 to 2024-01-01",
    "categories": ["q-bio.GN", "q-bio.BM"],
    "min_relevance": 0.7
  }
}
```

**Response:**
```json
{
  "discovery_id": "discovery-789",
  "status": "initiated",
  "estimated_completion": "2024-01-15T11:00:00Z",
  "assigned_agents": ["agent-002", "agent-003"]
}
```

### Get Research Results
**GET** `/api/v1/research/results/{discovery_id}`

Retrieves results from a research discovery task.

**Response:**
```json
{
  "discovery_id": "discovery-789",
  "status": "completed",
  "papers_found": 47,
  "papers": [
    {
      "title": "Advanced CRISPR Applications in Gene Therapy",
      "authors": ["Dr. Jane Smith", "Dr. John Doe"],
      "abstract": "This paper explores...",
      "url": "https://arxiv.org/abs/2401.12345",
      "published_date": "2024-01-10T00:00:00Z",
      "relevance_score": 0.92,
      "categories": ["q-bio.GN"],
      "keywords": ["CRISPR", "gene therapy", "genetic engineering"],
      "analysis": {
        "summary": "Comprehensive study on CRISPR applications...",
        "methodology": "Experimental validation with clinical trials",
        "contributions": ["Novel delivery mechanism", "Improved accuracy"],
        "limitations": ["Limited to specific cell types"]
      }
    }
  ],
  "trends": {
    "emerging_keywords": ["base editing", "prime editing"],
    "collaboration_networks": [
      {"authors": ["Dr. Jane Smith", "Dr. John Doe"], "papers": 3}
    ]
  }
}
```

### Generate Research Report
**POST** `/api/v1/research/reports`

Generates a comprehensive research report for a domain.

**Request Body:**
```json
{
  "domain": "biotechnology",
  "time_period_days": 30,
  "include_trends": true,
  "include_collaborations": true
}
```

**Response:**
```json
{
  "report_id": "report-456",
  "status": "generating",
  "estimated_completion": "2024-01-15T11:30:00Z"
}
```

## Knowledge Graph API

### Create Knowledge Node
**POST** `/api/v1/knowledge/nodes`

Creates a new node in the decentralized knowledge graph.

**Request Body:**
```json
{
  "node_type": "paper",
  "content": {
    "title": "Transformer Networks for Natural Language Processing",
    "abstract": "This paper introduces...",
    "metadata": {
      "doi": "10.1000/182",
      "publication_year": 2024
    }
  },
  "connections": ["node-123", "node-456"]
}
```

**Response:**
```json
{
  "node_id": "node-789",
  "blockchain_node_id": "0x1234567890abcdef",
  "ipfs_hash": "QmXyZ123...",
  "status": "created"
}
```

### Add Connection
**POST** `/api/v1/knowledge/connections`

Adds a connection between two knowledge graph nodes.

**Request Body:**
```json
{
  "source_node_id": "node-789",
  "target_node_id": "node-123",
  "connection_type": "cites",
  "strength": 0.8
}
```

**Response:**
```json
{
  "connection_id": "conn-456",
  "status": "created",
  "blockchain_tx": "0xabcdef123456..."
}
```

### Query Knowledge Graph
**GET** `/api/v1/knowledge/query`

Queries the knowledge graph for related nodes and connections.

**Parameters:**
- `node_id` (string): Starting node ID
- `depth` (integer): Search depth (default: 2)
- `connection_types` (array): Filter by connection types
- `limit` (integer): Maximum results (default: 100)

**Response:**
```json
{
  "query_id": "query-123",
  "results": {
    "nodes": [
      {
        "node_id": "node-789",
        "node_type": "paper",
        "title": "Transformer Networks...",
        "connections_count": 15
      }
    ],
    "connections": [
      {
        "source": "node-789",
        "target": "node-123",
        "type": "cites",
        "strength": 0.8
      }
    ]
  },
  "metadata": {
    "total_nodes": 1247,
    "total_connections": 3891,
    "query_time_ms": 45
  }
}
```

## Blockchain API

### Submit Research to Blockchain
**POST** `/api/v1/blockchain/submit`

Submits research data to the blockchain for immutable storage.

**Request Body:**
```json
{
  "research_data": {
    "title": "Novel AI Architecture for Drug Discovery",
    "authors": ["Dr. Alice Johnson"],
    "abstract": "This research presents...",
    "data_hash": "sha256:abc123..."
  },
  "research_type": 0
}
```

**Response:**
```json
{
  "record_id": "0x123456789abcdef",
  "transaction_hash": "0xfedcba987654321",
  "ipfs_hash": "QmABC123...",
  "status": "submitted",
  "estimated_confirmation": "2024-01-15T10:35:00Z"
}
```

### Verify Research Record
**POST** `/api/v1/blockchain/verify/{record_id}`

Verifies a research record on the blockchain.

**Response:**
```json
{
  "record_id": "0x123456789abcdef",
  "verified": true,
  "verification_tx": "0x987654321fedcba",
  "timestamp": "2024-01-15T10:40:00Z"
}
```

### Get Blockchain Status
**GET** `/api/v1/blockchain/status`

Returns current blockchain network status and account information.

**Response:**
```json
{
  "network_id": "1",
  "latest_block": 18950000,
  "gas_price": 25.5,
  "account_address": "0x742d35Cc6634C0532925a3b8D404d3aABB8c3f2",
  "account_balance": 1.25,
  "connected": true
}
```

## WebSocket API

### Connection
**WebSocket** `/ws/{client_id}`

Establishes a WebSocket connection for real-time updates.

**Connection URL:**
```
ws://localhost:8000/ws/client-123
```

### Message Format
All WebSocket messages follow this format:
```json
{
  "type": "message_type",
  "data": { /* message data */ },
  "timestamp": "2024-01-15T10:30:00Z",
  "client_id": "client-123"
}
```

### Subscribe to Channels
```json
{
  "type": "subscribe",
  "channels": ["agent_activities", "research_updates", "system_status"]
}
```

### Agent Activity Updates
```json
{
  "type": "agent_activity",
  "data": {
    "agent_id": "agent-001",
    "activity_type": "task_completed",
    "description": "Completed analysis of 15 research papers",
    "status": "completed",
    "progress": 1.0,
    "metadata": {
      "task_id": "task-12345",
      "papers_analyzed": 15,
      "duration_seconds": 120
    }
  }
}
```

### Research Updates
```json
{
  "type": "research_update",
  "data": {
    "discovery_id": "discovery-789",
    "papers_found": 25,
    "status": "in_progress",
    "estimated_completion": "2024-01-15T11:00:00Z"
  }
}
```

### System Status Updates
```json
{
  "type": "system_status",
  "data": {
    "total_agents": 5,
    "active_agents": 4,
    "queued_tasks": 12,
    "total_tasks_completed": 1247,
    "system_load": 0.65
  }
}
```

## Error Handling

### Error Response Format
```json
{
  "error": {
    "code": "AGENT_NOT_FOUND",
    "message": "Agent with ID 'agent-999' not found",
    "details": {
      "agent_id": "agent-999",
      "available_agents": ["agent-001", "agent-002", "agent-003"]
    }
  },
  "timestamp": "2024-01-15T10:30:00Z",
  "request_id": "req-12345"
}
```

### HTTP Status Codes
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `429` - Too Many Requests
- `500` - Internal Server Error
- `503` - Service Unavailable

### Common Error Codes
- `AGENT_NOT_FOUND` - Specified agent does not exist
- `AGENT_BUSY` - Agent is at maximum capacity
- `INVALID_TASK` - Task parameters are invalid
- `BLOCKCHAIN_ERROR` - Blockchain transaction failed
- `IPFS_ERROR` - IPFS storage operation failed
- `RATE_LIMIT_EXCEEDED` - Too many requests
- `INSUFFICIENT_RESOURCES` - System resources exhausted

## Rate Limiting

The API implements rate limiting to ensure fair usage:
- **General API**: 100 requests per minute per IP
- **WebSocket connections**: 5 connections per minute per IP
- **Blockchain operations**: 10 requests per minute per account

Rate limit headers are included in responses:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642248600
```

## Authentication (Extensible)

The API is designed to support authentication via Bearer tokens:

```bash
curl -H "Authorization: Bearer your-token-here" \
     http://localhost:8000/api/v1/agents/
```

## SDK Examples

### Python SDK
```python
import requests
import websocket
import json

class AgenticsClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def list_agents(self):
        response = self.session.get(f"{self.base_url}/api/v1/agents/")
        return response.json()
    
    def create_agent(self, agent_type, config):
        data = {"agent_type": agent_type, "config": config}
        response = self.session.post(f"{self.base_url}/api/v1/agents/", json=data)
        return response.json()
    
    def assign_task(self, description, priority="medium", metadata=None):
        data = {
            "description": description,
            "priority": priority,
            "metadata": metadata or {}
        }
        response = self.session.post(f"{self.base_url}/api/v1/agents/tasks", json=data)
        return response.json()

# Usage
client = AgenticsClient()
agents = client.list_agents()
print(f"Active agents: {len(agents)}")
```

### JavaScript SDK
```javascript
class AgenticsClient {
    constructor(baseUrl = 'http://localhost:8000') {
        this.baseUrl = baseUrl;
    }
    
    async listAgents() {
        const response = await fetch(`${this.baseUrl}/api/v1/agents/`);
        return response.json();
    }
    
    async createAgent(agentType, config) {
        const response = await fetch(`${this.baseUrl}/api/v1/agents/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_type: agentType, config })
        });
        return response.json();
    }
    
    connectWebSocket(clientId) {
        const ws = new WebSocket(`ws://localhost:8000/ws/${clientId}`);
        
        ws.onmessage = (event) => {
            const message = JSON.parse(event.data);
            console.log('Received:', message);
        };
        
        return ws;
    }
}

// Usage
const client = new AgenticsClient();
const agents = await client.listAgents();
console.log(`Active agents: ${agents.length}`);
```

This comprehensive API documentation demonstrates the full capabilities of the Agentics system, showcasing modern API design principles and real-time communication patterns suitable for autonomous agent systems.
