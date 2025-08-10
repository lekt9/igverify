#!/usr/bin/env python3
"""
Simple session creation for Instagram verification
"""

import json
from datetime import datetime

def create_simple_session():
    """Create a basic session.json file with your cookies"""
    
    # Your session data
    session_data = {
        "cookies": {
            "csrftoken": "CQMtIQub1nKIIpJYJqwj1fj96cjcfHue",
            "sessionid": "76563610870%3AYb7YoBgBxauWIB%3A6%3AAYePGFGZ5Ldw3VGvB3WWqpFBqy10NaOIVJbaW6pWtQ",
            "ds_user_id": "76563610870",
            "mid": "aIcnnAAEAAHd1KK01LCiQI1s-yUz",
            "ig_did": "A0186A9B-2745-423C-9E2A-FDC9176A8E2A",
            "datr": "myeHaBiIY9slKBplPkXd83Hc",
            "ig_nrcb": "1",
            "ps_l": "1", 
            "ps_n": "1",
            "wd": "1429x969",
            "rur": "\"VLL\\05476563610870\\0541786374669:01fe6d2b71531dac3c838b2581f02442862ef912fb39d062f87a83b59c3f498d2f3e8250\""
        },
        "user_id": "76563610870",
        "username": "lewis.t_",  # Your Instagram username
        "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0",
        "device_settings": {
            "app_version": "269.0.0.18.75",
            "android_version": 28,
            "android_release": "9.0",
            "dpi": "480dpi",
            "resolution": "1080x1920",
            "manufacturer": "OnePlus",
            "device": "ONEPLUS A6000",
            "model": "OnePlus 6T",
            "cpu": "qcom",
            "version_code": "314665256"
        },
        "created_at": datetime.now().isoformat()
    }
    
    print("🔐 Creating session.json...")
    
    with open('session.json', 'w') as f:
        json.dump(session_data, f, indent=2)
    
    print("✅ Session file created successfully!")
    print(f"Username: @{session_data['username']}")
    print(f"User ID: {session_data['user_id']}")
    
    return True

if __name__ == "__main__":
    create_simple_session()
    print("\n🎉 Session created! Now restart the verification API.")
    print("The API will now be able to check Instagram profiles.")