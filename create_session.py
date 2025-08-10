#!/usr/bin/env python3
"""
Create Instagram session from browser cookies
"""

from instagrapi import Client
import json
import os

def create_session_from_cookies():
    """Create session.json from manual cookie input"""
    
    print("🔐 Instagram Session Creator")
    print("=" * 40)
    print("Please provide your Instagram cookies from the browser:")
    print("(Go to Developer Tools > Application/Storage > Cookies > instagram.com)")
    print()
    
    # Get cookies from user
    sessionid = input("sessionid: ").strip()
    if not sessionid:
        print("❌ sessionid is required!")
        return False
    
    csrftoken = input("csrftoken (optional, we have it from headers): ").strip()
    if not csrftoken:
        csrftoken = "CQMtIQub1nKIIpJYJqwj1fj96cjcfHue"  # From your headers
    
    ds_user_id = input("ds_user_id: ").strip()
    mid = input("mid (optional): ").strip()
    
    # Create Instaloader client
    cl = Client()
    
    # Set cookies manually
    cl.set_cookie("sessionid", sessionid, domain="instagram.com")
    cl.set_cookie("csrftoken", csrftoken, domain="instagram.com")
    if ds_user_id:
        cl.set_cookie("ds_user_id", ds_user_id, domain="instagram.com")
    if mid:
        cl.set_cookie("mid", mid, domain="instagram.com")
    
    try:
        # Test the session by getting user info
        user_info = cl.account_info()
        username = user_info.username
        print(f"✅ Successfully logged in as: @{username}")
        
        # Save session
        cl.dump_settings("session.json")
        print(f"✅ Session saved to session.json")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to create session: {e}")
        return False

def create_session_from_cookie_string():
    """Alternative: Create session from full cookie string"""
    
    print("\n🍪 Alternative: Cookie String Method")
    print("=" * 40)
    print("Paste your full cookie string from the Cookie header:")
    print("(It should look like: sessionid=abc123...; csrftoken=xyz789...; ...)")
    print()
    
    cookie_string = input("Cookie string: ").strip()
    if not cookie_string:
        print("❌ Cookie string required!")
        return False
    
    # Parse cookies
    cookies = {}
    for cookie in cookie_string.split(';'):
        if '=' in cookie:
            key, value = cookie.strip().split('=', 1)
            cookies[key] = value
    
    if 'sessionid' not in cookies:
        print("❌ sessionid not found in cookie string!")
        return False
    
    # Create client with cookies
    cl = Client()
    
    # Set all cookies
    for key, value in cookies.items():
        cl.set_cookie(key, value, domain="instagram.com")
    
    try:
        # Test the session
        user_info = cl.account_info()
        username = user_info.username
        print(f"✅ Successfully logged in as: @{username}")
        
        # Save session
        cl.dump_settings("session.json")
        print(f"✅ Session saved to session.json")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to create session: {e}")
        return False

if __name__ == "__main__":
    print("Choose method:")
    print("1. Enter individual cookies")
    print("2. Paste full cookie string")
    
    choice = input("\nChoice (1 or 2): ").strip()
    
    if choice == "1":
        success = create_session_from_cookies()
    elif choice == "2":
        success = create_session_from_cookie_string()
    else:
        print("❌ Invalid choice!")
        success = False
    
    if success:
        print("\n🎉 Session created successfully!")
        print("Now restart the verification API to use the new session.")
    else:
        print("\n❌ Failed to create session. Please check your cookies.")