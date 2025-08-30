"""
Blockchain Service for decentralized data integrity and verification.
Demonstrates Web3 integration and smart contract interaction.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from web3 import Web3, AsyncWeb3
from web3.middleware import geth_poa_middleware
from eth_account import Account
import ipfshttpclient

from app.core.config import get_settings


@dataclass
class ResearchRecord:
    """Represents a research record on the blockchain."""
    record_id: str
    researcher_address: str
    ipfs_hash: str
    metadata_hash: str
    timestamp: int
    verified: bool = False
    citations: int = 0


@dataclass
class KnowledgeGraphNode:
    """Represents a node in the decentralized knowledge graph."""
    node_id: str
    content_hash: str
    node_type: str  # 'paper', 'concept', 'author', 'institution'
    connections: List[str]
    metadata: Dict[str, Any]
    created_at: int
    updated_at: int


class BlockchainService:
    """
    Service for blockchain integration and decentralized data management.
    Demonstrates smart contract interaction and IPFS integration.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.w3: Optional[Web3] = None
        self.account: Optional[Account] = None
        self.ipfs_client: Optional[ipfshttpclient.Client] = None
        
        # Smart contract addresses (would be deployed contracts)
        self.research_registry_address = "0x1234567890123456789012345678901234567890"
        self.knowledge_graph_address = "0x0987654321098765432109876543210987654321"
        
        # Contract ABIs (simplified for demo)
        self.research_registry_abi = [
            {
                "inputs": [
                    {"name": "ipfsHash", "type": "string"},
                    {"name": "metadataHash", "type": "bytes32"},
                    {"name": "researchType", "type": "uint8"}
                ],
                "name": "submitResearch",
                "outputs": [{"name": "recordId", "type": "uint256"}],
                "type": "function"
            },
            {
                "inputs": [{"name": "recordId", "type": "uint256"}],
                "name": "verifyResearch",
                "outputs": [{"name": "success", "type": "bool"}],
                "type": "function"
            },
            {
                "inputs": [{"name": "recordId", "type": "uint256"}],
                "name": "getResearchRecord",
                "outputs": [
                    {"name": "researcher", "type": "address"},
                    {"name": "ipfsHash", "type": "string"},
                    {"name": "metadataHash", "type": "bytes32"},
                    {"name": "timestamp", "type": "uint256"},
                    {"name": "verified", "type": "bool"}
                ],
                "type": "function"
            }
        ]
        
        self.knowledge_graph_abi = [
            {
                "inputs": [
                    {"name": "contentHash", "type": "bytes32"},
                    {"name": "nodeType", "type": "uint8"},
                    {"name": "connections", "type": "uint256[]"},
                    {"name": "metadataUri", "type": "string"}
                ],
                "name": "createNode",
                "outputs": [{"name": "nodeId", "type": "uint256"}],
                "type": "function"
            },
            {
                "inputs": [
                    {"name": "nodeId", "type": "uint256"},
                    {"name": "targetNodeId", "type": "uint256"},
                    {"name": "connectionType", "type": "uint8"}
                ],
                "name": "addConnection",
                "outputs": [{"name": "success", "type": "bool"}],
                "type": "function"
            }
        ]
        
        self.logger = logging.getLogger("blockchain_service")
    
    async def initialize(self):
        """Initialize blockchain connection and IPFS client."""
        try:
            # Initialize Web3 connection
            self.w3 = Web3(Web3.HTTPProvider(self.settings.ethereum_rpc_url))
            
            # Add PoA middleware for testnets
            self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            # Initialize account
            self.account = Account.from_key(self.settings.private_key)
            
            # Initialize IPFS client
            self.ipfs_client = ipfshttpclient.connect(self.settings.ipfs_api_url)
            
            # Verify connections
            if not self.w3.is_connected():
                raise ConnectionError("Failed to connect to Ethereum network")
            
            self.logger.info(f"Blockchain service initialized - Account: {self.account.address}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize blockchain service: {str(e)}")
            raise
    
    async def shutdown(self):
        """Cleanup blockchain service resources."""
        if self.ipfs_client:
            self.ipfs_client.close()
        
        self.logger.info("Blockchain service shutdown complete")
    
    async def store_research_on_ipfs(self, research_data: Dict[str, Any]) -> str:
        """Store research data on IPFS and return hash."""
        try:
            # Convert research data to JSON
            json_data = json.dumps(research_data, indent=2, default=str)
            
            # Add to IPFS
            result = self.ipfs_client.add_json(research_data)
            ipfs_hash = result
            
            self.logger.info(f"Research data stored on IPFS: {ipfs_hash}")
            return ipfs_hash
            
        except Exception as e:
            self.logger.error(f"Error storing research on IPFS: {str(e)}")
            raise
    
    async def retrieve_research_from_ipfs(self, ipfs_hash: str) -> Dict[str, Any]:
        """Retrieve research data from IPFS."""
        try:
            # Get data from IPFS
            research_data = self.ipfs_client.get_json(ipfs_hash)
            
            self.logger.info(f"Research data retrieved from IPFS: {ipfs_hash}")
            return research_data
            
        except Exception as e:
            self.logger.error(f"Error retrieving research from IPFS: {str(e)}")
            raise
    
    async def submit_research_to_blockchain(
        self,
        research_data: Dict[str, Any],
        research_type: int = 0
    ) -> str:
        """Submit research to blockchain registry."""
        try:
            # Store research data on IPFS first
            ipfs_hash = await self.store_research_on_ipfs(research_data)
            
            # Create metadata hash
            metadata = {
                "title": research_data.get("title", ""),
                "authors": research_data.get("authors", []),
                "abstract": research_data.get("abstract", ""),
                "keywords": research_data.get("keywords", []),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            metadata_json = json.dumps(metadata, sort_keys=True)
            metadata_hash = Web3.keccak(text=metadata_json)
            
            # Get contract instance
            contract = self.w3.eth.contract(
                address=self.research_registry_address,
                abi=self.research_registry_abi
            )
            
            # Build transaction
            transaction = contract.functions.submitResearch(
                ipfs_hash,
                metadata_hash,
                research_type
            ).build_transaction({
                'from': self.account.address,
                'gas': 500000,
                'gasPrice': self.w3.to_wei('20', 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(self.account.address)
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.settings.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            # Extract record ID from logs (simplified)
            record_id = str(receipt.transactionHash.hex())
            
            self.logger.info(f"Research submitted to blockchain - Record ID: {record_id}")
            return record_id
            
        except Exception as e:
            self.logger.error(f"Error submitting research to blockchain: {str(e)}")
            raise
    
    async def verify_research_record(self, record_id: str) -> bool:
        """Verify a research record on the blockchain."""
        try:
            # Get contract instance
            contract = self.w3.eth.contract(
                address=self.research_registry_address,
                abi=self.research_registry_abi
            )
            
            # Build verification transaction
            transaction = contract.functions.verifyResearch(
                int(record_id, 16)  # Convert hex to int
            ).build_transaction({
                'from': self.account.address,
                'gas': 200000,
                'gasPrice': self.w3.to_wei('20', 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(self.account.address)
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.settings.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            success = receipt.status == 1
            
            self.logger.info(f"Research verification {'successful' if success else 'failed'}: {record_id}")
            return success
            
        except Exception as e:
            self.logger.error(f"Error verifying research record: {str(e)}")
            return False
    
    async def get_research_record(self, record_id: str) -> Optional[ResearchRecord]:
        """Retrieve a research record from the blockchain."""
        try:
            # Get contract instance
            contract = self.w3.eth.contract(
                address=self.research_registry_address,
                abi=self.research_registry_abi
            )
            
            # Call contract function
            result = contract.functions.getResearchRecord(
                int(record_id, 16)
            ).call()
            
            researcher_address, ipfs_hash, metadata_hash, timestamp, verified = result
            
            record = ResearchRecord(
                record_id=record_id,
                researcher_address=researcher_address,
                ipfs_hash=ipfs_hash,
                metadata_hash=metadata_hash.hex(),
                timestamp=timestamp,
                verified=verified
            )
            
            self.logger.info(f"Retrieved research record: {record_id}")
            return record
            
        except Exception as e:
            self.logger.error(f"Error retrieving research record: {str(e)}")
            return None
    
    async def create_knowledge_graph_node(
        self,
        content: Dict[str, Any],
        node_type: str,
        connections: List[str] = None
    ) -> str:
        """Create a new node in the decentralized knowledge graph."""
        try:
            connections = connections or []
            
            # Store content on IPFS
            content_hash = await self.store_research_on_ipfs(content)
            content_hash_bytes = Web3.keccak(text=content_hash)
            
            # Create metadata URI
            metadata = {
                "node_type": node_type,
                "created_at": datetime.utcnow().isoformat(),
                "content_preview": str(content)[:200] + "..." if len(str(content)) > 200 else str(content)
            }
            
            metadata_uri = await self.store_research_on_ipfs(metadata)
            
            # Map node type to integer
            node_type_map = {
                "paper": 0,
                "concept": 1,
                "author": 2,
                "institution": 3,
                "methodology": 4,
                "dataset": 5
            }
            
            node_type_int = node_type_map.get(node_type, 0)
            
            # Convert connection IDs to integers
            connection_ints = [int(conn_id, 16) if isinstance(conn_id, str) else conn_id for conn_id in connections]
            
            # Get contract instance
            contract = self.w3.eth.contract(
                address=self.knowledge_graph_address,
                abi=self.knowledge_graph_abi
            )
            
            # Build transaction
            transaction = contract.functions.createNode(
                content_hash_bytes,
                node_type_int,
                connection_ints,
                metadata_uri
            ).build_transaction({
                'from': self.account.address,
                'gas': 600000,
                'gasPrice': self.w3.to_wei('20', 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(self.account.address)
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.settings.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            # Extract node ID from logs (simplified)
            node_id = str(receipt.transactionHash.hex())
            
            self.logger.info(f"Knowledge graph node created: {node_id}")
            return node_id
            
        except Exception as e:
            self.logger.error(f"Error creating knowledge graph node: {str(e)}")
            raise
    
    async def add_knowledge_graph_connection(
        self,
        node_id: str,
        target_node_id: str,
        connection_type: str = "related"
    ) -> bool:
        """Add a connection between two nodes in the knowledge graph."""
        try:
            # Map connection type to integer
            connection_type_map = {
                "related": 0,
                "cites": 1,
                "extends": 2,
                "contradicts": 3,
                "supports": 4,
                "authored_by": 5,
                "affiliated_with": 6
            }
            
            connection_type_int = connection_type_map.get(connection_type, 0)
            
            # Get contract instance
            contract = self.w3.eth.contract(
                address=self.knowledge_graph_address,
                abi=self.knowledge_graph_abi
            )
            
            # Build transaction
            transaction = contract.functions.addConnection(
                int(node_id, 16),
                int(target_node_id, 16),
                connection_type_int
            ).build_transaction({
                'from': self.account.address,
                'gas': 300000,
                'gasPrice': self.w3.to_wei('20', 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(self.account.address)
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.settings.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            success = receipt.status == 1
            
            self.logger.info(f"Knowledge graph connection {'added' if success else 'failed'}: {node_id} -> {target_node_id}")
            return success
            
        except Exception as e:
            self.logger.error(f"Error adding knowledge graph connection: {str(e)}")
            return False
    
    async def get_account_balance(self) -> float:
        """Get the current account balance in ETH."""
        try:
            balance_wei = self.w3.eth.get_balance(self.account.address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            
            return float(balance_eth)
            
        except Exception as e:
            self.logger.error(f"Error getting account balance: {str(e)}")
            return 0.0
    
    async def get_network_info(self) -> Dict[str, Any]:
        """Get information about the connected blockchain network."""
        try:
            latest_block = self.w3.eth.get_block('latest')
            
            return {
                "network_id": self.w3.net.version,
                "latest_block": latest_block.number,
                "gas_price": self.w3.from_wei(self.w3.eth.gas_price, 'gwei'),
                "account_address": self.account.address,
                "account_balance": await self.get_account_balance(),
                "connected": self.w3.is_connected()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting network info: {str(e)}")
            return {"connected": False, "error": str(e)}
    
    async def validate_research_integrity(self, research_data: Dict[str, Any], record_id: str) -> bool:
        """Validate the integrity of research data against blockchain record."""
        try:
            # Get the blockchain record
            record = await self.get_research_record(record_id)
            
            if not record:
                return False
            
            # Retrieve original data from IPFS
            original_data = await self.retrieve_research_from_ipfs(record.ipfs_hash)
            
            # Compare key fields
            integrity_checks = [
                research_data.get("title") == original_data.get("title"),
                research_data.get("authors") == original_data.get("authors"),
                research_data.get("abstract") == original_data.get("abstract")
            ]
            
            is_valid = all(integrity_checks)
            
            self.logger.info(f"Research integrity validation {'passed' if is_valid else 'failed'}: {record_id}")
            return is_valid
            
        except Exception as e:
            self.logger.error(f"Error validating research integrity: {str(e)}")
            return False
    
    async def get_research_citations(self, record_id: str) -> List[str]:
        """Get citations for a research record (simplified implementation)."""
        try:
            # In a real implementation, this would query the knowledge graph
            # for nodes that cite this research record
            
            # For demo purposes, return mock citations
            citations = [
                f"citation_{record_id}_1",
                f"citation_{record_id}_2",
                f"citation_{record_id}_3"
            ]
            
            self.logger.info(f"Retrieved {len(citations)} citations for record: {record_id}")
            return citations
            
        except Exception as e:
            self.logger.error(f"Error getting research citations: {str(e)}")
            return []
    
    async def create_research_collaboration(
        self,
        collaborators: List[str],
        research_proposal: Dict[str, Any]
    ) -> str:
        """Create a collaborative research proposal on the blockchain."""
        try:
            # Store proposal on IPFS
            proposal_data = {
                "collaborators": collaborators,
                "proposal": research_proposal,
                "created_at": datetime.utcnow().isoformat(),
                "status": "proposed"
            }
            
            ipfs_hash = await self.store_research_on_ipfs(proposal_data)
            
            # Create knowledge graph node for the collaboration
            collaboration_id = await self.create_knowledge_graph_node(
                content=proposal_data,
                node_type="collaboration"
            )
            
            self.logger.info(f"Research collaboration created: {collaboration_id}")
            return collaboration_id
            
        except Exception as e:
            self.logger.error(f"Error creating research collaboration: {str(e)}")
            raise
