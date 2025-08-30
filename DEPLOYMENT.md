# Deployment Guide

This guide provides comprehensive instructions for deploying the Agentics system in various environments.

## Prerequisites

### System Requirements
- **Docker**: Version 20.0 or higher
- **Docker Compose**: Version 2.0 or higher
- **Kubernetes**: Version 1.24 or higher (for production)
- **kubectl**: Compatible with your Kubernetes cluster
- **Node.js**: Version 18 or higher (for local development)
- **Python**: Version 3.11 or higher (for local development)

### Required Accounts and Keys
- **OpenAI API Key**: For AI agent functionality
- **Ethereum RPC URL**: Infura, Alchemy, or similar provider
- **Ethereum Private Key**: For blockchain interactions
- **Semantic Scholar API Key**: (Optional) For enhanced paper discovery

## Quick Start (Development)

### 1. Clone and Setup
```bash
git clone <repository-url>
cd agentics
cp env.example .env
```

### 2. Configure Environment Variables
Edit `.env` file with your API keys and configuration:
```bash
# Required
OPENAI_API_KEY=your_openai_api_key_here
ETHEREUM_RPC_URL=https://mainnet.infura.io/v3/your_project_id
PRIVATE_KEY=your_ethereum_private_key_here

# Optional
SEMANTIC_SCHOLAR_API_KEY=your_semantic_scholar_api_key
```

### 3. Start with Docker Compose
```bash
docker-compose up -d
```

### 4. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Agent Dashboard**: http://localhost:8001
- **Grafana**: http://localhost:3001 (admin/admin)
- **Prometheus**: http://localhost:9090

## Local Development Setup

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set environment variables
export OPENAI_API_KEY=your_key_here
export DATABASE_URL=postgresql://postgres:password@localhost:5432/agentics
export REDIS_URL=redis://localhost:6379

# Start the backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Start the agent system (in another terminal)
python -m agent.main
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### Database Setup
```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# The database will be automatically initialized with the schema
# Check logs: docker-compose logs postgres
```

## Production Deployment

### Option 1: Kubernetes Deployment (Recommended)

#### 1. Prepare the Environment
```bash
# Ensure kubectl is configured for your cluster
kubectl cluster-info

# Create namespace
kubectl create namespace agentics
```

#### 2. Configure Secrets
Edit `infrastructure/kubernetes/secrets.yaml` with your actual values:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: agentics-secrets
  namespace: agentics
type: Opaque
stringData:
  openai-api-key: "your-actual-openai-key"
  ethereum-rpc-url: "your-actual-rpc-url"
  private-key: "your-actual-private-key"
  # ... other secrets
```

#### 3. Deploy Using the Script
```bash
# Make script executable
chmod +x scripts/deploy.sh

# Deploy everything
./scripts/deploy.sh latest deploy

# Or step by step:
./scripts/deploy.sh latest build    # Build images
./scripts/deploy.sh latest push     # Push to registry (if using remote registry)
./scripts/deploy.sh latest deploy   # Deploy to Kubernetes
```

#### 4. Verify Deployment
```bash
# Check pod status
kubectl get pods -n agentics

# Check services
kubectl get services -n agentics

# View logs
kubectl logs -f deployment/backend-deployment -n agentics

# Port forward for local access
kubectl port-forward service/frontend-service 3000:3000 -n agentics
```

### Option 2: Docker Swarm Deployment

#### 1. Initialize Swarm
```bash
docker swarm init
```

#### 2. Deploy Stack
```bash
# Create docker-compose.prod.yml for production settings
docker stack deploy -c docker-compose.yml agentics
```

#### 3. Monitor Services
```bash
docker service ls
docker service logs agentics_backend
```

### Option 3: Cloud Platform Deployment

#### AWS EKS
```bash
# Create EKS cluster
eksctl create cluster --name agentics --region us-west-2

# Configure kubectl
aws eks update-kubeconfig --region us-west-2 --name agentics

# Deploy using Kubernetes instructions above
```

#### Google GKE
```bash
# Create GKE cluster
gcloud container clusters create agentics --zone us-central1-a

# Get credentials
gcloud container clusters get-credentials agentics --zone us-central1-a

# Deploy using Kubernetes instructions above
```

#### Azure AKS
```bash
# Create AKS cluster
az aks create --resource-group myResourceGroup --name agentics --node-count 3

# Get credentials
az aks get-credentials --resource-group myResourceGroup --name agentics

# Deploy using Kubernetes instructions above
```

## Configuration Management

### Environment Variables

#### Backend Configuration
| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `OPENAI_API_KEY` | OpenAI API key for AI functionality | Yes | - |
| `DATABASE_URL` | PostgreSQL connection string | Yes | - |
| `REDIS_URL` | Redis connection string | Yes | - |
| `ETHEREUM_RPC_URL` | Ethereum RPC endpoint | Yes | - |
| `PRIVATE_KEY` | Ethereum private key | Yes | - |
| `MAX_CONCURRENT_AGENTS` | Maximum number of concurrent agents | No | 5 |
| `AGENT_TIMEOUT_SECONDS` | Agent timeout in seconds | No | 300 |
| `DEBUG` | Enable debug mode | No | false |

#### Frontend Configuration
| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | No | http://localhost:8000 |
| `NEXT_PUBLIC_WS_URL` | WebSocket URL | No | ws://localhost:8000 |
| `NEXT_PUBLIC_AGENT_URL` | Agent system URL | No | http://localhost:8001 |

### Scaling Configuration

#### Horizontal Pod Autoscaler (HPA)
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
  namespace: agentics
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend-deployment
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

#### Vertical Pod Autoscaler (VPA)
```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: backend-vpa
  namespace: agentics
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend-deployment
  updatePolicy:
    updateMode: "Auto"
```

## Monitoring and Observability

### Metrics Collection
The system automatically collects metrics for:
- HTTP request rates and latencies
- Agent performance and task completion
- WebSocket connection counts
- Database query performance
- Blockchain transaction status
- System resource usage

### Accessing Monitoring Tools

#### Grafana Dashboard
```bash
# Port forward to access Grafana
kubectl port-forward service/grafana-service 3001:3000 -n agentics

# Access at http://localhost:3001
# Default credentials: admin/admin
```

#### Prometheus Metrics
```bash
# Port forward to access Prometheus
kubectl port-forward service/prometheus-service 9090:9090 -n agentics

# Access at http://localhost:9090
```

### Custom Alerts
Configure alerts in `monitoring/alert_rules.yml`:
```yaml
groups:
- name: agentics.rules
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: High error rate detected
      
  - alert: AgentSystemDown
    expr: up{job="agent-system"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: Agent system is down
```

## Backup and Recovery

### Database Backup
```bash
# Create backup
kubectl exec -it deployment/postgres-deployment -n agentics -- pg_dump -U postgres agentics > backup.sql

# Restore backup
kubectl exec -i deployment/postgres-deployment -n agentics -- psql -U postgres agentics < backup.sql
```

### IPFS Data Backup
```bash
# Export IPFS data
kubectl exec -it deployment/ipfs-deployment -n agentics -- ipfs repo gc
kubectl exec -it deployment/ipfs-deployment -n agentics -- tar -czf /tmp/ipfs-backup.tar.gz /data/ipfs
```

## Troubleshooting

### Common Issues

#### 1. Agents Not Starting
```bash
# Check agent logs
kubectl logs deployment/agent-deployment -n agentics

# Common causes:
# - Missing OpenAI API key
# - Database connection issues
# - Insufficient resources
```

#### 2. WebSocket Connection Failures
```bash
# Check backend logs
kubectl logs deployment/backend-deployment -n agentics

# Check Redis connectivity
kubectl exec -it deployment/redis-deployment -n agentics -- redis-cli ping
```

#### 3. Blockchain Integration Issues
```bash
# Verify Ethereum connection
kubectl exec -it deployment/backend-deployment -n agentics -- python -c "
from web3 import Web3
w3 = Web3(Web3.HTTPProvider('$ETHEREUM_RPC_URL'))
print('Connected:', w3.is_connected())
print('Latest block:', w3.eth.block_number)
"
```

#### 4. Performance Issues
```bash
# Check resource usage
kubectl top pods -n agentics
kubectl top nodes

# Scale up if needed
kubectl scale deployment backend-deployment --replicas=5 -n agentics
```

### Log Analysis
```bash
# View all logs
kubectl logs -f -l app=backend -n agentics

# Filter logs by level
kubectl logs -f deployment/backend-deployment -n agentics | grep ERROR

# Export logs for analysis
kubectl logs deployment/backend-deployment -n agentics --since=1h > backend-logs.txt
```

## Security Considerations

### Production Security Checklist
- [ ] Use strong, unique passwords for all services
- [ ] Enable TLS/SSL for all external communications
- [ ] Implement proper RBAC in Kubernetes
- [ ] Regularly update container images
- [ ] Use network policies to restrict pod communication
- [ ] Enable audit logging
- [ ] Implement secrets rotation
- [ ] Use private container registries
- [ ] Enable container image scanning
- [ ] Implement proper backup encryption

### Network Security
```yaml
# Example NetworkPolicy
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: agentics-network-policy
  namespace: agentics
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: agentics
  egress:
  - to: []
    ports:
    - protocol: TCP
      port: 443  # HTTPS
    - protocol: TCP
      port: 53   # DNS
```

## Maintenance

### Regular Maintenance Tasks
1. **Weekly**: Review logs and metrics for anomalies
2. **Monthly**: Update container images and dependencies
3. **Quarterly**: Review and rotate secrets
4. **Annually**: Conduct security audits and penetration testing

### Update Procedures
```bash
# Update application
./scripts/deploy.sh v1.1.0 deploy

# Update Kubernetes components
kubectl apply -f infrastructure/kubernetes/

# Rollback if needed
kubectl rollout undo deployment/backend-deployment -n agentics
```

This deployment guide provides comprehensive instructions for deploying and maintaining the Agentics system across various environments, demonstrating production-ready deployment practices and operational excellence.
