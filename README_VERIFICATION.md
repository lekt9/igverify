# Instagram Account Verification System

A robust, multi-method verification system for Instagram account ownership using unofficial APIs and FastAPI.

## Problem Solved

Instagram deprecated their OAuth API, eliminating the traditional method for third-party applications to verify account ownership. This system provides alternative verification methods that work without official API access.

## Features

- **Multiple Verification Methods**:
  - Bio verification (add token to bio)
  - DM verification (respond with code)
  - Comment verification (comment with code)
  - Screenshot verification (upload proof)

- **FastAPI REST API** with comprehensive endpoints
- **Rate limiting** to prevent abuse
- **Session-based authentication** (no password storage)
- **Persistent verification records** in SQLite
- **Webhook support** for async notifications
- **Batch verification** for multiple accounts

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements_verification.txt
```

### 2. Setup Instagram Session

First, login to Instagram in Firefox, then run:

```bash
python cookies.py
```

This creates a `session.json` file with your Instagram session.

### 3. Run the API Server

```bash
python verification_api.py
```

The API will be available at `http://localhost:8000`

### 4. Test Verification

```bash
# Start bio verification
curl -X POST "http://localhost:8000/api/v1/verify/start" \
  -H "Content-Type: application/json" \
  -d '{"username": "target_username", "method": "bio"}'

# Check verification status
curl -X POST "http://localhost:8000/api/v1/verify/check" \
  -H "Content-Type: application/json" \
  -d '{"verification_id": "YOUR_VERIFICATION_ID"}'
```

## API Endpoints

### Core Endpoints

- `POST /api/v1/verify/start` - Start verification process
- `POST /api/v1/verify/check` - Check verification status
- `GET /api/v1/account/{username}/status` - Get account verification status
- `POST /api/v1/verify/screenshot` - Submit screenshot for verification
- `POST /api/v1/verify/batch` - Batch verification for multiple accounts
- `GET /api/v1/verify/poll/{verification_id}` - Long polling for status

### Utility Endpoints

- `GET /` - API information
- `GET /health` - Health check
- `GET /api/v1/stats` - Verification statistics

## Verification Methods

### 1. Bio Verification (Recommended)

**How it works:**
1. API generates a unique 6-character token
2. User adds token to their Instagram bio
3. System verifies token presence
4. User removes token after verification

**Example:**
```python
# Request
{
  "username": "john_doe",
  "method": "bio"
}

# Response
{
  "success": true,
  "verification_id": "abc123",
  "token": "XY9K2L",
  "message": "Please add this token to your Instagram bio: XY9K2L"
}
```

### 2. DM Verification

**How it works:**
1. System sends verification code via DM
2. User replies with the code
3. System validates the response

**Note:** Requires the verification account to have DM permissions with the target account.

### 3. Screenshot Verification

**How it works:**
1. User uploads screenshot showing account ownership
2. System processes image (OCR or manual review)
3. Verification confirmed

### 4. Comment Verification

**How it works:**
1. User comments on designated post with code
2. System detects and validates comment
3. Comment automatically deleted after verification

## CLI Usage

The system also includes a CLI interface:

```bash
# Start verification
python instagram_verifier.py start -u username -m bio

# Check status
python instagram_verifier.py check -v verification_id

# Check if account is verified
python instagram_verifier.py status -u username
```

## Security Features

- **Rate Limiting**: Prevents abuse with configurable limits
- **Token Expiration**: All tokens expire after 5-10 minutes
- **Session Security**: No password storage, uses browser sessions
- **Audit Logging**: All verification attempts are logged
- **One-time Tokens**: Each token can only be used once

## Architecture

```
┌─────────────────────────────┐
│      FastAPI Server         │
├─────────────────────────────┤
│   Verification Manager      │
├─────────────────────────────┤
│  Instagram Client (instagrapi)│
├─────────────────────────────┤
│    SQLite Database          │
└─────────────────────────────┘
```

## Database Schema

The system uses SQLite with two main tables:

- `verifications`: Stores all verification attempts
- `verified_accounts`: Stores successfully verified accounts

## Configuration

Environment variables:
- `INSTAGRAM_SESSION_FILE`: Path to session file (default: `session.json`)

## Webhook Support

The API supports webhooks for async notifications:

```json
{
  "username": "john_doe",
  "method": "bio",
  "callback_url": "https://your-app.com/webhook"
}
```

When verification completes, the API will POST to your webhook:

```json
{
  "verification_id": "abc123",
  "status": "verified",
  "message": "Verification successful",
  "timestamp": "2025-01-10T12:00:00Z"
}
```

## Rate Limits

Default limits:
- 5 verification attempts per hour per IP
- 100 API calls per hour per IP
- 10 screenshot uploads per hour per IP

## Error Handling

All errors return consistent JSON responses:

```json
{
  "success": false,
  "error": "Error message",
  "timestamp": "2025-01-10T12:00:00Z"
}
```

## Production Considerations

1. **Use HTTPS** in production
2. **Configure CORS** appropriately
3. **Use Redis** instead of in-memory cache
4. **Implement proper OCR** for screenshot verification
5. **Add monitoring** and alerting
6. **Scale horizontally** with multiple workers
7. **Use environment variables** for sensitive data

## Limitations

- Requires active Instagram session
- Subject to Instagram's rate limits
- Unofficial API may break with Instagram updates
- DM method requires mutual following or open DMs

## Legal Disclaimer

This system uses unofficial Instagram APIs. Use at your own risk. The authors are not responsible for any account restrictions or bans resulting from usage of this system. Always comply with Instagram's Terms of Service.

## Future Enhancements

- [ ] Add Redis for distributed caching
- [ ] Implement ML-based screenshot verification
- [ ] Add support for video verification
- [ ] Create admin dashboard
- [ ] Add GraphQL API
- [ ] Implement 2FA for API access
- [ ] Add Docker support
- [ ] Create SDK for various languages

## Support

For issues, questions, or contributions, please create an issue in the repository.