"""
Research Agent specialized in autonomous scientific paper discovery and analysis.
Demonstrates domain-specific agent capabilities and research automation.
"""

import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

import arxiv
import httpx
from bs4 import BeautifulSoup
import feedparser

from .base_agent import BaseAgent, AgentTask, TaskPriority
from app.core.config import get_settings


@dataclass
class ResearchPaper:
    """Represents a research paper with metadata."""
    title: str
    authors: List[str]
    abstract: str
    url: str
    published_date: datetime
    categories: List[str]
    doi: Optional[str] = None
    citations: int = 0
    keywords: List[str] = None
    summary: Optional[str] = None
    relevance_score: float = 0.0


class ResearchAgent(BaseAgent):
    """
    Autonomous agent specialized in research paper discovery and analysis.
    Demonstrates advanced search capabilities, content analysis, and knowledge synthesis.
    """
    
    def __init__(self, agent_id: str, research_domains: List[str]):
        super().__init__(
            agent_id=agent_id,
            name=f"Research Agent {agent_id[-4:]}",
            description="Autonomous research paper discovery and analysis",
            capabilities=[
                "arxiv_search",
                "pubmed_search",
                "paper_analysis",
                "content_summarization",
                "keyword_extraction",
                "relevance_scoring",
                "trend_analysis",
                "citation_analysis"
            ]
        )
        
        self.research_domains = research_domains
        self.settings = get_settings()
        
        # Research-specific memory
        self.discovered_papers: List[ResearchPaper] = []
        self.search_history: List[Dict[str, Any]] = []
        self.domain_expertise: Dict[str, float] = {domain: 0.5 for domain in research_domains}
        
        # API clients
        self.arxiv_client = arxiv.Client()
        self.http_client = httpx.AsyncClient(timeout=30.0)
        
        self.logger = logging.getLogger(f"research_agent.{self.agent_id}")
    
    async def initialize(self):
        """Initialize research agent resources."""
        self.logger.info(f"Initializing research agent for domains: {self.research_domains}")
        
        # Load domain-specific knowledge
        await self._load_domain_knowledge()
        
        # Setup periodic research tasks
        await self._schedule_periodic_research()
        
        self.logger.info("Research agent initialization complete")
    
    async def shutdown(self):
        """Cleanup research agent resources."""
        await self.http_client.aclose()
        self.logger.info("Research agent shutdown complete")
    
    async def _load_domain_knowledge(self):
        """Load existing knowledge about research domains."""
        for domain in self.research_domains:
            # Store domain-specific search strategies
            self.memory.remember(
                f"search_strategy_{domain}",
                self._get_domain_search_strategy(domain),
                "long_term"
            )
            
            # Store common keywords for each domain
            self.memory.remember(
                f"keywords_{domain}",
                self._get_domain_keywords(domain),
                "long_term"
            )
    
    def _get_domain_search_strategy(self, domain: str) -> Dict[str, Any]:
        """Get search strategy for a specific research domain."""
        strategies = {
            "machine_learning": {
                "primary_sources": ["arxiv", "neurips", "icml"],
                "key_categories": ["cs.LG", "cs.AI", "stat.ML"],
                "search_terms": ["neural networks", "deep learning", "reinforcement learning"],
                "exclusions": ["survey", "review only"]
            },
            "biotechnology": {
                "primary_sources": ["pubmed", "nature", "science"],
                "key_categories": ["q-bio", "physics.bio-ph"],
                "search_terms": ["CRISPR", "gene therapy", "bioengineering"],
                "exclusions": ["clinical trial", "case study"]
            },
            "blockchain": {
                "primary_sources": ["arxiv", "ieee", "acm"],
                "key_categories": ["cs.CR", "cs.DC"],
                "search_terms": ["consensus", "smart contracts", "DeFi"],
                "exclusions": ["cryptocurrency price", "trading"]
            }
        }
        
        return strategies.get(domain, {
            "primary_sources": ["arxiv"],
            "key_categories": ["cs"],
            "search_terms": [domain],
            "exclusions": []
        })
    
    def _get_domain_keywords(self, domain: str) -> List[str]:
        """Get relevant keywords for a research domain."""
        keyword_sets = {
            "machine_learning": [
                "neural network", "deep learning", "transformer", "attention",
                "reinforcement learning", "supervised learning", "unsupervised learning",
                "computer vision", "natural language processing", "optimization"
            ],
            "biotechnology": [
                "CRISPR", "gene editing", "protein folding", "synthetic biology",
                "bioengineering", "genomics", "proteomics", "bioinformatics",
                "drug discovery", "therapeutic targets"
            ],
            "blockchain": [
                "consensus algorithm", "smart contract", "decentralized",
                "cryptocurrency", "DeFi", "NFT", "proof of stake",
                "proof of work", "layer 2", "scalability"
            ]
        }
        
        return keyword_sets.get(domain, [domain])
    
    async def _schedule_periodic_research(self):
        """Schedule periodic autonomous research tasks."""
        for domain in self.research_domains:
            task = AgentTask(
                description=f"Discover new research papers in {domain}",
                priority=TaskPriority.MEDIUM,
                metadata={
                    "domain": domain,
                    "task_type": "periodic_discovery",
                    "max_papers": 10
                }
            )
            await self.add_task(task)
    
    async def discover_papers(
        self,
        query: str,
        max_results: int = 20,
        sources: List[str] = None
    ) -> List[ResearchPaper]:
        """Discover research papers based on query."""
        sources = sources or ["arxiv", "pubmed"]
        all_papers = []
        
        for source in sources:
            try:
                if source == "arxiv":
                    papers = await self._search_arxiv(query, max_results // len(sources))
                elif source == "pubmed":
                    papers = await self._search_pubmed(query, max_results // len(sources))
                else:
                    continue
                
                all_papers.extend(papers)
                
            except Exception as e:
                self.logger.error(f"Error searching {source}: {str(e)}")
        
        # Remove duplicates and sort by relevance
        unique_papers = self._deduplicate_papers(all_papers)
        scored_papers = await self._score_relevance(unique_papers, query)
        
        # Store in memory
        self.discovered_papers.extend(scored_papers)
        self.memory.remember(
            f"last_search_{datetime.utcnow().strftime('%Y%m%d')}",
            {
                "query": query,
                "results_count": len(scored_papers),
                "timestamp": datetime.utcnow().isoformat()
            },
            "episodic"
        )
        
        return scored_papers
    
    async def _search_arxiv(self, query: str, max_results: int) -> List[ResearchPaper]:
        """Search arXiv for research papers."""
        try:
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending
            )
            
            papers = []
            async for result in self.arxiv_client.results(search):
                paper = ResearchPaper(
                    title=result.title,
                    authors=[author.name for author in result.authors],
                    abstract=result.summary,
                    url=result.entry_id,
                    published_date=result.published,
                    categories=[cat for cat in result.categories],
                    doi=result.doi
                )
                papers.append(paper)
            
            self.logger.info(f"Found {len(papers)} papers from arXiv")
            return papers
            
        except Exception as e:
            self.logger.error(f"ArXiv search error: {str(e)}")
            return []
    
    async def _search_pubmed(self, query: str, max_results: int) -> List[ResearchPaper]:
        """Search PubMed for research papers."""
        try:
            # PubMed E-utilities API
            base_url = self.settings.pubmed_api_url
            search_url = f"{base_url}esearch.fcgi"
            
            # Search for paper IDs
            search_params = {
                "db": "pubmed",
                "term": query,
                "retmax": max_results,
                "retmode": "json",
                "sort": "pub_date"
            }
            
            response = await self.http_client.get(search_url, params=search_params)
            search_data = response.json()
            
            if "esearchresult" not in search_data or "idlist" not in search_data["esearchresult"]:
                return []
            
            paper_ids = search_data["esearchresult"]["idlist"]
            
            if not paper_ids:
                return []
            
            # Fetch paper details
            fetch_url = f"{base_url}efetch.fcgi"
            fetch_params = {
                "db": "pubmed",
                "id": ",".join(paper_ids),
                "retmode": "xml"
            }
            
            response = await self.http_client.get(fetch_url, params=fetch_params)
            
            # Parse XML response (simplified)
            papers = await self._parse_pubmed_xml(response.text)
            
            self.logger.info(f"Found {len(papers)} papers from PubMed")
            return papers
            
        except Exception as e:
            self.logger.error(f"PubMed search error: {str(e)}")
            return []
    
    async def _parse_pubmed_xml(self, xml_content: str) -> List[ResearchPaper]:
        """Parse PubMed XML response."""
        papers = []
        
        try:
            soup = BeautifulSoup(xml_content, 'xml')
            articles = soup.find_all('PubmedArticle')
            
            for article in articles:
                title_elem = article.find('ArticleTitle')
                abstract_elem = article.find('AbstractText')
                authors_elem = article.find_all('Author')
                
                if not title_elem:
                    continue
                
                title = title_elem.get_text()
                abstract = abstract_elem.get_text() if abstract_elem else ""
                authors = []
                
                for author in authors_elem:
                    lastname = author.find('LastName')
                    firstname = author.find('ForeName')
                    if lastname and firstname:
                        authors.append(f"{firstname.get_text()} {lastname.get_text()}")
                
                # Extract publication date
                pub_date = datetime.utcnow()  # Simplified
                
                paper = ResearchPaper(
                    title=title,
                    authors=authors,
                    abstract=abstract,
                    url="",  # Would need PMID to construct URL
                    published_date=pub_date,
                    categories=["biomedical"]
                )
                
                papers.append(paper)
                
        except Exception as e:
            self.logger.error(f"Error parsing PubMed XML: {str(e)}")
        
        return papers
    
    def _deduplicate_papers(self, papers: List[ResearchPaper]) -> List[ResearchPaper]:
        """Remove duplicate papers based on title similarity."""
        unique_papers = []
        seen_titles = set()
        
        for paper in papers:
            # Normalize title for comparison
            normalized_title = re.sub(r'[^\w\s]', '', paper.title.lower())
            
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                unique_papers.append(paper)
        
        return unique_papers
    
    async def _score_relevance(
        self,
        papers: List[ResearchPaper],
        query: str
    ) -> List[ResearchPaper]:
        """Score papers for relevance to the query."""
        query_terms = set(query.lower().split())
        
        for paper in papers:
            # Simple relevance scoring based on keyword matches
            title_terms = set(paper.title.lower().split())
            abstract_terms = set(paper.abstract.lower().split())
            
            title_matches = len(query_terms.intersection(title_terms))
            abstract_matches = len(query_terms.intersection(abstract_terms))
            
            # Weight title matches more heavily
            relevance_score = (title_matches * 2 + abstract_matches) / len(query_terms)
            paper.relevance_score = min(relevance_score, 1.0)
        
        # Sort by relevance score
        papers.sort(key=lambda p: p.relevance_score, reverse=True)
        
        return papers
    
    async def analyze_paper(self, paper: ResearchPaper) -> Dict[str, Any]:
        """Perform deep analysis of a research paper."""
        analysis = {
            "paper_id": paper.url,
            "title": paper.title,
            "analysis_timestamp": datetime.utcnow().isoformat(),
            "summary": await self._generate_summary(paper),
            "keywords": await self._extract_keywords(paper),
            "methodology": await self._identify_methodology(paper),
            "contributions": await self._identify_contributions(paper),
            "limitations": await self._identify_limitations(paper),
            "future_work": await self._identify_future_work(paper),
            "related_work": await self._find_related_papers(paper)
        }
        
        # Store analysis in memory
        self.memory.remember(
            f"analysis_{paper.url}",
            analysis,
            "long_term"
        )
        
        return analysis
    
    async def _generate_summary(self, paper: ResearchPaper) -> str:
        """Generate a concise summary of the paper."""
        prompt = f"""
        Analyze this research paper and provide a concise 2-3 sentence summary:
        
        Title: {paper.title}
        Abstract: {paper.abstract}
        
        Focus on the main contribution, methodology, and key findings.
        """
        
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.agent_executor.invoke({"input": prompt})
            )
            return result.get("output", "Summary generation failed")
        except Exception as e:
            self.logger.error(f"Error generating summary: {str(e)}")
            return "Summary not available"
    
    async def _extract_keywords(self, paper: ResearchPaper) -> List[str]:
        """Extract key terms and concepts from the paper."""
        # Simple keyword extraction (could be enhanced with NLP)
        text = f"{paper.title} {paper.abstract}".lower()
        
        # Remove common words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
            "for", "of", "with", "by", "this", "that", "these", "those",
            "is", "are", "was", "were", "be", "been", "being", "have",
            "has", "had", "do", "does", "did", "will", "would", "could",
            "should", "may", "might", "can", "must", "shall"
        }
        
        words = re.findall(r'\b[a-z]{3,}\b', text)
        keywords = [word for word in words if word not in stop_words]
        
        # Count frequency and return top keywords
        from collections import Counter
        word_counts = Counter(keywords)
        
        return [word for word, count in word_counts.most_common(10)]
    
    async def _identify_methodology(self, paper: ResearchPaper) -> str:
        """Identify the research methodology used."""
        prompt = f"""
        Identify the research methodology used in this paper:
        
        Title: {paper.title}
        Abstract: {paper.abstract}
        
        What research methods, algorithms, or experimental approaches are used?
        """
        
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.agent_executor.invoke({"input": prompt})
            )
            return result.get("output", "Methodology identification failed")
        except Exception as e:
            self.logger.error(f"Error identifying methodology: {str(e)}")
            return "Methodology not identified"
    
    async def _identify_contributions(self, paper: ResearchPaper) -> List[str]:
        """Identify the main contributions of the paper."""
        prompt = f"""
        List the main contributions of this research paper:
        
        Title: {paper.title}
        Abstract: {paper.abstract}
        
        What are the key novel contributions or advances presented?
        """
        
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.agent_executor.invoke({"input": prompt})
            )
            # Parse the result into a list (simplified)
            contributions_text = result.get("output", "")
            return [line.strip() for line in contributions_text.split('\n') if line.strip()]
        except Exception as e:
            self.logger.error(f"Error identifying contributions: {str(e)}")
            return ["Contributions not identified"]
    
    async def _identify_limitations(self, paper: ResearchPaper) -> List[str]:
        """Identify limitations mentioned in the paper."""
        # Simplified implementation
        limitations = []
        
        limitation_keywords = [
            "limitation", "constraint", "drawback", "weakness",
            "challenge", "issue", "problem", "difficulty"
        ]
        
        abstract_lower = paper.abstract.lower()
        for keyword in limitation_keywords:
            if keyword in abstract_lower:
                limitations.append(f"Mentions {keyword}")
        
        return limitations if limitations else ["No explicit limitations mentioned"]
    
    async def _identify_future_work(self, paper: ResearchPaper) -> List[str]:
        """Identify future work directions mentioned."""
        # Simplified implementation
        future_work = []
        
        future_keywords = [
            "future work", "future research", "next step", "extension",
            "improvement", "enhancement", "further study"
        ]
        
        abstract_lower = paper.abstract.lower()
        for keyword in future_keywords:
            if keyword in abstract_lower:
                future_work.append(f"Mentions {keyword}")
        
        return future_work if future_work else ["No explicit future work mentioned"]
    
    async def _find_related_papers(self, paper: ResearchPaper) -> List[str]:
        """Find papers related to this one."""
        # Use keywords from the paper to find related work
        keywords = await self._extract_keywords(paper)
        
        if not keywords:
            return []
        
        # Search for papers with similar keywords
        query = " ".join(keywords[:3])  # Use top 3 keywords
        related_papers = await self.discover_papers(query, max_results=5)
        
        # Filter out the original paper and return titles
        related_titles = [
            p.title for p in related_papers
            if p.title != paper.title and p.relevance_score > 0.3
        ]
        
        return related_titles[:3]  # Return top 3 related papers
    
    async def generate_research_report(
        self,
        domain: str,
        time_period: timedelta = timedelta(days=30)
    ) -> Dict[str, Any]:
        """Generate a comprehensive research report for a domain."""
        cutoff_date = datetime.utcnow() - time_period
        
        # Filter papers by domain and time period
        relevant_papers = [
            paper for paper in self.discovered_papers
            if any(domain.lower() in cat.lower() for cat in paper.categories)
            and paper.published_date >= cutoff_date
        ]
        
        if not relevant_papers:
            return {"error": "No relevant papers found for the specified domain and time period"}
        
        # Analyze trends
        trends = await self._analyze_trends(relevant_papers)
        
        # Generate insights
        insights = await self._generate_insights(relevant_papers, domain)
        
        report = {
            "domain": domain,
            "time_period": f"{time_period.days} days",
            "total_papers": len(relevant_papers),
            "report_generated": datetime.utcnow().isoformat(),
            "trends": trends,
            "insights": insights,
            "top_papers": [
                {
                    "title": paper.title,
                    "authors": paper.authors,
                    "relevance_score": paper.relevance_score,
                    "url": paper.url
                }
                for paper in sorted(relevant_papers, key=lambda p: p.relevance_score, reverse=True)[:5]
            ],
            "emerging_keywords": await self._identify_emerging_keywords(relevant_papers),
            "collaboration_networks": await self._analyze_collaborations(relevant_papers)
        }
        
        # Store report in memory
        self.memory.remember(
            f"report_{domain}_{datetime.utcnow().strftime('%Y%m%d')}",
            report,
            "long_term"
        )
        
        return report
    
    async def _analyze_trends(self, papers: List[ResearchPaper]) -> Dict[str, Any]:
        """Analyze research trends from papers."""
        # Group papers by month
        from collections import defaultdict
        monthly_counts = defaultdict(int)
        
        for paper in papers:
            month_key = paper.published_date.strftime("%Y-%m")
            monthly_counts[month_key] += 1
        
        # Identify trending topics
        all_keywords = []
        for paper in papers:
            keywords = await self._extract_keywords(paper)
            all_keywords.extend(keywords)
        
        from collections import Counter
        keyword_counts = Counter(all_keywords)
        
        return {
            "publication_trend": dict(monthly_counts),
            "trending_keywords": keyword_counts.most_common(10),
            "average_papers_per_month": sum(monthly_counts.values()) / max(len(monthly_counts), 1)
        }
    
    async def _generate_insights(self, papers: List[ResearchPaper], domain: str) -> List[str]:
        """Generate insights from the research papers."""
        insights = []
        
        # Insight 1: Publication volume
        insights.append(f"Found {len(papers)} papers in {domain} research")
        
        # Insight 2: Top authors
        all_authors = []
        for paper in papers:
            all_authors.extend(paper.authors)
        
        from collections import Counter
        author_counts = Counter(all_authors)
        top_authors = author_counts.most_common(3)
        
        if top_authors:
            insights.append(f"Most active researchers: {', '.join([author for author, count in top_authors])}")
        
        # Insight 3: Research focus
        all_keywords = []
        for paper in papers:
            keywords = await self._extract_keywords(paper)
            all_keywords.extend(keywords)
        
        keyword_counts = Counter(all_keywords)
        top_keywords = keyword_counts.most_common(3)
        
        if top_keywords:
            insights.append(f"Key research areas: {', '.join([keyword for keyword, count in top_keywords])}")
        
        return insights
    
    async def _identify_emerging_keywords(self, papers: List[ResearchPaper]) -> List[str]:
        """Identify emerging keywords in recent research."""
        # Simple implementation: keywords that appear frequently in recent papers
        recent_papers = [
            paper for paper in papers
            if paper.published_date >= datetime.utcnow() - timedelta(days=7)
        ]
        
        if not recent_papers:
            return []
        
        all_keywords = []
        for paper in recent_papers:
            keywords = await self._extract_keywords(paper)
            all_keywords.extend(keywords)
        
        from collections import Counter
        keyword_counts = Counter(all_keywords)
        
        return [keyword for keyword, count in keyword_counts.most_common(5)]
    
    async def _analyze_collaborations(self, papers: List[ResearchPaper]) -> Dict[str, Any]:
        """Analyze collaboration networks from author information."""
        # Simple collaboration analysis
        collaborations = {}
        
        for paper in papers:
            if len(paper.authors) > 1:
                # Record collaborations between authors
                for i, author1 in enumerate(paper.authors):
                    for author2 in paper.authors[i+1:]:
                        pair = tuple(sorted([author1, author2]))
                        collaborations[pair] = collaborations.get(pair, 0) + 1
        
        # Find most frequent collaborations
        sorted_collaborations = sorted(
            collaborations.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return {
            "total_collaborations": len(collaborations),
            "top_collaborations": [
                {"authors": list(pair), "papers": count}
                for pair, count in sorted_collaborations[:5]
            ],
            "average_authors_per_paper": sum(len(paper.authors) for paper in papers) / len(papers)
        }
