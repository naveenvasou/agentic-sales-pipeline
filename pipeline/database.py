"""
Database models and ORM setup for the Agentic Sales Pipeline.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from contextlib import contextmanager
import logging

from pipeline.config import get_config

logger = logging.getLogger(__name__)

Base = declarative_base()


class Lead(Base):
    """Lead model - stores company information from research"""
    __tablename__ = "leads"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(String, unique=True, index=True, nullable=False)
    
    # Company Information
    name = Column(String, nullable=False, index=True)
    location = Column(String)
    industry = Column(String, index=True)
    website = Column(String)
    domain = Column(String, index=True)
    size = Column(String)
    employees = Column(String)
    revenue_estimate = Column(String)
    technology_stack = Column(JSON)  # List of technologies
    extra_info = Column(Text)
    
    # Social Media
    linkedin_url = Column(String)
    twitter_url = Column(String)
    
    # Contact Information (from email enrichment)
    email = Column(String, index=True)
    email_verified = Column(Boolean, default=False)
    email_confidence = Column(Float)
    email_source = Column(String)  # "hunter.io", "website", "manual"
    contact_person = Column(String)
    contact_title = Column(String)
    contact_department = Column(String)
    contact_seniority = Column(String)
    phone = Column(String)
    
    # Alternative contacts
    alternative_emails = Column(JSON)  # List of additional emails
    
    # Qualification
    is_qualified = Column(Boolean, default=False, index=True)
    qualification_score = Column(Float)
    qualification_reason = Column(Text)
    qualification_grade = Column(String)  # A, B, C, D, F
    criteria_scores = Column(JSON)  # Breakdown of qualification scores
    pain_points = Column(JSON)  # List of identified pain points
    
    # Pipeline State
    pipeline_status = Column(String, default="researched", index=True)  # researched, enriched, qualified, outreach_ready
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    email_enriched_at = Column(DateTime)
    qualified_at = Column(DateTime)
    
    # Source query
    source_query = Column(Text)
    pipeline_id = Column(String, index=True)
    
    # Relationships
    outreach_email = relationship("OutreachEmail", back_populates="lead", uselist=False)
    
    def __repr__(self):
        return f"<Lead(id={self.lead_id}, name={self.name}, qualified={self.is_qualified})>"


class OutreachEmail(Base):
    """Outreach email model - stores generated outreach emails"""
    __tablename__ = "outreach_emails"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    
    # Email Content
    subject = Column(String, nullable=False)
    email_body = Column(Text, nullable=False)
    personalization_elements = Column(JSON)  # List of personalization points
    call_to_action = Column(String)
    
    # Estimates
    estimated_open_rate = Column(Float)
    estimated_response_rate = Column(Float)
    
    # Status
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime)
    opened = Column(Boolean, default=False)
    opened_at = Column(DateTime)
    replied = Column(Boolean, default=False)
    replied_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    lead = relationship("Lead", back_populates="outreach_email")
    
    def __repr__(self):
        return f"<OutreachEmail(lead_id={self.lead_id}, subject={self.subject[:30]})>"


class PipelineExecution(Base):
    """Pipeline execution tracking"""
    __tablename__ = "pipeline_executions"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(String, unique=True, index=True, nullable=False)
    
    # Query
    query = Column(Text, nullable=False)
    
    # Status
    status = Column(String, default="running", index=True)  # running, completed, failed
    current_stage = Column(String)  # research, enrichment, qualification, outreach
    
    # Metrics
    total_leads_found = Column(Integer, default=0)
    emails_found = Column(Integer, default=0)
    qualified_leads = Column(Integer, default=0)
    outreach_emails_generated = Column(Integer, default=0)
    rejected_leads = Column(Integer, default=0)
    
    # Timing
    execution_time_seconds = Column(Float)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Errors
    errors = Column(JSON)  # List of errors encountered
    
    # Output
    output_file_path = Column(String)
    
    def __repr__(self):
        return f"<PipelineExecution(id={self.pipeline_id}, status={self.status})>"


class EmailEnrichment(Base):
    """Email enrichment log - tracks email finding attempts"""
    __tablename__ = "email_enrichments"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Company Info
    domain = Column(String, index=True, nullable=False)
    company_name = Column(String)
    
    # Results
    emails_found = Column(Integer, default=0)
    primary_email = Column(String)
    all_emails = Column(JSON)  # List of all emails found
    
    # Provider Info
    provider = Column(String)  # "hunter.io", "apollo", etc.
    api_credits_used = Column(Integer, default=0)
    
    # Status
    success = Column(Boolean, default=False)
    error_message = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<EmailEnrichment(domain={self.domain}, found={self.emails_found})>"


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


# Database engine and session management
class Database:
    """Database management class"""
    
    def __init__(self):
        config = get_config()
        self.engine = create_engine(
            config.database.database_url,
            echo=config.database.echo,
            pool_pre_ping=True
        )
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        logger.info(f"Database engine created: {config.database.database_url}")
    
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created successfully")
    
    def drop_tables(self):
        """Drop all tables (use with caution!)"""
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("All database tables dropped")
    
    @contextmanager
    def get_session(self) -> Session:
        """Get a database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def get_db(self) -> Session:
        """Get a database session (for dependency injection)"""
        session = self.SessionLocal()
        try:
            return session
        finally:
            pass  # Session will be closed by caller


# Global database instance
db = Database()


def init_database():
    """Initialize the database (create tables)"""
    db.create_tables()
    logger.info("Database initialized")


def get_db_session() -> Session:
    """Get a database session for use in agents and API"""
    return db.get_db()


# CRUD Operations
def create_lead(session: Session, lead_data: dict) -> Lead:
    """Create a new lead"""
    lead = Lead(**lead_data)
    session.add(lead)
    session.commit()
    session.refresh(lead)
    return lead


def get_lead_by_id(session: Session, lead_id: str) -> Optional[Lead]:
    """Get a lead by ID"""
    return session.query(Lead).filter(Lead.lead_id == lead_id).first()


def get_all_leads(session: Session, skip: int = 0, limit: int = 100) -> List[Lead]:
    """Get all leads with pagination"""
    return session.query(Lead).offset(skip).limit(limit).all()


def get_qualified_leads(session: Session) -> List[Lead]:
    """Get all qualified leads"""
    return session.query(Lead).filter(Lead.is_qualified == True).all()


def update_lead(session: Session, lead_id: str, update_data: dict) -> Optional[Lead]:
    """Update a lead"""
    lead = get_lead_by_id(session, lead_id)
    if lead:
        for key, value in update_data.items():
            setattr(lead, key, value)
        lead.updated_at = datetime.utcnow()
        session.commit()
        session.refresh(lead)
    return lead


def delete_lead(session: Session, lead_id: str) -> bool:
    """Delete a lead"""
    lead = get_lead_by_id(session, lead_id)
    if lead:
        session.delete(lead)
        session.commit()
        return True
    return False
