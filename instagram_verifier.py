#!/usr/bin/env python3
"""
Instagram Account Verification System
A multi-method verification system for Instagram account ownership
"""

import secrets
import time
import json
import sqlite3
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any
from enum import Enum
import os
from pathlib import Path

try:
    from instagrapi import Client
    from instagrapi.exceptions import LoginRequired, UserNotFound
except ImportError:
    print("Please install instagrapi: pip install instagrapi")
    exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VerificationMethod(Enum):
    BIO = "bio"
    DM = "dm"
    COMMENT = "comment"
    SCREENSHOT = "screenshot"
    AUTO = "auto"


class VerificationStatus(Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"
    EXPIRED = "expired"


class SimpleCache:
    """Simple in-memory cache with TTL support"""
    def __init__(self):
        self.cache = {}
    
    def set(self, key: str, value: Any, ttl: int = 300) -> None:
        expiry = datetime.now() + timedelta(seconds=ttl)
        self.cache[key] = {'value': value, 'expiry': expiry}
    
    def get(self, key: str) -> Optional[Any]:
        if key in self.cache:
            if datetime.now() < self.cache[key]['expiry']:
                return self.cache[key]['value']
            else:
                del self.cache[key]
        return None
    
    def delete(self, key: str) -> None:
        if key in self.cache:
            del self.cache[key]


class Database:
    """Simple SQLite database for verification records"""
    def __init__(self, db_path: str = "verifications.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init_db()
    
    def init_db(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verifications (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                method TEXT,
                status TEXT DEFAULT 'pending',
                token TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                verified_at TIMESTAMP,
                ip_address TEXT,
                metadata TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verified_accounts (
                username TEXT PRIMARY KEY,
                verification_id TEXT,
                verified_at TIMESTAMP,
                last_checked TIMESTAMP,
                trust_score INTEGER DEFAULT 100
            )
        ''')
        
        self.conn.commit()
    
    def create_verification(self, verification_id: str, username: str, token: str) -> None:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO verifications (id, username, token, status)
            VALUES (?, ?, ?, ?)
        ''', (verification_id, username, token, VerificationStatus.PENDING.value))
        self.conn.commit()
    
    def update_verification(self, verification_id: str, status: VerificationStatus, method: str = None) -> None:
        cursor = self.conn.cursor()
        if status == VerificationStatus.VERIFIED:
            cursor.execute('''
                UPDATE verifications 
                SET status = ?, method = ?, verified_at = ?
                WHERE id = ?
            ''', (status.value, method, datetime.now(), verification_id))
        else:
            cursor.execute('''
                UPDATE verifications 
                SET status = ?
                WHERE id = ?
            ''', (status.value, verification_id))
        self.conn.commit()
    
    def get_verification(self, verification_id: str) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM verifications WHERE id = ?', (verification_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def mark_account_verified(self, username: str, verification_id: str) -> None:
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO verified_accounts (username, verification_id, verified_at, last_checked)
            VALUES (?, ?, ?, ?)
        ''', (username, verification_id, datetime.now(), datetime.now()))
        self.conn.commit()
    
    def is_account_verified(self, username: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM verified_accounts WHERE username = ?', (username,))
        return cursor.fetchone() is not None


class InstagramClient:
    """Wrapper for Instagram API interactions"""
    def __init__(self, session_file: str = None):
        self.client = Client()
        self.session_file = session_file or "session.json"
        self.load_session()
    
    def load_session(self) -> bool:
        """Load session from file or cookies"""
        try:
            if os.path.exists(self.session_file):
                self.client.load_settings_from_file(self.session_file)
                logger.info("Session loaded successfully")
                return True
            else:
                logger.warning("Session file not found. Please run cookies.py first")
                return False
        except Exception as e:
            logger.error(f"Error loading session: {e}")
            return False
    
    def get_user_info(self, username: str) -> Optional[Dict]:
        """Get user information by username"""
        try:
            # Try the working alternative endpoint first
            import requests
            import json
            
            url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0',
                'X-IG-App-ID': '936619743392459',
                'X-CSRFToken': 'CQMtIQub1nKIIpJYJqwj1fj96cjcfHue',
                'Cookie': 'csrftoken=CQMtIQub1nKIIpJYJqwj1fj96cjcfHue; sessionid=76563610870%3AYb7YoBgBxauWIB%3A6%3AAYePGFGZ5Ldw3VGvB3WWqpFBqy10NaOIVJbaW6pWtQ; ds_user_id=76563610870',
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                user_data = data.get('data', {}).get('user', {})
                if user_data:
                    return {
                        'id': user_data.get('id'),
                        'username': user_data.get('username'),
                        'full_name': user_data.get('full_name', ''),
                        'biography': user_data.get('biography', ''),
                        'is_verified': user_data.get('is_verified', False),
                        'is_private': user_data.get('is_private', False)
                    }
            
            # Fallback to original method if alternative fails
            user = self.client.user_info_by_username(username)
            return {
                'id': user.pk,
                'username': user.username,
                'full_name': user.full_name,
                'biography': user.biography,
                'is_verified': user.is_verified,
                'is_private': user.is_private
            }
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return None
    
    def send_dm(self, username: str, message: str) -> bool:
        """Send direct message to user"""
        try:
            user_id = self.client.user_id_from_username(username)
            self.client.direct_send_message(message, user_ids=[user_id])
            logger.info(f"DM sent to {username}")
            return True
        except Exception as e:
            logger.error(f"Error sending DM: {e}")
            return False
    
    def get_recent_dms(self, username: str, limit: int = 10) -> list:
        """Get recent DMs from a specific user"""
        try:
            threads = self.client.direct_threads(amount=20)
            for thread in threads:
                for user in thread.users:
                    if user.username == username:
                        messages = self.client.direct_messages(thread.id, amount=limit)
                        return [{'text': msg.text, 'timestamp': msg.timestamp} for msg in messages if msg.text]
            return []
        except Exception as e:
            logger.error(f"Error getting DMs: {e}")
            return []


class BioVerification:
    """Bio-based verification method"""
    def __init__(self, instagram_client: InstagramClient, cache: SimpleCache):
        self.client = instagram_client
        self.cache = cache
        self.token_ttl = 600  # 10 minutes
    
    def generate_token(self, username: str) -> str:
        """Generate unique verification token"""
        token = secrets.token_urlsafe(4)[:6].upper()
        self.cache.set(f"bio_token:{username}", token, self.token_ttl)
        return token
    
    def verify(self, username: str) -> Tuple[bool, str]:
        """Check if token is in user's bio"""
        expected_token = self.cache.get(f"bio_token:{username}")
        if not expected_token:
            return False, "Token expired"
        
        user_info = self.client.get_user_info(username)
        if not user_info:
            return False, "User not found"
        
        bio = user_info.get('biography', '')
        if expected_token in bio:
            self.cache.delete(f"bio_token:{username}")
            return True, "Verified via bio"
        
        return False, "Token not found in bio"


class DMVerification:
    """DM-based verification method"""
    def __init__(self, instagram_client: InstagramClient, cache: SimpleCache):
        self.client = instagram_client
        self.cache = cache
        self.code_ttl = 300  # 5 minutes
    
    def send_code(self, username: str) -> str:
        """Send verification code via DM"""
        code = secrets.token_hex(3).upper()
        message = f"""Instagram Verification Code: {code}

Please reply with this exact code to verify your account.
This code will expire in 5 minutes.

Do not share this code with anyone."""
        
        if self.client.send_dm(username, message):
            self.cache.set(f"dm_code:{username}", code, self.code_ttl)
            return code
        return None
    
    def verify(self, username: str) -> Tuple[bool, str]:
        """Check if user replied with correct code"""
        expected_code = self.cache.get(f"dm_code:{username}")
        if not expected_code:
            return False, "Code expired"
        
        messages = self.client.get_recent_dms(username, limit=5)
        for msg in messages:
            if expected_code in msg['text'].upper():
                self.cache.delete(f"dm_code:{username}")
                return True, "Verified via DM"
        
        return False, "Code not received"


class CommentVerification:
    """Comment-based verification method"""
    def __init__(self, instagram_client: InstagramClient, cache: SimpleCache, verification_post_url: str = None):
        self.client = instagram_client
        self.cache = cache
        self.verification_post_url = verification_post_url
        self.code_ttl = 300  # 5 minutes
    
    def generate_code(self, username: str) -> str:
        """Generate comment verification code"""
        code = f"VERIFY_{secrets.token_hex(3).upper()}"
        self.cache.set(f"comment_code:{username}", code, self.code_ttl)
        return code
    
    def verify(self, username: str) -> Tuple[bool, str]:
        """Check if user commented with correct code"""
        # Note: This would require monitoring comments on a specific post
        # For now, returning a placeholder
        return False, "Comment verification not fully implemented"


class InstagramVerifier:
    """Main verification manager"""
    def __init__(self, session_file: str = None):
        self.cache = SimpleCache()
        self.db = Database()
        self.instagram = InstagramClient(session_file)
        
        # Initialize verification methods
        self.bio_verifier = BioVerification(self.instagram, self.cache)
        self.dm_verifier = DMVerification(self.instagram, self.cache)
        self.comment_verifier = CommentVerification(self.instagram, self.cache)
    
    def start_verification(self, username: str, method: VerificationMethod = VerificationMethod.AUTO) -> Dict:
        """Start verification process"""
        # Check if already verified
        if self.db.is_account_verified(username):
            return {
                'success': True,
                'message': 'Account already verified',
                'verification_id': None
            }
        
        # Generate verification ID
        verification_id = hashlib.sha256(f"{username}{time.time()}".encode()).hexdigest()[:12]
        
        if method == VerificationMethod.BIO:
            token = self.bio_verifier.generate_token(username)
            self.db.create_verification(verification_id, username, token)
            return {
                'success': True,
                'method': 'bio',
                'verification_id': verification_id,
                'token': token,
                'message': f'Please add this token to your Instagram bio: {token}'
            }
        
        elif method == VerificationMethod.DM:
            code = self.dm_verifier.send_code(username)
            if code:
                self.db.create_verification(verification_id, username, code)
                return {
                    'success': True,
                    'method': 'dm',
                    'verification_id': verification_id,
                    'message': 'Check your Instagram DMs for the verification code'
                }
            else:
                return {
                    'success': False,
                    'message': 'Failed to send DM'
                }
        
        elif method == VerificationMethod.COMMENT:
            code = self.comment_verifier.generate_code(username)
            self.db.create_verification(verification_id, username, code)
            return {
                'success': True,
                'method': 'comment',
                'verification_id': verification_id,
                'code': code,
                'message': f'Comment with this code on our verification post: {code}'
            }
        
        elif method == VerificationMethod.AUTO:
            # Try bio method first as it's most reliable
            return self.start_verification(username, VerificationMethod.BIO)
        
        return {
            'success': False,
            'message': 'Invalid verification method'
        }
    
    def check_verification(self, verification_id: str) -> Dict:
        """Check verification status"""
        verification = self.db.get_verification(verification_id)
        if not verification:
            return {
                'success': False,
                'message': 'Verification not found'
            }
        
        if verification['status'] == VerificationStatus.VERIFIED.value:
            return {
                'success': True,
                'status': 'verified',
                'message': 'Account already verified'
            }
        
        username = verification['username']
        
        # Check based on the method being used
        # Try bio verification
        success, message = self.bio_verifier.verify(username)
        if success:
            self.db.update_verification(verification_id, VerificationStatus.VERIFIED, VerificationMethod.BIO.value)
            self.db.mark_account_verified(username, verification_id)
            return {
                'success': True,
                'status': 'verified',
                'message': message
            }
        
        # Try DM verification
        success, message = self.dm_verifier.verify(username)
        if success:
            self.db.update_verification(verification_id, VerificationStatus.VERIFIED, VerificationMethod.DM.value)
            self.db.mark_account_verified(username, verification_id)
            return {
                'success': True,
                'status': 'verified',
                'message': message
            }
        
        return {
            'success': False,
            'status': 'pending',
            'message': 'Verification still pending'
        }


def main():
    """CLI interface for testing"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Instagram Account Verification System')
    parser.add_argument('action', choices=['start', 'check', 'status'], help='Action to perform')
    parser.add_argument('-u', '--username', help='Instagram username')
    parser.add_argument('-m', '--method', choices=['bio', 'dm', 'comment', 'auto'], default='auto', help='Verification method')
    parser.add_argument('-v', '--verification-id', help='Verification ID to check')
    parser.add_argument('-s', '--session', help='Session file path', default='session.json')
    
    args = parser.parse_args()
    
    verifier = InstagramVerifier(args.session)
    
    if args.action == 'start':
        if not args.username:
            print("Username required for starting verification")
            return
        
        method = VerificationMethod[args.method.upper()]
        result = verifier.start_verification(args.username, method)
        
        print(f"\nVerification Started:")
        print(f"Status: {'✓' if result['success'] else '✗'}")
        print(f"Message: {result['message']}")
        if result.get('verification_id'):
            print(f"Verification ID: {result['verification_id']}")
        if result.get('token'):
            print(f"Token: {result['token']}")
    
    elif args.action == 'check':
        if not args.verification_id:
            print("Verification ID required for checking status")
            return
        
        result = verifier.check_verification(args.verification_id)
        
        print(f"\nVerification Status:")
        print(f"Status: {result.get('status', 'unknown')}")
        print(f"Message: {result['message']}")
    
    elif args.action == 'status':
        if not args.username:
            print("Username required for checking status")
            return
        
        is_verified = verifier.db.is_account_verified(args.username)
        print(f"\n{args.username}: {'✓ Verified' if is_verified else '✗ Not Verified'}")


if __name__ == "__main__":
    main()