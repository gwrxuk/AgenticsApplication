-- Initialize database for Agentics application
-- Demonstrates database schema design for agent systems

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Agents table
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    agent_type VARCHAR(100) NOT NULL,
    capabilities JSONB DEFAULT '[]',
    status VARCHAR(50) DEFAULT 'idle',
    config JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tasks table
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id VARCHAR(255) UNIQUE NOT NULL,
    agent_id VARCHAR(255) REFERENCES agents(agent_id),
    description TEXT NOT NULL,
    priority INTEGER DEFAULT 2,
    status VARCHAR(50) DEFAULT 'pending',
    metadata JSONB DEFAULT '{}',
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    deadline TIMESTAMP WITH TIME ZONE
);

-- Research papers table
CREATE TABLE research_papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paper_id VARCHAR(255) UNIQUE NOT NULL,
    title TEXT NOT NULL,
    authors JSONB DEFAULT '[]',
    abstract TEXT,
    url VARCHAR(500),
    doi VARCHAR(255),
    published_date TIMESTAMP WITH TIME ZONE,
    categories JSONB DEFAULT '[]',
    keywords JSONB DEFAULT '[]',
    relevance_score DECIMAL(3,2) DEFAULT 0.0,
    citations INTEGER DEFAULT 0,
    discovered_by VARCHAR(255) REFERENCES agents(agent_id),
    ipfs_hash VARCHAR(255),
    blockchain_record_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Knowledge graph nodes table
CREATE TABLE knowledge_nodes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    node_id VARCHAR(255) UNIQUE NOT NULL,
    node_type VARCHAR(100) NOT NULL,
    content_hash VARCHAR(255),
    metadata JSONB DEFAULT '{}',
    blockchain_node_id VARCHAR(255),
    created_by VARCHAR(255) REFERENCES agents(agent_id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Knowledge graph connections table
CREATE TABLE knowledge_connections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_node_id VARCHAR(255) REFERENCES knowledge_nodes(node_id),
    target_node_id VARCHAR(255) REFERENCES knowledge_nodes(node_id),
    connection_type VARCHAR(100) NOT NULL,
    strength DECIMAL(3,2) DEFAULT 1.0,
    metadata JSONB DEFAULT '{}',
    created_by VARCHAR(255) REFERENCES agents(agent_id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_node_id, target_node_id, connection_type)
);

-- Agent metrics table
CREATE TABLE agent_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id VARCHAR(255) REFERENCES agents(agent_id),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10,4),
    metadata JSONB DEFAULT '{}',
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Blockchain records table
CREATE TABLE blockchain_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    record_id VARCHAR(255) UNIQUE NOT NULL,
    record_type VARCHAR(100) NOT NULL,
    transaction_hash VARCHAR(255),
    block_number BIGINT,
    contract_address VARCHAR(255),
    ipfs_hash VARCHAR(255),
    metadata_hash VARCHAR(255),
    verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    verified_at TIMESTAMP WITH TIME ZONE
);

-- Collaboration sessions table
CREATE TABLE collaboration_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    participants JSONB DEFAULT '[]',
    research_topic VARCHAR(500),
    status VARCHAR(50) DEFAULT 'active',
    metadata JSONB DEFAULT '{}',
    blockchain_proposal_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- WebSocket connections table (for tracking active connections)
CREATE TABLE websocket_connections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id VARCHAR(255) UNIQUE NOT NULL,
    user_agent TEXT,
    ip_address INET,
    subscriptions JSONB DEFAULT '[]',
    connected_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_agents_status ON agents(status);
CREATE INDEX idx_agents_type ON agents(agent_type);
CREATE INDEX idx_tasks_agent_id ON tasks(agent_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_priority ON tasks(priority);
CREATE INDEX idx_papers_discovered_by ON research_papers(discovered_by);
CREATE INDEX idx_papers_published_date ON research_papers(published_date);
CREATE INDEX idx_papers_relevance_score ON research_papers(relevance_score);
CREATE INDEX idx_knowledge_nodes_type ON knowledge_nodes(node_type);
CREATE INDEX idx_knowledge_connections_source ON knowledge_connections(source_node_id);
CREATE INDEX idx_knowledge_connections_target ON knowledge_connections(target_node_id);
CREATE INDEX idx_agent_metrics_agent_id ON agent_metrics(agent_id);
CREATE INDEX idx_agent_metrics_recorded_at ON agent_metrics(recorded_at);
CREATE INDEX idx_blockchain_records_type ON blockchain_records(record_type);
CREATE INDEX idx_blockchain_records_verified ON blockchain_records(verified);

-- Create views for common queries
CREATE VIEW active_agents AS
SELECT 
    agent_id,
    name,
    agent_type,
    status,
    capabilities,
    last_activity,
    EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - last_activity)) as seconds_since_activity
FROM agents 
WHERE status IN ('idle', 'working');

CREATE VIEW agent_performance AS
SELECT 
    a.agent_id,
    a.name,
    COUNT(t.id) as total_tasks,
    COUNT(CASE WHEN t.status = 'completed' THEN 1 END) as completed_tasks,
    COUNT(CASE WHEN t.status = 'failed' THEN 1 END) as failed_tasks,
    COALESCE(
        COUNT(CASE WHEN t.status = 'completed' THEN 1 END)::DECIMAL / 
        NULLIF(COUNT(CASE WHEN t.status IN ('completed', 'failed') THEN 1 END), 0),
        0
    ) as success_rate,
    AVG(
        CASE WHEN t.completed_at IS NOT NULL AND t.started_at IS NOT NULL 
        THEN EXTRACT(EPOCH FROM (t.completed_at - t.started_at))
        END
    ) as avg_task_duration_seconds
FROM agents a
LEFT JOIN tasks t ON a.agent_id = t.agent_id
GROUP BY a.agent_id, a.name;

CREATE VIEW research_discovery_stats AS
SELECT 
    rp.discovered_by as agent_id,
    COUNT(*) as papers_discovered,
    AVG(rp.relevance_score) as avg_relevance_score,
    COUNT(CASE WHEN rp.blockchain_record_id IS NOT NULL THEN 1 END) as papers_on_blockchain,
    MAX(rp.created_at) as last_discovery
FROM research_papers rp
GROUP BY rp.discovered_by;

-- Insert sample data for demonstration
INSERT INTO agents (agent_id, name, description, agent_type, capabilities, status) VALUES
('agent-001', 'Research Agent Alpha', 'Specialized in machine learning research', 'research', '["arxiv_search", "paper_analysis", "content_summarization"]', 'idle'),
('agent-002', 'Research Agent Beta', 'Focused on biotechnology research', 'research', '["pubmed_search", "biotech_analysis", "gene_research"]', 'idle'),
('agent-003', 'Research Agent Gamma', 'Blockchain and decentralized systems expert', 'research', '["blockchain_analysis", "consensus_research", "defi_analysis"]', 'idle');

-- Create functions for common operations
CREATE OR REPLACE FUNCTION update_agent_activity(p_agent_id VARCHAR(255))
RETURNS VOID AS $$
BEGIN
    UPDATE agents 
    SET last_activity = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
    WHERE agent_id = p_agent_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION get_agent_workload(p_agent_id VARCHAR(255))
RETURNS INTEGER AS $$
BEGIN
    RETURN (
        SELECT COUNT(*) 
        FROM tasks 
        WHERE agent_id = p_agent_id AND status IN ('pending', 'in_progress')
    );
END;
$$ LANGUAGE plpgsql;

-- Create triggers for automatic timestamp updates
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_agents_updated_at BEFORE UPDATE ON agents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_research_papers_updated_at BEFORE UPDATE ON research_papers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_knowledge_nodes_updated_at BEFORE UPDATE ON knowledge_nodes
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions (adjust as needed for your environment)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO agentics_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO agentics_user;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO agentics_user;
