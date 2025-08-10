#!/usr/bin/env python3
"""
Create session from your provided cookies
"""

from instagrapi import Client
import json

def create_session():
    """Create session.json from your cookies"""
    
    # Your cookies from the request
    cookies = {
        'csrftoken': 'CQMtIQub1nKIIpJYJqwj1fj96cjcfHue',
        'datr': 'myeHaBiIY9slKBplPkXd83Hc',
        'ig_did': 'A0186A9B-2745-423C-9E2A-FDC9176A8E2A',
        'wd': '1429x969',
        'mid': 'aIcnnAAEAAHd1KK01LCiQI1s-yUz',
        'ig_nrcb': '1',
        'ps_l': '1',
        'ps_n': '1',
        'sessionid': '76563610870%3AYb7YoBgBxauWIB%3A6%3AAYePGFGZ5Ldw3VGvB3WWqpFBqy10NaOIVJbaW6pWtQ',
        'ds_user_id': '76563610870',
        'rur': '"VLL\05476563610870\0541786374669:01fe6d2b71531dac3c838b2581f02442862ef912fb39d062f87a83b59c3f498d2f3e8250"'
    }
    
    print("🔐 Creating Instagram session...")
    
    # Create Instagrapi client
    cl = Client()
    
    # Set cookies using requests session
    import requests
    for key, value in cookies.items():
        cl.private.cookies[key] = value
    
    # Set additional headers that Instagram expects
    cl.set_user_agent("Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0")
    
    try:
        # Test the session by getting user info
        print("Testing session...")
        user_info = cl.account_info()
        username = user_info.username
        print(f"✅ Successfully logged in as: @{username}")
        print(f"User ID: {user_info.pk}")
        print(f"Full Name: {user_info.full_name}")
        
        # Save session
        cl.dump_settings("session.json")
        print(f"✅ Session saved to session.json")
        
        return True, username
        
    except Exception as e:
        print(f"❌ Failed to create session: {e}")
        print("This might be due to:")
        print("1. Expired cookies")
        print("2. Instagram security measures")
        print("3. Need to login again in browser")
        return False, None

if __name__ == "__main__":
    success, username = create_session()
    
    if success:
        print(f"\n🎉 Session created successfully for @{username}!")
        print("Now restart the verification API to use the new session.")
    else:
        print("\n❌ Failed to create session.")
        print("Please login to Instagram in your browser and try again.")