"""
Test script for Deep Research Agent
Tests NewsSearchTool, DeepScraperTool, and the complete agent workflow
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.agents.deep_research import create_deep_research_agent, save_research_to_db
from pipeline.tools import NewsSearchTool, DeepScraperTool
from pipeline.config import get_config
import json

def test_news_search_tool():
    """Test NewsSearchTool"""
    print("\n" + "="*60)
    print("TESTING NewsSearch Tool")
    print("="*60)
    
    try:
        config = get_config()
        news_tool = NewsSearchTool(config.api.serpapi_key)
        
        # Test with a well-known company
        result = news_tool._run(
            company_name="Razorpay",
            domain="razorpay.com",
            days_back=90,
            max_results=5
        )
        
        result_data = json.loads(result)
        print(f"\n✓ News Search completed")
        print(f"  Company: {result_data.get('company_name')}")
        print(f"  News found: {result_data.get('news_count')}")
        
        if result_data.get('news'):
            print(f"\n  Sample news items:")
            for i, news in enumerate(result_data['news'][:3], 1):
                print(f"    {i}. {news.get('title')} ({news.get('date')})")
        
        return True
    except Exception as e:
        print(f"\n✗ News Search failed: {e}")
        return False


def test_deep_scraper_tool():
    """Test DeepScraperTool"""
    print("\n" + "="*60)
    print("TESTING DeepScraper Tool")
    print("="*60)
    
    try:
        scraper_tool = DeepScraperTool()
        
        # Test with a well-known tech company
        result = scraper_tool._run(
            domain="razorpay.com",
            scrape_blog=True,
            scrape_press=True,
            months_back=6
        )
        
        result_data = json.loads(result)
        print(f"\n✓ Deep Scraper completed")
        print(f"  Domain: {result_data.get('domain')}")
        print(f"  Content items found: {result_data.get('content_count')}")
        
        if result_data.get('content'):
            print(f"\n  Sample content items:")
            for i, content in enumerate(result_data['content'][:3], 1):
                print(f"    {i}. [{content.get('content_type')}] {content.get('title')}")
        
        discovered = result_data.get('discovered_urls', {})
        print(f"\n  Discovered URLs:")
        if discovered.get('blog'):
            print(f"    Blog: {discovered['blog']}")
        if discovered.get('press'):
            print(f"    Press: {discovered['press']}")
        
        return True
    except Exception as e:
        print(f"\n✗ Deep Scraper failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_deep_research_agent():
    """Test the complete Deep Research Agent"""
    print("\n" + "="*60)
    print("TESTING Deep Research Agent (Full Workflow)")
    print("="*60)
    
    try:
        agent = create_deep_research_agent()
        
        # Test with a well-known company
        query = (
            "Research Razorpay (domain: razorpay.com). "
            "Find recent news, funding, product launches, and any other insights. "
            "Scrape their blog and press releases for additional context."
        )
        
        print(f"\nQuery: {query}")
        print(f"\nRunning agent... (this may take 30-60 seconds)")
        
        result = agent.invoke({"input": query})
        
        print(f"\n✓ Agent completed successfully")
        print(f"\nFinal Answer:")
        print("-" * 60)
        print(result.get('output', result.get('final_answer', 'No output')))
        
        return True
    except Exception as e:
        print(f"\n✗ Agent execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n" + "="*60)
    print("DEEP RESEARCH AGENT TEST SUITE")
    print("="*60)
    
    # Test individual tools first
    news_ok = test_news_search_tool()
    scraper_ok = test_deep_scraper_tool()
    
    # Test full agent if tools work
    if news_ok and scraper_ok:
        print("\n\n✓ Individual tools working! Testing complete agent workflow...")
        agent_ok = test_deep_research_agent()
    else:
        print("\n\n✗ Some tools failed. Skipping full agent test.")
        print("  Please check your API keys and internet connection.")
        agent_ok = False
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"  NewsSearchTool:    {'✓ PASS' if news_ok else '✗ FAIL'}")
    print(f"  DeepScraperTool:   {'✓ PASS' if scraper_ok else '✗ FAIL'}")
    print(f"  Deep Research Agent: {'✓ PASS' if agent_ok else '✗ FAIL'}")
    print("="*60)
    
    if news_ok and scraper_ok and agent_ok:
        print("\n🎉 All tests passed! Deep Research Agent is ready to use.")
    else:
        print("\n⚠️  Some tests failed. Please review the errors above.")
