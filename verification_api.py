#!/usr/bin/env python3
"""
Instagram Verification API using FastAPI
A RESTful API for Instagram account verification
"""

from fastapi import FastAPI, HTTPException, Request, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import uvicorn
import asyncio
import logging
from enum import Enum
import os
import base64
from pathlib import Path

# Import our verification system
from instagram_verifier import (
    InstagramVerifier,
    VerificationMethod,
    VerificationStatus,
    SimpleCache,
    Database
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Instagram Verification API",
    description="Multi-method Instagram account ownership verification system",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
verifier = None
rate_limiter = SimpleCache()

# Auto-polling storage - keeps track of pending verifications
active_verifications = {}  # {verification_id: {"username": str, "method": str, "created_at": datetime}}


# Pydantic models for request/response
class VerificationStartRequest(BaseModel):
    username: str = Field(..., description="Instagram username to verify")
    method: Optional[str] = Field("auto", description="Verification method: bio, dm, comment, screenshot, auto")
    callback_url: Optional[str] = Field(None, description="Webhook URL for verification completion")


class VerificationCheckRequest(BaseModel):
    verification_id: str = Field(..., description="Verification ID to check")


class VerificationResponse(BaseModel):
    success: bool
    message: str
    verification_id: Optional[str] = None
    status: Optional[str] = None
    method: Optional[str] = None
    token: Optional[str] = None
    expires_at: Optional[datetime] = None


class AccountStatusResponse(BaseModel):
    username: str
    is_verified: bool
    verification_id: Optional[str] = None
    verified_at: Optional[datetime] = None
    trust_score: Optional[int] = None


class ScreenshotVerificationRequest(BaseModel):
    username: str
    verification_id: str
    image_base64: str = Field(..., description="Base64 encoded screenshot image")


class BatchVerificationRequest(BaseModel):
    usernames: List[str] = Field(..., description="List of usernames to verify")
    method: Optional[str] = Field("auto", description="Verification method to use for all")


class RateLimitMiddleware:
    """Simple rate limiting middleware"""
    def __init__(self, cache: SimpleCache, max_requests: int = 10, window: int = 60):
        self.cache = cache
        self.max_requests = max_requests
        self.window = window
    
    def check_rate_limit(self, client_ip: str, endpoint: str) -> bool:
        key = f"rate:{client_ip}:{endpoint}"
        current = self.cache.get(key) or 0
        
        if current >= self.max_requests:
            return False
        
        self.cache.set(key, current + 1, self.window)
        return True


async def auto_polling_task():
    """Background task that polls pending verifications every 10 seconds"""
    while True:
        try:
            current_time = datetime.now()
            expired_verifications = []
            
            for verification_id, data in active_verifications.items():
                # Check if verification has expired (30 minutes)
                if current_time - data["created_at"] > timedelta(minutes=30):
                    expired_verifications.append(verification_id)
                    logger.info(f"Verification {verification_id} expired after 30 minutes")
                    continue
                
                # Poll verification status
                username = data["username"]
                method = data["method"]
                
                try:
                    if method == "bio":
                        success, message = verifier.bio_verifier.verify(username)
                    elif method == "dm":
                        success, message = verifier.dm_verifier.verify(username)  
                    elif method == "comment":
                        success, message = verifier.comment_verifier.verify(username)
                    else:
                        continue
                    
                    if success:
                        logger.info(f"✅ Auto-polling verified {username} via {method}")
                        # Store verification result
                        verifier.db.store_verification(verification_id, username, method, "completed", message)
                        expired_verifications.append(verification_id)  # Remove from active polling
                        
                except Exception as e:
                    logger.error(f"Error polling verification {verification_id}: {e}")
            
            # Clean up expired/completed verifications
            for verification_id in expired_verifications:
                active_verifications.pop(verification_id, None)
            
            await asyncio.sleep(10)  # Poll every 10 seconds
            
        except Exception as e:
            logger.error(f"Error in auto-polling task: {e}")
            await asyncio.sleep(10)

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global verifier
    
    # Check if session file exists
    session_file = os.getenv("INSTAGRAM_SESSION_FILE", "session.json")
    if not os.path.exists(session_file):
        logger.warning(f"Session file {session_file} not found. Please run cookies.py first")
    
    # Initialize verifier
    verifier = InstagramVerifier(session_file)
    logger.info("Instagram Verifier initialized")
    
    # Start auto-polling background task
    asyncio.create_task(auto_polling_task())
    logger.info("Auto-polling task started (10s interval, 30min timeout)")


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": "Instagram Verification API",
        "version": "1.0.0",
        "endpoints": {
            "start_verification": "/api/v1/verify/start",
            "check_verification": "/api/v1/verify/check",
            "account_status": "/api/v1/account/{username}/status",
            "screenshot_verification": "/api/v1/verify/screenshot",
            "batch_verification": "/api/v1/verify/batch",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "instagram_client": verifier.instagram.client is not None,
            "database": verifier.db.conn is not None,
            "cache": True
        }
    }


@app.post("/api/v1/verify/start", response_model=VerificationResponse)
async def start_verification(
    request: VerificationStartRequest,
    client_request: Request,
    background_tasks: BackgroundTasks
):
    """
    Start verification process for an Instagram account
    
    Methods available:
    - bio: User adds token to their Instagram bio
    - dm: Verification code sent via DM
    - comment: User comments on verification post
    - screenshot: User uploads screenshot proof
    - auto: Automatically selects best method
    """
    
    # Rate limiting
    client_ip = client_request.client.host
    current = rate_limiter.get(f"rate:{client_ip}:verify")
    if current and current > 5:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again later.")
    
    rate_limiter.set(f"rate:{client_ip}:verify", (current or 0) + 1, 3600)
    
    try:
        # Convert method string to enum
        method = VerificationMethod[request.method.upper()]
        
        # Start verification
        result = verifier.start_verification(request.username, method)
        
        # Add to active polling if verification started successfully
        if result.get('verification_id') and result.get('success'):
            verification_id = result['verification_id']
            active_verifications[verification_id] = {
                "username": request.username,
                "method": request.method,
                "created_at": datetime.now()
            }
            logger.info(f"Added {verification_id} to auto-polling queue")
        
        # If callback URL provided, schedule background task
        if request.callback_url and result.get('verification_id'):
            background_tasks.add_task(
                monitor_verification,
                result['verification_id'],
                request.callback_url
            )
        
        # Calculate expiration time
        expires_at = None
        if result.get('success'):
            expires_at = datetime.now() + timedelta(minutes=10)
        
        return VerificationResponse(
            success=result.get('success', False),
            message=result.get('message', ''),
            verification_id=result.get('verification_id'),
            method=result.get('method'),
            token=result.get('token'),
            expires_at=expires_at
        )
    
    except KeyError:
        raise HTTPException(status_code=400, detail="Invalid verification method")
    except Exception as e:
        logger.error(f"Error starting verification: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/verify/check", response_model=VerificationResponse)
async def check_verification(request: VerificationCheckRequest):
    """
    Check the status of a verification attempt
    
    Returns current status: pending, verified, failed, or expired
    """
    try:
        result = verifier.check_verification(request.verification_id)
        
        return VerificationResponse(
            success=result.get('success', False),
            message=result.get('message', ''),
            verification_id=request.verification_id,
            status=result.get('status')
        )
    
    except Exception as e:
        logger.error(f"Error checking verification: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/account/{username}/status", response_model=AccountStatusResponse)
async def get_account_status(username: str):
    """
    Get verification status for a specific Instagram account
    """
    try:
        is_verified = verifier.db.is_account_verified(username)
        
        response = AccountStatusResponse(
            username=username,
            is_verified=is_verified
        )
        
        if is_verified:
            # Get additional details from database
            cursor = verifier.db.conn.cursor()
            cursor.execute(
                "SELECT * FROM verified_accounts WHERE username = ?",
                (username,)
            )
            row = cursor.fetchone()
            if row:
                response.verification_id = row['verification_id']
                response.verified_at = row['verified_at']
                response.trust_score = row['trust_score']
        
        return response
    
    except Exception as e:
        logger.error(f"Error getting account status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/verify/screenshot")
async def verify_screenshot(request: ScreenshotVerificationRequest):
    """
    Submit a screenshot for manual verification
    
    The screenshot should show:
    1. The Instagram profile page
    2. The username clearly visible
    3. The verification token in the bio or a recent post
    """
    try:
        # Decode base64 image
        image_data = base64.b64decode(request.image_base64)
        
        # Save screenshot for processing
        screenshot_dir = Path("screenshots")
        screenshot_dir.mkdir(exist_ok=True)
        
        filename = f"{request.verification_id}_{datetime.now().timestamp()}.png"
        filepath = screenshot_dir / filename
        
        with open(filepath, "wb") as f:
            f.write(image_data)
        
        # Queue for manual review (in production, this would trigger OCR/ML processing)
        verifier.db.conn.execute(
            "UPDATE verifications SET metadata = ? WHERE id = ?",
            (json.dumps({"screenshot": str(filepath)}), request.verification_id)
        )
        verifier.db.conn.commit()
        
        return {
            "success": True,
            "message": "Screenshot submitted for review",
            "verification_id": request.verification_id,
            "status": "pending_review"
        }
    
    except Exception as e:
        logger.error(f"Error processing screenshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/verify/batch")
async def batch_verification(
    request: BatchVerificationRequest,
    background_tasks: BackgroundTasks
):
    """
    Start verification for multiple accounts at once
    
    Useful for bulk verification processes
    """
    try:
        results = []
        method = VerificationMethod[request.method.upper()]
        
        for username in request.usernames[:10]:  # Limit to 10 at a time
            result = verifier.start_verification(username, method)
            results.append({
                "username": username,
                "verification_id": result.get('verification_id'),
                "success": result.get('success'),
                "message": result.get('message')
            })
            
            # Add small delay to avoid rate limiting
            await asyncio.sleep(1)
        
        return {
            "success": True,
            "total": len(request.usernames),
            "processed": len(results),
            "results": results
        }
    
    except Exception as e:
        logger.error(f"Error in batch verification: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/verify/poll/{verification_id}")
async def poll_verification(verification_id: str, timeout: int = 30):
    """
    Long polling endpoint for verification status
    
    Waits up to `timeout` seconds for verification to complete
    """
    start_time = datetime.now()
    
    while (datetime.now() - start_time).seconds < timeout:
        result = verifier.check_verification(verification_id)
        
        if result.get('status') == 'verified':
            return VerificationResponse(
                success=True,
                message="Verification successful",
                verification_id=verification_id,
                status="verified"
            )
        elif result.get('status') == 'failed':
            return VerificationResponse(
                success=False,
                message="Verification failed",
                verification_id=verification_id,
                status="failed"
            )
        
        await asyncio.sleep(2)  # Check every 2 seconds
    
    return VerificationResponse(
        success=False,
        message="Verification still pending",
        verification_id=verification_id,
        status="pending"
    )


@app.get("/api/v1/stats")
async def get_statistics():
    """
    Get verification statistics
    """
    try:
        cursor = verifier.db.conn.cursor()
        
        # Total verifications
        cursor.execute("SELECT COUNT(*) as total FROM verifications")
        total = cursor.fetchone()['total']
        
        # Successful verifications
        cursor.execute("SELECT COUNT(*) as verified FROM verifications WHERE status = 'verified'")
        verified = cursor.fetchone()['verified']
        
        # Verifications by method
        cursor.execute("""
            SELECT method, COUNT(*) as count 
            FROM verifications 
            WHERE method IS NOT NULL 
            GROUP BY method
        """)
        by_method = {row['method']: row['count'] for row in cursor.fetchall()}
        
        # Recent verifications
        cursor.execute("""
            SELECT username, method, verified_at 
            FROM verifications 
            WHERE status = 'verified' 
            ORDER BY verified_at DESC 
            LIMIT 10
        """)
        recent = [dict(row) for row in cursor.fetchall()]
        
        return {
            "total_verifications": total,
            "successful_verifications": verified,
            "success_rate": (verified / total * 100) if total > 0 else 0,
            "by_method": by_method,
            "recent_verifications": recent
        }
    
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def monitor_verification(verification_id: str, callback_url: str):
    """
    Background task to monitor verification and send webhook on completion
    """
    import httpx
    
    max_attempts = 60  # Check for 10 minutes
    attempt = 0
    
    while attempt < max_attempts:
        result = verifier.check_verification(verification_id)
        
        if result.get('status') in ['verified', 'failed']:
            # Send webhook
            async with httpx.AsyncClient() as client:
                try:
                    await client.post(callback_url, json={
                        "verification_id": verification_id,
                        "status": result.get('status'),
                        "message": result.get('message'),
                        "timestamp": datetime.now().isoformat()
                    })
                except Exception as e:
                    logger.error(f"Error sending webhook: {e}")
            break
        
        await asyncio.sleep(10)  # Check every 10 seconds
        attempt += 1


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "timestamp": datetime.now().isoformat()
        }
    )


if __name__ == "__main__":
    # Run the API server
    uvicorn.run(
        "verification_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )