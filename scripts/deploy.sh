#!/bin/bash

# Deployment script for Agentics - Decentralized Research Assistant Agent
# Demonstrates infrastructure automation and deployment practices

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="agentics"
NAMESPACE="agentics"
DOCKER_REGISTRY="your-registry.com"
VERSION=${1:-"latest"}

# Functions
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

success() {
    echo -e "${GREEN}[SUCCESS] $1${NC}"
}

warning() {
    echo -e "${YELLOW}[WARNING] $1${NC}"
}

error() {
    echo -e "${RED}[ERROR] $1${NC}"
    exit 1
}

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check if Docker is installed and running
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed"
    fi
    
    if ! docker info &> /dev/null; then
        error "Docker is not running"
    fi
    
    # Check if kubectl is installed
    if ! command -v kubectl &> /dev/null; then
        error "kubectl is not installed"
    fi
    
    # Check if Kubernetes cluster is accessible
    if ! kubectl cluster-info &> /dev/null; then
        error "Cannot connect to Kubernetes cluster"
    fi
    
    success "Prerequisites check passed"
}

# Build Docker images
build_images() {
    log "Building Docker images..."
    
    # Build backend image
    log "Building backend image..."
    docker build -t ${DOCKER_REGISTRY}/${PROJECT_NAME}/backend:${VERSION} ./backend/
    
    # Build frontend image
    log "Building frontend image..."
    docker build -t ${DOCKER_REGISTRY}/${PROJECT_NAME}/frontend:${VERSION} ./frontend/
    
    success "Docker images built successfully"
}

# Push images to registry
push_images() {
    log "Pushing images to registry..."
    
    # Login to registry (if needed)
    # docker login ${DOCKER_REGISTRY}
    
    docker push ${DOCKER_REGISTRY}/${PROJECT_NAME}/backend:${VERSION}
    docker push ${DOCKER_REGISTRY}/${PROJECT_NAME}/frontend:${VERSION}
    
    success "Images pushed to registry"
}

# Deploy to Kubernetes
deploy_kubernetes() {
    log "Deploying to Kubernetes..."
    
    # Create namespace if it doesn't exist
    kubectl create namespace ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -
    
    # Apply secrets (make sure to update with real values)
    log "Applying secrets..."
    kubectl apply -f infrastructure/kubernetes/secrets.yaml
    
    # Deploy PostgreSQL
    log "Deploying PostgreSQL..."
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres-deployment
  namespace: ${NAMESPACE}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15
        env:
        - name: POSTGRES_DB
          value: agentics
        - name: POSTGRES_USER
          value: postgres
        - name: POSTGRES_PASSWORD
          value: password
        ports:
        - containerPort: 5432
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        - name: init-sql
          mountPath: /docker-entrypoint-initdb.d
      volumes:
      - name: postgres-storage
        emptyDir: {}
      - name: init-sql
        configMap:
          name: postgres-init
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-service
  namespace: ${NAMESPACE}
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
EOF

    # Deploy Redis
    log "Deploying Redis..."
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis-deployment
  namespace: ${NAMESPACE}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        ports:
        - containerPort: 6379
---
apiVersion: v1
kind: Service
metadata:
  name: redis-service
  namespace: ${NAMESPACE}
spec:
  selector:
    app: redis
  ports:
  - port: 6379
    targetPort: 6379
EOF

    # Deploy IPFS
    log "Deploying IPFS..."
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ipfs-deployment
  namespace: ${NAMESPACE}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ipfs
  template:
    metadata:
      labels:
        app: ipfs
    spec:
      containers:
      - name: ipfs
        image: ipfs/kubo:latest
        ports:
        - containerPort: 4001
        - containerPort: 5001
        - containerPort: 8080
---
apiVersion: v1
kind: Service
metadata:
  name: ipfs-service
  namespace: ${NAMESPACE}
spec:
  selector:
    app: ipfs
  ports:
  - name: swarm
    port: 4001
    targetPort: 4001
  - name: api
    port: 5001
    targetPort: 5001
  - name: gateway
    port: 8080
    targetPort: 8080
EOF

    # Wait for dependencies to be ready
    log "Waiting for dependencies to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/postgres-deployment -n ${NAMESPACE}
    kubectl wait --for=condition=available --timeout=300s deployment/redis-deployment -n ${NAMESPACE}
    kubectl wait --for=condition=available --timeout=300s deployment/ipfs-deployment -n ${NAMESPACE}
    
    # Create ConfigMap for database initialization
    kubectl create configmap postgres-init --from-file=database/init.sql -n ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -
    
    # Deploy application components
    log "Deploying application components..."
    
    # Update image tags in deployment files
    sed "s|agentics/backend:latest|${DOCKER_REGISTRY}/${PROJECT_NAME}/backend:${VERSION}|g" infrastructure/kubernetes/backend-deployment.yaml | kubectl apply -f -
    sed "s|agentics/backend:latest|${DOCKER_REGISTRY}/${PROJECT_NAME}/backend:${VERSION}|g" infrastructure/kubernetes/agent-deployment.yaml | kubectl apply -f -
    sed "s|agentics/frontend:latest|${DOCKER_REGISTRY}/${PROJECT_NAME}/frontend:${VERSION}|g" infrastructure/kubernetes/frontend-deployment.yaml | kubectl apply -f -
    
    # Wait for deployments to be ready
    log "Waiting for deployments to be ready..."
    kubectl wait --for=condition=available --timeout=600s deployment/backend-deployment -n ${NAMESPACE}
    kubectl wait --for=condition=available --timeout=600s deployment/agent-deployment -n ${NAMESPACE}
    kubectl wait --for=condition=available --timeout=600s deployment/frontend-deployment -n ${NAMESPACE}
    
    success "Kubernetes deployment completed"
}

# Deploy monitoring stack
deploy_monitoring() {
    log "Deploying monitoring stack..."
    
    # Deploy Prometheus
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prometheus-deployment
  namespace: ${NAMESPACE}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: prometheus
  template:
    metadata:
      labels:
        app: prometheus
    spec:
      containers:
      - name: prometheus
        image: prom/prometheus:latest
        ports:
        - containerPort: 9090
        volumeMounts:
        - name: prometheus-config
          mountPath: /etc/prometheus
      volumes:
      - name: prometheus-config
        configMap:
          name: prometheus-config
---
apiVersion: v1
kind: Service
metadata:
  name: prometheus-service
  namespace: ${NAMESPACE}
spec:
  selector:
    app: prometheus
  ports:
  - port: 9090
    targetPort: 9090
EOF

    # Deploy Grafana
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: grafana-deployment
  namespace: ${NAMESPACE}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: grafana
  template:
    metadata:
      labels:
        app: grafana
    spec:
      containers:
      - name: grafana
        image: grafana/grafana:latest
        ports:
        - containerPort: 3000
        env:
        - name: GF_SECURITY_ADMIN_PASSWORD
          value: admin
---
apiVersion: v1
kind: Service
metadata:
  name: grafana-service
  namespace: ${NAMESPACE}
spec:
  selector:
    app: grafana
  ports:
  - port: 3000
    targetPort: 3000
  type: LoadBalancer
EOF

    # Create ConfigMaps for monitoring configuration
    kubectl create configmap prometheus-config --from-file=monitoring/prometheus.yml -n ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -
    
    success "Monitoring stack deployed"
}

# Verify deployment
verify_deployment() {
    log "Verifying deployment..."
    
    # Check pod status
    kubectl get pods -n ${NAMESPACE}
    
    # Check services
    kubectl get services -n ${NAMESPACE}
    
    # Get frontend service URL
    FRONTEND_URL=$(kubectl get service frontend-service -n ${NAMESPACE} -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
    
    if [ -n "$FRONTEND_URL" ]; then
        success "Deployment verified! Frontend available at: http://${FRONTEND_URL}:3000"
    else
        warning "Frontend service is still provisioning. Check with: kubectl get service frontend-service -n ${NAMESPACE}"
    fi
    
    # Display useful commands
    log "Useful commands:"
    echo "  View logs: kubectl logs -f deployment/backend-deployment -n ${NAMESPACE}"
    echo "  Port forward: kubectl port-forward service/frontend-service 3000:3000 -n ${NAMESPACE}"
    echo "  Scale agents: kubectl scale deployment agent-deployment --replicas=5 -n ${NAMESPACE}"
    echo "  Monitor: kubectl port-forward service/grafana-service 3001:3000 -n ${NAMESPACE}"
}

# Cleanup function
cleanup() {
    log "Cleaning up deployment..."
    kubectl delete namespace ${NAMESPACE} --ignore-not-found=true
    success "Cleanup completed"
}

# Main deployment function
main() {
    log "Starting deployment of ${PROJECT_NAME} version ${VERSION}"
    
    case "${2:-deploy}" in
        "build")
            check_prerequisites
            build_images
            ;;
        "push")
            push_images
            ;;
        "deploy")
            check_prerequisites
            build_images
            # push_images  # Uncomment if using remote registry
            deploy_kubernetes
            deploy_monitoring
            verify_deployment
            ;;
        "cleanup")
            cleanup
            ;;
        *)
            echo "Usage: $0 [version] [build|push|deploy|cleanup]"
            echo "  version: Docker image version (default: latest)"
            echo "  action: build, push, deploy, or cleanup (default: deploy)"
            exit 1
            ;;
    esac
    
    success "Operation completed successfully!"
}

# Run main function
main "$@"
