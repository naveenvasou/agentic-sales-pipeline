import requests
from config import get_config
import json

def test_hunter_api():
    config = get_config()
    api_key = config.api.hunter_api_key
    
    if not api_key:
        print("❌ Error: HUNTER_API_KEY not found in configuration")
        return

    domain = "stripe.com"
    url = f"https://api.hunter.io/v2/domain-search?domain={domain}&api_key={api_key}"
    
    print(f"Testing Hunter.io API for domain: {domain}")
    
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Success! API is working.")
            print(f"Found {len(data.get('data', {}).get('emails', []))} emails")
            # Print first email as sample
            if data.get('data', {}).get('emails'):
                print("Sample email:", data['data']['emails'][0]['value'])
        else:
            print(f"❌ API Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    test_hunter_api()
