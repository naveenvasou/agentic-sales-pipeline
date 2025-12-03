"""
Configuration management for the Agentic Sales Pipeline.
Loads environment variables and provides configuration classes.
"""

import os
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv
import logging

# Load environment variables from .env file
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), 'tools', '.env'))

logger = logging.getLogger(__name__)


class APIConfig(BaseModel):
    """API Keys configuration"""
    google_api_key: str = Field(..., description="Google API key for Gemini")
    serpapi_key: str = Field(..., description="SerpAPI key for Google Search")
    hunter_api_key: Optional[str] = Field(None, description="Hunter.io API key for email enrichment")
    
    @field_validator('google_api_key', 'serpapi_key')
    @classmethod
    def validate_required_keys(cls, v):
        if not v:
            raise ValueError("API key is required but not found in environment variables")
        return v
    
    class Config:
        validate_assignment = True


class DatabaseConfig(BaseModel):
    """Database configuration"""
    database_url: str = Field(
        default="sqlite:///./sales_pipeline.db",
        description="Database connection URL"
    )
    echo: bool = Field(default=False, description="Echo SQL statements")
    pool_size: int = Field(default=5, description="Connection pool size")
    max_overflow: int = Field(default=10, description="Max overflow connections")


class AgentConfig(BaseModel):
    """Agent-specific configuration"""
    # LLM Settings
    model_name: str = Field(default="gemini-2.0-flash-exp", description="Gemini model to use")
    temperature: float = Field(default=0.4, description="LLM temperature")
    max_retries: int = Field(default=3, description="Max retries for agent operations")
    
    # Memory Settings
    memory_max_tokens: int = Field(default=2000, description="Max tokens for conversation memory")
    
    # Search Settings
    search_max_results: int = Field(default=10, description="Max search results per query")
    search_location: str = Field(default="India", description="Default search location")
    
    # Web Scraping Settings
    scraping_timeout: int = Field(default=10, description="Timeout for web scraping requests")
    max_concurrent_scrapes: int = Field(default=5, description="Max concurrent scraping operations")
    
    # Vector Database Settings
    chunk_size: int = Field(default=1000, description="Text chunk size for vector DB")
    chunk_overlap: int = Field(default=100, description="Text chunk overlap")
    
    # Qualification Settings
    qualification_threshold: int = Field(default=60, description="Minimum score to qualify a lead")
    
    # Email Enrichment Settings
    email_verification_enabled: bool = Field(default=True, description="Enable email verification")
    max_emails_per_domain: int = Field(default=5, description="Max emails to find per domain")
    
    # Deep Research Settings
    research_lookback_days: int = Field(default=90, description="Days to look back for news")
    research_max_news: int = Field(default=10, description="Max news articles to fetch")
    research_max_blog_posts: int = Field(default=5, description="Max blog posts to scrape")
    research_timeout: int = Field(default=60, description="Max time in seconds for research per company")
    research_cache_ttl_days: int = Field(default=30, description="Days before re-researching same company")


class EmailProviderConfig(BaseModel):
    """Email enrichment provider configuration"""
    primary_provider: str = Field(default="hunter", description="Primary email provider (hunter, apollo, snov)")
    hunter_api_key: Optional[str] = Field(None, description="Hunter.io API key")
    enable_fallback: bool = Field(default=False, description="Enable fallback to alternative providers")


class Config:
    """Main configuration class"""
    
    def __init__(self):
        self.api = self._load_api_config()
        self.database = self._load_database_config()
        self.agent = self._load_agent_config()
        self.email_provider = self._load_email_provider_config()
        
        # Validate configuration
        self._validate_config()
        logger.info("Configuration loaded successfully")
    
    def _load_api_config(self) -> APIConfig:
        """Load API configuration from environment variables"""
        return APIConfig(
            google_api_key=os.getenv("GOOGLE_API_KEY", ""),
            serpapi_key=os.getenv("SERPAPI_KEY", ""),
            hunter_api_key=os.getenv("HUNTER_API_KEY")
        )
    
    def _load_database_config(self) -> DatabaseConfig:
        """Load database configuration"""
        return DatabaseConfig(
            database_url=os.getenv("DATABASE_URL", "sqlite:///./sales_pipeline.db"),
            echo=os.getenv("DATABASE_ECHO", "false").lower() == "true"
        )
    
    def _load_agent_config(self) -> AgentConfig:
        """Load agent configuration"""
        return AgentConfig(
            model_name=os.getenv("MODEL_NAME", "gemini-2.0-flash-exp"),
            temperature=float(os.getenv("TEMPERATURE", "0.4")),
            qualification_threshold=int(os.getenv("QUALIFICATION_THRESHOLD", "60"))
        )
    
    def _load_email_provider_config(self) -> EmailProviderConfig:
        """Load email provider configuration"""
        return EmailProviderConfig(
            primary_provider=os.getenv("EMAIL_PROVIDER", "hunter"),
            hunter_api_key=os.getenv("HUNTER_API_KEY"),
            enable_fallback=os.getenv("EMAIL_FALLBACK", "false").lower() == "true"
        )
    
    def _validate_config(self):
        """Validate configuration and log warnings"""
        if not self.api.hunter_api_key:
            logger.warning(
                "HUNTER_API_KEY not found. Email enrichment will be disabled. "
                "Add HUNTER_API_KEY to .env file to enable email finding."
            )
        
        if self.database.database_url.startswith("sqlite"):
            logger.info("Using SQLite database for local development")
        
        logger.info(f"Using LLM model: {self.agent.model_name}")
        logger.info(f"Qualification threshold set to: {self.agent.qualification_threshold}")


# Global configuration instance
config = Config()


def get_config() -> Config:
    """Get the global configuration instance"""
    return config
