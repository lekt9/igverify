# Instagram API Research - Current State (2025)

## Official Instagram APIs

### 1. Instagram Basic Display API (Deprecated)
- **Status**: Deprecated as of December 4, 2024
- **Replacement**: None for basic display functionality
- Previously allowed read access to profile, photos, videos

### 2. Instagram Graph API (Active)
- **Access**: Business and Creator accounts only
- **Requirements**: 
  - Facebook Business Manager
  - Instagram Professional account
  - App review process
- **Capabilities**:
  - Read/manage comments
  - Read/manage media
  - Get insights
  - Manage messages (with additional permissions)

### 3. Instagram Messaging API
- **Requirements**:
  - Business verification
  - Advanced Access approval
- **Capabilities**:
  - Send/receive messages
  - Automated responses
  - Message templates

## Unofficial Methods & Libraries

### 1. Instagrapi (Used in this repo)
**Version**: 1.16.30 (per requirements.txt)

**Key Features**:
- Full private API implementation
- Session management
- Authentication methods:
  - Username/password
  - Session cookies
  - 2FA support
- Account actions:
  - Get user info
  - Follow/unfollow
  - Like/comment
  - Story viewing
  - DM functionality

**Verification Relevant Methods**:
```python
from instagrapi import Client

cl = Client()
# Login methods
cl.login(username, password)
cl.load_settings_from_file("session.json")

# User verification
user = cl.user_info_by_username(username)
user_id = cl.user_id_from_username(username)

# DM capabilities
cl.direct_send_message(text, user_ids=[user_id])
threads = cl.direct_threads()
messages = cl.direct_messages(thread_id)
```

### 2. Instaloader (Used in this repo)
**Version**: 4.10 (per requirements.txt)

**Key Features**:
- Session management via browser cookies
- Profile data extraction
- Media downloading
- Story access

**Authentication**:
- Firefox cookie import (cookies.py in repo)
- Session file storage
- No password required

### 3. Browser Automation Methods

**Selenium/Playwright**:
- Full browser automation
- Can handle any Instagram flow
- High detection risk
- Resource intensive

**Puppeteer**:
- Headless Chrome automation
- JavaScript execution
- Screenshot capabilities

## Current Authentication Methods in Repo

### Cookie-Based Session (cookies.py)
```python
# Extracts cookies from Firefox
# Creates session file for instaloader
# No password exposure
```

**Advantages**:
- No password sharing
- Uses existing browser session
- Lower detection risk

**Limitations**:
- Requires Firefox
- Manual browser login needed
- Session expiration

## API Rate Limits & Detection

### Official API Limits
- 200 requests/hour for most endpoints
- 25 requests/hour for insights
- Variable based on app tier

### Unofficial API Risks
- **Detection Methods**:
  - Request patterns
  - User-agent strings
  - Device fingerprinting
  - Behavioral analysis
  
- **Mitigation Strategies**:
  - Random delays
  - Proxy rotation
  - Session rotation
  - Human-like behavior patterns

## Verification-Specific Capabilities

### What We Can Do (Unofficially)

1. **Account Information Retrieval**
   - Verify username exists
   - Get account ID
   - Check account type (personal/business)
   - Get follower/following counts

2. **Direct Messaging**
   - Send verification codes
   - Read incoming messages
   - Create group threads
   - Send media

3. **Content Interaction**
   - Read comments on posts
   - Check bio content
   - Access story content
   - Monitor activity

4. **Session Management**
   - Create persistent sessions
   - Multi-account support
   - Session validation

### What We Cannot Do (Easily)

1. **OAuth Flow** - No longer available
2. **Webhooks** - Limited to approved apps
3. **Real-time Updates** - Requires polling
4. **Bulk Operations** - High ban risk

## Recommended Approach for Verification

### Hybrid Solution Using Existing Tools

1. **Primary Flow - Bio Verification**:
   ```python
   # Using instagrapi
   from instagrapi import Client
   import secrets
   import time
   
   def generate_verification_token():
       return secrets.token_urlsafe(8)
   
   def verify_bio_contains_token(username, token):
       cl = Client()
       cl.load_settings_from_file("session.json")
       user = cl.user_info_by_username(username)
       return token in user.biography
   ```

2. **Alternative - DM Verification**:
   ```python
   def send_verification_dm(username, code):
       cl = Client()
       cl.load_settings_from_file("session.json")
       user_id = cl.user_id_from_username(username)
       message = f"Your verification code is: {code}"
       cl.direct_send_message(message, user_ids=[user_id])
   
   def check_dm_response(thread_id, expected_code):
       messages = cl.direct_messages(thread_id, amount=10)
       for msg in messages:
           if expected_code in msg.text:
               return True
       return False
   ```

3. **Fallback - Screenshot Verification**:
   - User provides screenshot
   - OCR processing (using Tesseract)
   - Manual review queue

## Security Considerations

1. **Session Security**:
   - Encrypt stored sessions
   - Rotate sessions regularly
   - Use separate accounts for verification

2. **Rate Limiting**:
   - Implement exponential backoff
   - Track API calls per account
   - Use multiple accounts for load distribution

3. **Detection Avoidance**:
   - Randomize request timing
   - Vary user agents
   - Implement human-like delays

## Implementation Priority

1. **Phase 1**: Bio verification with instagrapi
2. **Phase 2**: DM automation for verification codes
3. **Phase 3**: Screenshot OCR processing
4. **Phase 4**: Multi-method failover system

## Tools & Libraries Needed

- **instagrapi**: Main Instagram interaction
- **Pillow/OpenCV**: Image processing
- **Tesseract**: OCR for screenshots
- **Redis**: Session caching
- **Celery**: Async task processing
- **cryptography**: Token generation/validation