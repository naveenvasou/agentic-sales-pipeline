"""
Initialize the Agentic Sales Pipeline database and verify configuration.
Run this script before using the pipeline for the first time.
"""

import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def print_header(title):
    """Print a header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def verify_config():
    """Verify configuration"""
    print_header("Verifying Configuration")
    
    try:
        from config import get_config
        config = get_config()
        
        print("✓ Configuration loaded successfully")
        print(f"  - Model: {config.agent.model_name}")
        print(f"  - Database: {config.database.database_url}")
        print(f"  - Qualification Threshold: {config.agent.qualification_threshold}")
        
        # Check API keys
        if config.api.google_api_key and config.api.google_api_key != "your_google_api_key_here":
            print("✓ Google API Key configured")
        else:
            print("✗ Google API Key not configured - Update tools/.env file")
            
        if config.api.serpapi_key and config.api.serpapi_key != "your_serpapi_key_here":
            print("✓ SerpAPI Key configured")
        else:
            print("✗ SerpAPI Key not configured - Update tools/.env file")
            
        if config.api.hunter_api_key and config.api.hunter_api_key != "your_hunter_api_key_here":
            print("✓ Hunter.io API Key configured (Email enrichment enabled)")
        else:
            print("⚠ Hunter.io API Key not configured (Email enrichment will be disabled)")
            print("  Get a free API key at: https://hunter.io/api")
        
        return True
        
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False


def init_database():
    """Initialize database tables"""
    print_header("Initializing Database")
    
    try:
        from database import init_database as create_tables
        create_tables()
        print("✓ Database tables created successfully")
        return True
        
    except Exception as e:
        print(f"✗ Database initialization error: {e}")
        return False


def test_tools():
    """Test tool initialization"""
    print_header("Testing Tools")
    
    try:
        from tools import GoogleSearchTool, WebIngestTool, VectorQueryTool, EmailFinderTool, ContactEnrichmentTool
        from config import get_config
        
        config = get_config()
        
        # Test GoogleSearchTool
        try:
            gsearch = GoogleSearchTool(config.api.serpapi_key)
            print("✓ GoogleSearchTool initialized")
        except Exception as e:
            print(f"✗ GoogleSearchTool error: {e}")
        
        # Test WebIngestTool
        try:
            web_ingest = WebIngestTool()
            print("✓ WebIngestTool initialized")
        except Exception as e:
            print(f"✗ WebIngestTool error: {e}")
        
        # Test VectorQueryTool
        try:
            web_ingest = WebIngestTool()
            vector_query = VectorQueryTool(web_ingest)
            print("✓ VectorQueryTool initialized")
        except Exception as e:
            print(f"✗ VectorQueryTool error: {e}")
        
        # Test EmailFinderTool
        try:
            email_finder = EmailFinderTool()
            print("✓ EmailFinder Tool initialized")
            if not config.api.hunter_api_key or config.api.hunter_api_key == "your_hunter_api_key_here":
                print("  ⚠ Note: Email enrichment disabled (no API key)")
        except Exception as e:
            print(f"✗ EmailFinderTool error: {e}")
        
        # Test ContactEnrichmentTool
        try:
            contact_enrichment = ContactEnrichmentTool()
            print("✓ ContactEnrichmentTool initialized")
        except Exception as e:
            print(f"✗ ContactEnrichmentTool error: {e}")
        
        return True
        
    except Exception as e:
        print(f"✗ Tool initialization error: {e}")
        return False


def main():
    """Main initialization function"""
    print("\n" + "=" * 60)
    print("  Agentic Sales Pipeline - Initialization")
    print("=" * 60)
    
    success = True
    
    # Step 1: Verify configuration
    if not verify_config():
        success = False
        print("\n⚠ Configuration issues detected. Please update tools/.env file.")
    
    # Step 2: Initialize database
    if not init_database():
        success = False
    
    # Step 3: Test tools
    if not test_tools():
        success = False
    
    # Final summary
    print_header("Initialization Summary")
    
    if success:
        print("\n✓ All systems ready!")
        print("\nNext steps:")
        print("  1. Update tools/.env with your API keys (if not done)")
        print("  2. Run: python lead_research_chat.py")
        print("  3. Or continue with Phase 2: Qualification Agent\n")
    else:
        print("\n✗ Initialization completed with errors")
        print("Please fix the errors above before using the pipeline.\n")
    
    return success


if __name__ == "__main__":
    main()

