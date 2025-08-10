#!/usr/bin/env python3
"""
Check Instagram bio for verification token
"""

import requests
import json
import re

def check_bio_token(username, expected_token):
    """Check if token is present in Instagram bio"""
    
    try:
        # Try to get profile via web interface
        url = f"https://www.instagram.com/{username}/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
        }
        
        print(f"🔍 Checking @{username} for token: {expected_token}")
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            # Look for biography in the HTML
            html = response.text
            
            # Try to extract the profile data from the HTML
            # Instagram embeds profile data in script tags
            script_pattern = r'window\._sharedData\s*=\s*({.+?});'
            match = re.search(script_pattern, html)
            
            if match:
                try:
                    data = json.loads(match.group(1))
                    # Navigate the data structure to find biography
                    entry_data = data.get('entry_data', {})
                    profile_page = entry_data.get('ProfilePage', [{}])[0]
                    user = profile_page.get('graphql', {}).get('user', {})
                    biography = user.get('biography', '')
                    
                    print(f"📝 Biography found: '{biography}'")
                    
                    if expected_token in biography:
                        print(f"✅ Token '{expected_token}' found in bio!")
                        return True, f"Token found in @{username}'s bio"
                    else:
                        print(f"❌ Token '{expected_token}' not found in bio")
                        return False, f"Token not found in @{username}'s bio"
                        
                except json.JSONDecodeError:
                    print("❌ Could not parse Instagram data")
                    
            # Fallback: search for biography in raw HTML
            bio_match = re.search(r'"biography":"([^"]*)"', html)
            if bio_match:
                biography = bio_match.group(1)
                print(f"📝 Biography (fallback): '{biography}'")
                
                if expected_token in biography:
                    print(f"✅ Token '{expected_token}' found in bio!")
                    return True, f"Token found in @{username}'s bio"
                else:
                    print(f"❌ Token '{expected_token}' not found in bio")
                    return False, f"Token not found in @{username}'s bio"
            else:
                print("❌ Could not extract biography from profile")
                return False, "Could not extract biography"
                
        else:
            print(f"❌ Failed to fetch profile: HTTP {response.status_code}")
            return False, f"Failed to fetch profile: {response.status_code}"
            
    except Exception as e:
        print(f"❌ Error checking profile: {e}")
        return False, f"Error: {e}"

if __name__ == "__main__":
    # Test with a sample token (replace with the actual token from your verification)
    username = "lewis.t_"
    
    # Get the most recent token from database
    import sqlite3
    try:
        conn = sqlite3.connect('app_verification/app_users.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT il.instagram_username, il.verification_id, v.token
            FROM instagram_links il
            LEFT JOIN (SELECT * FROM ../verifications ORDER BY created_at DESC LIMIT 1) v 
            ON il.verification_id = v.id
            WHERE il.instagram_username = ?
            ORDER BY il.created_at DESC LIMIT 1
        ''', (username,))
        
        result = cursor.fetchone()
        if result:
            _, verification_id, token = result
            if token:
                print(f"Found verification token: {token}")
                success, message = check_bio_token(username, token)
            else:
                print("No token found in database, using sample token")
                success, message = check_bio_token(username, "ABC123")
        else:
            print("No verification found, using sample token")  
            success, message = check_bio_token(username, "ABC123")
            
        conn.close()
        
    except Exception as e:
        print(f"Database error: {e}")
        print("Using sample token")
        success, message = check_bio_token(username, "ABC123")
        
    print(f"\n📊 Result: {message}")