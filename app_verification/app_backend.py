#!/usr/bin/env python3
"""
App Backend with Instagram Verification Integration
Allows app users to verify they own the Instagram account they claim
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import jwt
import hashlib
import secrets
import sqlite3
import httpx
import asyncio
import logging
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="App Backend with Instagram Verification",
    description="Backend for mobile app with Instagram account verification",
    version="1.0.0"
)

# CORS for mobile app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
INSTAGRAM_VERIFICATION_API = "http://localhost:8000"  # Our Instagram verification API
API_PORT = 8003  # App backend port

# Security
security = HTTPBearer()


# Database Models
class UserDatabase:
    def __init__(self, db_path: str = "app_users.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init_db()
    
    def init_db(self):
        cursor = self.conn.cursor()
        
        # App users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Instagram verification links
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS instagram_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                instagram_username TEXT NOT NULL,
                verification_id TEXT,
                verification_status TEXT DEFAULT 'pending',
                verified_at TIMESTAMP,
                trust_score INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, instagram_username)
            )
        ''')
        
        # Verification attempts log
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verification_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                instagram_username TEXT NOT NULL,
                verification_id TEXT,
                method TEXT,
                status TEXT,
                attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        self.conn.commit()


# Initialize database
db = UserDatabase()


# Pydantic Models
class UserSignup(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime
    instagram_accounts: List[Dict] = []


class InstagramLinkRequest(BaseModel):
    instagram_username: str = Field(..., description="Instagram username to link")
    verification_method: str = Field("bio", description="Verification method: bio, dm, comment, auto")


class InstagramVerificationStatus(BaseModel):
    instagram_username: str
    verification_status: str
    verification_id: Optional[str] = None
    verified_at: Optional[datetime] = None
    trust_score: int = 0


class AppUser(BaseModel):
    id: int
    username: str
    email: str
    verified_instagram: Optional[str] = None
    instagram_accounts: List[InstagramVerificationStatus] = []


# Helper Functions
def hash_password(password: str) -> str:
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return hash_password(plain_password) == hashed_password


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from JWT token"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("user_id")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    
    cursor = db.conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return dict(user)


# API Endpoints
@app.post("/api/signup", response_model=Dict)
async def signup(user_data: UserSignup):
    """
    Create a new app user account
    """
    cursor = db.conn.cursor()
    
    # Check if user exists
    cursor.execute(
        "SELECT id FROM users WHERE username = ? OR email = ?",
        (user_data.username, user_data.email)
    )
    if cursor.fetchone():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists"
        )
    
    # Create user
    password_hash = hash_password(user_data.password)
    cursor.execute(
        "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
        (user_data.username, user_data.email, password_hash)
    )
    db.conn.commit()
    
    user_id = cursor.lastrowid
    
    # Create access token
    access_token = create_access_token(
        data={"user_id": user_id, "username": user_data.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return {
        "user_id": user_id,
        "username": user_data.username,
        "access_token": access_token,
        "token_type": "bearer"
    }


@app.post("/api/login", response_model=Dict)
async def login(user_data: UserLogin):
    """
    Login to app account
    """
    cursor = db.conn.cursor()
    cursor.execute(
        "SELECT * FROM users WHERE username = ?",
        (user_data.username,)
    )
    user = cursor.fetchone()
    
    if not user or not verify_password(user_data.password, user['password_hash']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    # Create access token
    access_token = create_access_token(
        data={"user_id": user['id'], "username": user['username']},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return {
        "user_id": user['id'],
        "username": user['username'],
        "access_token": access_token,
        "token_type": "bearer"
    }


@app.get("/api/me", response_model=AppUser)
async def get_me(current_user: dict = Depends(get_current_user)):
    """
    Get current user's profile with Instagram verifications
    """
    cursor = db.conn.cursor()
    
    # Get Instagram links
    cursor.execute(
        """
        SELECT * FROM instagram_links 
        WHERE user_id = ? 
        ORDER BY verified_at DESC
        """,
        (current_user['id'],)
    )
    instagram_accounts = []
    verified_instagram = None
    
    for row in cursor.fetchall():
        account = InstagramVerificationStatus(
            instagram_username=row['instagram_username'],
            verification_status=row['verification_status'],
            verification_id=row['verification_id'],
            verified_at=row['verified_at'],
            trust_score=row['trust_score']
        )
        instagram_accounts.append(account)
        
        # Set primary verified account
        if row['verification_status'] == 'verified' and not verified_instagram:
            verified_instagram = row['instagram_username']
    
    return AppUser(
        id=current_user['id'],
        username=current_user['username'],
        email=current_user['email'],
        verified_instagram=verified_instagram,
        instagram_accounts=instagram_accounts
    )


@app.post("/api/instagram/link")
async def link_instagram_account(
    request: InstagramLinkRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Start the process to link an Instagram account to the app user
    
    This initiates verification to prove the user owns the Instagram account
    """
    cursor = db.conn.cursor()
    
    # Check if already linked
    cursor.execute(
        """
        SELECT * FROM instagram_links 
        WHERE user_id = ? AND instagram_username = ?
        """,
        (current_user['id'], request.instagram_username)
    )
    existing = cursor.fetchone()
    
    if existing and existing['verification_status'] == 'verified':
        return {
            "success": True,
            "message": "Instagram account already verified",
            "instagram_username": request.instagram_username,
            "verified": True
        }
    
    # Start verification with Instagram verification API
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{INSTAGRAM_VERIFICATION_API}/api/v1/verify/start",
                json={
                    "username": request.instagram_username,
                    "method": request.verification_method
                }
            )
            verification_data = response.json()
            
            if not verification_data.get('success'):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=verification_data.get('message', 'Verification failed to start')
                )
            
            # Store verification attempt
            verification_id = verification_data.get('verification_id')
            
            if existing:
                # Update existing link
                cursor.execute(
                    """
                    UPDATE instagram_links 
                    SET verification_id = ?, verification_status = 'pending'
                    WHERE user_id = ? AND instagram_username = ?
                    """,
                    (verification_id, current_user['id'], request.instagram_username)
                )
            else:
                # Create new link
                cursor.execute(
                    """
                    INSERT INTO instagram_links 
                    (user_id, instagram_username, verification_id, verification_status)
                    VALUES (?, ?, ?, 'pending')
                    """,
                    (current_user['id'], request.instagram_username, verification_id)
                )
            
            # Log attempt
            cursor.execute(
                """
                INSERT INTO verification_attempts 
                (user_id, instagram_username, verification_id, method, status)
                VALUES (?, ?, ?, ?, 'started')
                """,
                (current_user['id'], request.instagram_username, verification_id, 
                 request.verification_method)
            )
            
            db.conn.commit()
            
            return {
                "success": True,
                "verification_id": verification_id,
                "instagram_username": request.instagram_username,
                "method": request.verification_method,
                "message": verification_data.get('message'),
                "token": verification_data.get('token'),  # For bio method
                "next_step": get_next_step_message(request.verification_method, verification_data)
            }
            
        except httpx.RequestError as e:
            logger.error(f"Error contacting verification API: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Verification service unavailable"
            )


@app.get("/api/instagram/verify/{verification_id}")
async def check_instagram_verification(
    verification_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Check the status of Instagram account verification
    """
    cursor = db.conn.cursor()
    
    # Get verification record
    cursor.execute(
        """
        SELECT * FROM instagram_links 
        WHERE user_id = ? AND verification_id = ?
        """,
        (current_user['id'], verification_id)
    )
    link = cursor.fetchone()
    
    if not link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Verification not found"
        )
    
    # Check with Instagram verification API
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{INSTAGRAM_VERIFICATION_API}/api/v1/verify/check",
                json={"verification_id": verification_id}
            )
            verification_data = response.json()
            
            # Update local status
            if verification_data.get('status') == 'verified':
                cursor.execute(
                    """
                    UPDATE instagram_links 
                    SET verification_status = 'verified', 
                        verified_at = ?, 
                        trust_score = 100
                    WHERE user_id = ? AND verification_id = ?
                    """,
                    (datetime.now(), current_user['id'], verification_id)
                )
                
                # Update attempt log
                cursor.execute(
                    """
                    UPDATE verification_attempts 
                    SET status = 'verified'
                    WHERE user_id = ? AND verification_id = ?
                    """,
                    (current_user['id'], verification_id)
                )
                
                db.conn.commit()
                
                return {
                    "success": True,
                    "verified": True,
                    "instagram_username": link['instagram_username'],
                    "message": "Instagram account successfully verified!"
                }
            
            return {
                "success": True,
                "verified": False,
                "status": verification_data.get('status', 'pending'),
                "instagram_username": link['instagram_username'],
                "message": verification_data.get('message', 'Verification pending')
            }
            
        except httpx.RequestError as e:
            logger.error(f"Error contacting verification API: {e}")
            return {
                "success": False,
                "verified": False,
                "status": "error",
                "message": "Could not check verification status"
            }


@app.delete("/api/instagram/unlink/{instagram_username}")
async def unlink_instagram_account(
    instagram_username: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Unlink an Instagram account from the app user
    """
    cursor = db.conn.cursor()
    cursor.execute(
        """
        DELETE FROM instagram_links 
        WHERE user_id = ? AND instagram_username = ?
        """,
        (current_user['id'], instagram_username)
    )
    
    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Instagram account not linked"
        )
    
    db.conn.commit()
    
    return {
        "success": True,
        "message": f"Instagram account @{instagram_username} unlinked"
    }


@app.get("/api/instagram/verified-users")
async def get_verified_instagram_users():
    """
    Get all app users with verified Instagram accounts
    Useful for showing verified badges, social features, etc.
    """
    cursor = db.conn.cursor()
    cursor.execute(
        """
        SELECT 
            u.id,
            u.username,
            il.instagram_username,
            il.verified_at,
            il.trust_score
        FROM users u
        INNER JOIN instagram_links il ON u.id = il.user_id
        WHERE il.verification_status = 'verified'
        ORDER BY il.verified_at DESC
        """
    )
    
    verified_users = []
    for row in cursor.fetchall():
        verified_users.append({
            "app_username": row['username'],
            "instagram_username": row['instagram_username'],
            "verified_at": row['verified_at'],
            "trust_score": row['trust_score']
        })
    
    return {
        "total": len(verified_users),
        "users": verified_users
    }


@app.post("/api/instagram/reverify")
async def reverify_instagram_account(
    instagram_username: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Re-verify an Instagram account (useful if trust score drops or periodic checks)
    """
    cursor = db.conn.cursor()
    cursor.execute(
        """
        SELECT * FROM instagram_links 
        WHERE user_id = ? AND instagram_username = ?
        """,
        (current_user['id'], instagram_username)
    )
    link = cursor.fetchone()
    
    if not link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Instagram account not linked"
        )
    
    # Reset verification status and start new verification
    cursor.execute(
        """
        UPDATE instagram_links 
        SET verification_status = 'pending', trust_score = trust_score - 10
        WHERE user_id = ? AND instagram_username = ?
        """,
        (current_user['id'], instagram_username)
    )
    db.conn.commit()
    
    # Start new verification
    return await link_instagram_account(
        InstagramLinkRequest(
            instagram_username=instagram_username,
            verification_method="bio"
        ),
        current_user
    )


def get_next_step_message(method: str, verification_data: dict) -> str:
    """
    Get user-friendly next step message based on verification method
    """
    if method == "bio":
        token = verification_data.get('token')
        return f"Please add '{token}' to your Instagram bio, then check back here"
    elif method == "dm":
        return "Check your Instagram DMs for a verification code and reply with it"
    elif method == "comment":
        code = verification_data.get('code')
        return f"Comment '{code}' on our verification post"
    else:
        return "Follow the verification instructions sent to you"


@app.get("/api/stats")
async def get_app_stats():
    """
    Get app statistics including verification metrics
    """
    cursor = db.conn.cursor()
    
    stats = {}
    
    # Total users
    cursor.execute("SELECT COUNT(*) as count FROM users")
    stats['total_users'] = cursor.fetchone()['count']
    
    # Verified Instagram accounts
    cursor.execute(
        "SELECT COUNT(*) as count FROM instagram_links WHERE verification_status = 'verified'"
    )
    stats['verified_instagram_accounts'] = cursor.fetchone()['count']
    
    # Users with verified Instagram
    cursor.execute(
        """
        SELECT COUNT(DISTINCT user_id) as count 
        FROM instagram_links 
        WHERE verification_status = 'verified'
        """
    )
    stats['users_with_verified_instagram'] = cursor.fetchone()['count']
    
    # Verification success rate
    cursor.execute(
        """
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN status = 'verified' THEN 1 ELSE 0 END) as verified
        FROM verification_attempts
        """
    )
    row = cursor.fetchone()
    if row['total'] > 0:
        stats['verification_success_rate'] = (row['verified'] / row['total']) * 100
    else:
        stats['verification_success_rate'] = 0
    
    # Recent verifications
    cursor.execute(
        """
        SELECT 
            u.username as app_user,
            il.instagram_username,
            il.verified_at
        FROM instagram_links il
        JOIN users u ON il.user_id = u.id
        WHERE il.verification_status = 'verified'
        ORDER BY il.verified_at DESC
        LIMIT 5
        """
    )
    stats['recent_verifications'] = [dict(row) for row in cursor.fetchall()]
    
    return stats


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)