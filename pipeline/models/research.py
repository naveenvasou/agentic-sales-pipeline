"""
Database models for Deep Research Agent.
Stores comprehensive research data for company personalization.
"""

from sqlalchemy import Column, Integer, String, JSON, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class CompanyResearch(Base):
    """Store deep research results for each company"""
    __tablename__ = "company_research"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Company identifiers
    company_name = Column(String(255), nullable=False, index=True)
    domain = Column(String(255), nullable=False, index=True, unique=True)
    
    # Research metadata
    research_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Research findings (stored as JSON)
    key_insights = Column(JSON, nullable=True)  # List of insights with type, title, date, details, source_url
    company_signals = Column(JSON, nullable=True)  # Funding stage, employee growth, tech stack, etc.
    personalization_hooks = Column(JSON, nullable=True)  # List of hooks for outreach emails
    
    # Raw data for debugging/reprocessing
    raw_news = Column(JSON, nullable=True)  # Raw news search results
    raw_scraped_content = Column(Text, nullable=True)  # Raw blog/press content
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<CompanyResearch(company='{self.company_name}', domain='{self.domain}', date='{self.research_date}')>"
    
    def to_dict(self):
        """Convert model to dictionary for easy JSON serialization"""
        return {
            "id": self.id,
            "company_name": self.company_name,
            "domain": self.domain,
            "research_date": self.research_date.isoformat() if self.research_date else None,
            "key_insights": self.key_insights,
            "company_signals": self.company_signals,
            "personalization_hooks": self.personalization_hooks,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
