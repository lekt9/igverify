# App-to-Instagram Account Verification System

Complete solution for verifying that app users own the Instagram accounts they claim.

## Overview

This system allows mobile/web apps to verify that their users actually own the Instagram accounts they're trying to link. It prevents impersonation and ensures authentic social connections.

## Architecture

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   Mobile App     │────▶│   App Backend    │────▶│  Instagram       │
│  (React Native)  │     │   (FastAPI)      │     │  Verification    │
└──────────────────┘     └──────────────────┘     │     Service      │
                                                   └──────────────────┘
                                                            │
                                                            ▼
                                                   ┌──────────────────┐
                                                   │    Instagram     │
                                                   │   (via instagrapi)│
                                                   └──────────────────┘
```

## Components

### 1. App Backend (`app_backend.py`)
- User authentication (signup/login with JWT)
- Instagram account linking management
- Verification status tracking
- Trust score system
- Statistics and analytics

### 2. Mobile App (`mobile_app_example.tsx`)
- React Native implementation
- User authentication UI
- Instagram verification flow
- Real-time status checking
- Multiple verification methods

### 3. Instagram Verification Service
- Uses the verification system from parent directory
- Multiple verification methods (bio, DM, comment)
- Handles actual Instagram API calls

## Setup

### 1. Start Instagram Verification Service

```bash
# In main directory
python verification_api.py
# Runs on http://localhost:8000
```

### 2. Start App Backend

```bash
cd app_verification
pip install fastapi uvicorn jwt
python app_backend.py
# Runs on http://localhost:8001
```

### 3. Test the Flow

```bash
# 1. Create app user
curl -X POST http://localhost:8001/api/signup \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "email": "test@example.com", "password": "password123"}'

# 2. Start Instagram verification
curl -X POST http://localhost:8001/api/instagram/link \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"instagram_username": "target_instagram", "verification_method": "bio"}'

# 3. Check verification status
curl http://localhost:8001/api/instagram/verify/VERIFICATION_ID \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## User Flow

### From User's Perspective:

1. **Sign up/Login to App**
   - Create account with username/email/password
   - Receive JWT token for authentication

2. **Link Instagram Account**
   - Enter Instagram username
   - Choose verification method

3. **Complete Verification**
   - **Bio Method**: Copy token, add to Instagram bio
   - **DM Method**: Reply to DM with verification code
   - **Comment Method**: Comment on verification post

4. **Verification Confirmed**
   - App automatically detects verification
   - Instagram account linked to app profile
   - Verified badge displayed

## API Endpoints

### Authentication
- `POST /api/signup` - Create new app user
- `POST /api/login` - Login to app

### Profile
- `GET /api/me` - Get current user with Instagram links

### Instagram Verification
- `POST /api/instagram/link` - Start linking Instagram account
- `GET /api/instagram/verify/{verification_id}` - Check verification status
- `DELETE /api/instagram/unlink/{username}` - Unlink Instagram account
- `POST /api/instagram/reverify` - Re-verify an account
- `GET /api/instagram/verified-users` - Get all verified users

### Statistics
- `GET /api/stats` - App and verification statistics

## Security Features

### App Level
- JWT authentication with expiration
- Password hashing (SHA256)
- Rate limiting per user
- Secure token generation

### Verification Level
- Time-limited verification tokens (5-10 minutes)
- One-time use tokens
- Trust score system
- Audit logging

### Database Schema
```sql
-- App users
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    email TEXT UNIQUE,
    password_hash TEXT,
    created_at TIMESTAMP
);

-- Instagram links
CREATE TABLE instagram_links (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    instagram_username TEXT,
    verification_id TEXT,
    verification_status TEXT,
    verified_at TIMESTAMP,
    trust_score INTEGER
);

-- Verification attempts
CREATE TABLE verification_attempts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    instagram_username TEXT,
    verification_id TEXT,
    method TEXT,
    status TEXT,
    attempted_at TIMESTAMP
);
```

## Mobile App Features

### Screens
1. **Login/Signup Screen**
   - User authentication
   - Account creation

2. **Profile Screen**
   - View linked Instagram accounts
   - See verification status
   - Trust scores

3. **Verification Flow**
   - Method selection (bio/DM/comment)
   - Token display and copy
   - Real-time status updates
   - Deep link to Instagram

### Key Features
- Automatic token copying to clipboard
- Real-time verification polling
- Instagram deep linking
- Persistent authentication
- Error handling and retries

## Use Cases

### Social Dating App
```javascript
// Show verified Instagram badge on profiles
if (user.verified_instagram) {
  showVerifiedBadge(user.verified_instagram);
  enableDirectMessaging();
  showAuthenticPhotos();
}
```

### Creator Platform
```javascript
// Unlock features for verified creators
if (user.instagram_accounts.some(acc => acc.trust_score > 80)) {
  enableMonetization();
  allowBrandPartnerships();
  showAnalytics();
}
```

### Event App
```javascript
// Verify attendee identity
const verified = await checkInstagramVerification(attendee.instagram);
if (verified) {
  generateQRTicket();
  sendEventUpdates();
}
```

## Benefits

### For App Developers
- ✅ Prevent fake accounts
- ✅ Build trust in community
- ✅ Enable social features safely
- ✅ Reduce moderation burden
- ✅ Better user quality

### For Users
- ✅ Prove authenticity
- ✅ Build trusted connections
- ✅ Access premium features
- ✅ Safer interactions
- ✅ Quick verification process

## Production Considerations

### Scaling
- Use Redis for caching instead of in-memory
- Deploy with Docker/Kubernetes
- Use PostgreSQL instead of SQLite
- Implement rate limiting with Redis
- Add CDN for static assets

### Security
- Use environment variables for secrets
- Implement HTTPS everywhere
- Add request signing between services
- Implement IP-based rate limiting
- Add 2FA for sensitive operations

### Monitoring
- Track verification success rates
- Monitor API response times
- Alert on suspicious patterns
- Log all verification attempts
- Track user engagement metrics

## Example Implementation

### Dating App Integration
```python
# Check if match has verified Instagram
async def can_message(user1_id: int, user2_id: int) -> bool:
    user1 = await get_user(user1_id)
    user2 = await get_user(user2_id)
    
    # Both users must have verified Instagram
    return (
        user1.verified_instagram is not None and
        user2.verified_instagram is not None
    )

# Show verification in profile
async def get_profile(user_id: int) -> dict:
    user = await get_user(user_id)
    return {
        "username": user.username,
        "instagram": user.verified_instagram,
        "verified": user.verified_instagram is not None,
        "trust_level": calculate_trust_level(user)
    }
```

### Trust Score Calculation
```python
def calculate_trust_score(user) -> int:
    score = 0
    
    # Base score for verification
    if user.verified_instagram:
        score += 50
    
    # Account age bonus
    account_age = (datetime.now() - user.created_at).days
    score += min(account_age // 30, 20)  # Max 20 points
    
    # Multiple verifications bonus
    verified_count = len([
        acc for acc in user.instagram_accounts 
        if acc.verification_status == 'verified'
    ])
    score += min(verified_count * 10, 30)  # Max 30 points
    
    return min(score, 100)  # Cap at 100
```

## Troubleshooting

### Common Issues

1. **Verification Timeout**
   - Increase polling duration
   - Check Instagram API rate limits
   - Verify session is valid

2. **Token Not Found in Bio**
   - Ensure exact token match
   - Check for Unicode issues
   - Account might be private

3. **DM Not Received**
   - Check if accounts follow each other
   - Verify DM permissions
   - Check spam folder

## Future Enhancements

- [ ] Add TikTok verification
- [ ] Implement Twitter/X verification  
- [ ] Add LinkedIn verification
- [ ] Create admin dashboard
- [ ] Add webhook notifications
- [ ] Implement account recovery
- [ ] Add biometric verification
- [ ] Create SDK for easier integration

## License

This is a proof of concept for educational purposes. Use at your own risk.