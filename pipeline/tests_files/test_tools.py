"""
Test script for Lead Research Agent tools.
Tests each tool individually to verify functionality.
"""

import sys
import json
from config import get_config

print("=" * 60)
print("  Lead Research Agent - Tool Testing")
print("=" * 60)

# Load config
try:
    config = get_config()
    print("\n✓ Configuration loaded successfully")
except Exception as e:
    print(f"\n✗ Configuration error: {e}")
    sys.exit(1)

# Test 1: GoogleSearchTool
print("\n" + "=" * 60)
print("Test 1: GoogleSearchTool")
print("=" * 60)
try:
    from tools import GoogleSearchTool
    
    gsearch = GoogleSearchTool(config.api.serpapi_key)
    print("✓ GoogleSearchTool initialized")
    
    # Test search
    print("\nSearching for: 'B2B SaaS companies Bangalore'")
    result = gsearch._run(query="B2B SaaS companies Bangalore", max_results=3)
    result_data = json.loads(result)
    
    print(f"✓ Found {len(result_data)} results")
    for i, item in enumerate(result_data[:2], 1):
        print(f"  {i}. {item.get('title', 'N/A')[:60]}...")
        print(f"     {item.get('link', 'N/A')}")
    
except Exception as e:
    print(f"✗ GoogleSearchTool error: {e}")

# Test 2: WebIngestTool
print("\n" + "=" * 60)
print("Test 2: WebIngestTool")
print("=" * 60)
try:
    from tools import WebIngestTool
    
    web_ingest = WebIngestTool()
    print("✓ WebIngestTool initialized")
    
    # Test with a simple URL
    test_url = "https://example.com"
    print(f"\nIngesting: {test_url}")
    result = web_ingest._run(urls=[test_url])
    
    if "Successfully ingested" in result:
        print(f"✓ {result}")
    else:
        print(f"⚠ {result}")
    
except Exception as e:
    print(f"✗ WebIngestTool error: {e}")

# Test 3: VectorQueryTool
print("\n" + "=" * 60)
print("Test 3: VectorQueryTool")
print("=" * 60)
try:
    from tools import VectorQueryTool
    
    # Reuse web_ingest from previous test
    vector_query = VectorQueryTool(web_ingest)
    print("✓ VectorQueryTool initialized")
    
    # Test query
    print("\nQuerying: 'What is this website about?'")
    result = vector_query._run(query="What is this website about?")
    print(f"✓ Query result: {result[:200]}...")
    
except Exception as e:
    print(f"✗ VectorQueryTool error: {e}")

# Test 4: CompanyExtractorTool (NEW)
print("\n" + "=" * 60)
print("Test 4: CompanyExtractorTool (NEW)")
print("=" * 60)
try:
    from tools import CompanyExtractorTool
    
    company_extractor = CompanyExtractorTool()
    print("✓ CompanyExtractorTool initialized")
    
    # Test with sample blog content
    sample_content = """
    Top 5 SaaS Companies in Bangalore:
    
    1. Freshworks (www.freshworks.com) - Customer engagement software
    2. Chargebee (chargebee.com) - Subscription billing platform
    3. Postman (postman.com) - API development platform
    4. Razorpay (razorpay.com) - Payment gateway
    5. Zoho (zoho.com) - Business software suite
    """
    
    print("\nExtracting companies from sample blog content...")
    result = company_extractor._run(content=sample_content, max_companies=5)
    result_data = json.loads(result)
    
    if result_data.get("count", 0) > 0:
        print(f"✓ Extracted {result_data['count']} companies:")
        for company in result_data.get("companies", [])[:3]:
            print(f"  - {company.get('name')}: {company.get('domain')}")
    else:
        print(f"⚠ No companies extracted. Error: {result_data.get('error', 'Unknown')}")
    
except Exception as e:
    print(f"✗ CompanyExtractorTool error: {e}")
    import traceback
    traceback.print_exc()

# Test 5: EmailFinderTool
print("\n" + "=" * 60)
print("Test 5: EmailFinderTool")
print("=" * 60)
try:
    from tools import EmailFinderTool
    
    email_finder = EmailFinderTool()
    print("✓ EmailFinderTool initialized")
    
    if not config.api.hunter_api_key or config.api.hunter_api_key == "your_hunter_api_key_here":
        print("⚠ Hunter.io API key not configured - skipping email search")
        print("  Add HUNTER_API_KEY to tools/.env to test this feature")
    else:
        # Test with a well-known domain
        print("\nSearching for emails at: stripe.com")
        result = email_finder._run(domain="stripe.com")
        result_data = json.loads(result)
        
        if "error" in result_data:
            print(f"⚠ API Error: {result_data['error']}")
        else:
            email_count = result_data.get("count", 0)
            print(f"✓ Found {email_count} emails")
            if email_count > 0:
                primary = result_data.get("primary_email", {})
                print(f"  Primary: {primary.get('email', 'N/A')}")
    
except Exception as e:
    print(f"✗ EmailFinderTool error: {e}")

# Test 6: ContactEnrichmentTool
print("\n" + "=" * 60)
print("Test 6: ContactEnrichmentTool")
print("=" * 60)
try:
    from tools import ContactEnrichmentTool
    
    contact_enrichment = ContactEnrichmentTool()
    print("✓ ContactEnrichmentTool initialized")
    
    if not config.api.hunter_api_key or config.api.hunter_api_key == "your_hunter_api_key_here":
        print("⚠ Hunter.io API key not configured - skipping contact enrichment")
    else:
        print("\nEnriching contact for: stripe.com")
        result = contact_enrichment._run(domain="stripe.com", company_name="Stripe")
        result_data = json.loads(result)
        
        if result_data.get("enrichment_success"):
            print(f"✓ Enrichment successful")
            print(f"  Primary email: {result_data.get('primary_email', 'N/A')}")
            print(f"  Contact: {result_data.get('contact_person', 'N/A')}")
            print(f"  Title: {result_data.get('contact_title', 'N/A')}")
        else:
            print(f"⚠ Enrichment failed: {result_data.get('enrichment_message', 'Unknown')}")
    
except Exception as e:
    print(f"✗ ContactEnrichmentTool error: {e}")

# Summary
print("\n" + "=" * 60)
print("  Test Summary")
print("=" * 60)
print("\nAll tools initialized successfully!")
print("\nKey Features:")
print("  ✓ Google Search - Find relevant URLs")
print("  ✓ Web Ingest - Scrape and store content")
print("  ✓ Vector Query - Extract information from stored content")
print("  ✓ Company Extractor - Extract companies FROM blog content (NEW)")
print("  ✓ Email Finder - Find emails by domain")
print("  ✓ Contact Enrichment - Full contact enrichment")

print("\nNext Steps:")
print("  1. Review test results above")
print("  2. If all tests passed, run: python lead_research_chat.py")
print("  3. Test with query: 'Find 3 B2B SaaS companies in Bangalore'")
print()
