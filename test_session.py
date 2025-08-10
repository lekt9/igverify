#!/usr/bin/env python3
"""
Test Instagram session and scraping capabilities
"""

from instagrapi import Client
import json
import requests

def test_session_loading():
    """Test if the session file loads correctly"""
    
    print("🔍 Testing Instagram session...")
    
    try:
        cl = Client()
        print("✅ Client created")
        
        # Try to load session
        if hasattr(cl, 'load_settings_from_file'):
            cl.load_settings_from_file("session.json")
            print("✅ Session loaded from file")
        else:
            print("❌ load_settings_from_file method not found")
            # Try alternative loading
            with open('session.json', 'r') as f:
                settings = json.load(f)
                print(f"📄 Session file contains: {list(settings.keys())}")
        
        # Test getting user info
        print("\n🧪 Testing user info retrieval...")
        
        try:
            user_info = cl.account_info()
            print(f"✅ Account info: {user_info.username}")
            return True, user_info.username
        except Exception as e:
            print(f"❌ Account info failed: {e}")
        
        try:
            user_info = cl.user_info_by_username("lewis.t_")
            print(f"✅ User info by username: @{user_info.username}")
            print(f"📝 Bio: '{user_info.biography}'")
            return True, user_info.username
        except Exception as e:
            print(f"❌ User info by username failed: {e}")
        
        return False, None
        
    except Exception as e:
        print(f"❌ Session test failed: {e}")
        return False, None

def test_public_scraping():
    """Test public Instagram scraping without session"""
    
    print("\n🌐 Testing public Instagram scraping...")
    
    try:
        # Test direct web scraping
        url = "https://www.instagram.com/lewis.t_/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Cache-Control': 'no-cache',
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        print(f"📡 HTTP Status: {response.status_code}")
        
        if response.status_code == 200:
            # Look for profile data in HTML
            html = response.text
            
            # Search for biography
            if '"biography":"' in html:
                start = html.find('"biography":"') + len('"biography":"')
                end = html.find('"', start)
                bio = html[start:end]
                print(f"✅ Found bio via web scraping: '{bio}'")
                
                # Check for our token
                if 'GRRUZW' in bio:
                    print("🎉 VERIFICATION TOKEN FOUND IN BIO!")
                else:
                    print("❌ Verification token NOT found in bio")
                
                return True, bio
            else:
                print("❌ Could not find biography in HTML")
                # Show a sample of the HTML
                print(f"📄 HTML sample: {html[:500]}...")
                
        return False, None
        
    except Exception as e:
        print(f"❌ Public scraping failed: {e}")
        return False, None

def test_alternative_endpoints():
    """Test alternative Instagram endpoints"""
    
    print("\n🔄 Testing alternative endpoints...")
    
    endpoints = [
        f"https://www.instagram.com/api/v1/users/web_profile_info/?username=lewis.t_",
        f"https://i.instagram.com/api/v1/users/lewis.t_/info/",
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0',
        'X-IG-App-ID': '936619743392459',
        'X-CSRFToken': 'CQMtIQub1nKIIpJYJqwj1fj96cjcfHue',
        'Cookie': 'csrftoken=CQMtIQub1nKIIpJYJqwj1fj96cjcfHue; sessionid=76563610870%3AYb7YoBgBxauWIB%3A6%3AAYePGFGZ5Ldw3VGvB3WWqpFBqy10NaOIVJbaW6pWtQ; ds_user_id=76563610870',
    }
    
    for endpoint in endpoints:
        try:
            print(f"🔗 Testing: {endpoint}")
            response = requests.get(endpoint, headers=headers, timeout=10)
            print(f"📡 Status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if 'user' in data.get('data', {}):
                        bio = data['data']['user'].get('biography', '')
                        print(f"✅ Bio found: '{bio}'")
                        if 'GRRUZW' in bio:
                            print("🎉 TOKEN FOUND!")
                    elif 'biography' in response.text:
                        print("✅ Biography field found in response")
                        if 'GRRUZW' in response.text:
                            print("🎉 TOKEN FOUND IN RESPONSE!")
                except:
                    print(f"📄 Raw response: {response.text[:200]}...")
            else:
                print(f"❌ Failed with status {response.status_code}")
                
        except Exception as e:
            print(f"❌ Endpoint failed: {e}")

if __name__ == "__main__":
    print("🧪 Instagram Scraping Test Suite")
    print("=" * 50)
    
    # Test 1: Session-based scraping
    session_works, username = test_session_loading()
    
    # Test 2: Public scraping
    public_works, bio = test_public_scraping()
    
    # Test 3: Alternative endpoints with your cookies
    test_alternative_endpoints()
    
    print("\n📊 Summary:")
    print(f"Session-based: {'✅' if session_works else '❌'}")
    print(f"Public scraping: {'✅' if public_works else '❌'}")
    print(f"Bio found: {'✅' if bio else '❌'}")
    
    if not session_works and not public_works:
        print("\n💡 Recommendations:")
        print("1. Instagram may be blocking requests")
        print("2. Session cookies may be expired") 
        print("3. Account may be private")
        print("4. Instagram changed their API structure")
        print("5. Need to use manual verification instead")