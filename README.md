# Instagram Account Verification System

A comprehensive solution for verifying Instagram account ownership without using Instagram's deprecated OAuth API. This system provides multiple verification methods with automatic polling and a full-stack implementation.

## 🚀 Features

- **Multiple Verification Methods**: Bio verification, DM codes, comment verification, and screenshot upload
- **Auto-Polling System**: Automatically checks for verification completion every 10 seconds for 30 minutes
- **Full-Stack Implementation**: FastAPI backend, React frontend, and user management system
- **Rate Limiting**: Prevents abuse with intelligent request limiting
- **Session Management**: Secure user authentication with JWT tokens
- **Real-Time Updates**: Live verification status updates without manual refreshing

## 🎯 Use Cases

Perfect for applications that need to:
- Verify user ownership of Instagram accounts
- Link Instagram accounts to user profiles
- Prevent account impersonation and fraud
- Replace deprecated Instagram OAuth flows
- Build trust systems based on verified social presence

## 🛠 Installation

### Prerequisites
- Python 3.8+
- Node.js 16+
- Instagram session cookies (for scraping)

### Backend Setup
```bash
# Clone the repository
git clone https://github.com/lekt9/igverify.git
cd igverify

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install Python dependencies
pip install -r requirements_verification.txt

# Start verification API (port 8000)
python verification_api.py

# Start app backend (port 8003)
cd app_verification
python app_backend.py
```

### Frontend Setup
```bash
# Install and start React frontend
cd app_verification/frontend
npm install
npm run dev  # Runs on http://localhost:5173 (or next available port)
```

## 🚀 Quick Start

After installation, you'll have 3 servers running:
- **Verification API**: http://localhost:8000 (Instagram verification backend)
- **App Backend**: http://localhost:8003 (User management API)  
- **Frontend**: http://localhost:5173 (React web interface)

### Testing the Full System
1. **Open frontend**: Navigate to http://localhost:5173
2. **Create account**: Sign up with email/password
3. **Link Instagram**: Click "Link Account" and enter your Instagram username
4. **Get verification token**: System generates a unique code (e.g., "ABC123")
5. **Add to Instagram bio**: Temporarily add the token to your Instagram bio
6. **Auto-verification**: System automatically detects the token within 10 seconds
7. **Success**: Account is verified and token can be removed from bio

### Manual Testing via API
```bash
# Start verification
curl -X POST http://localhost:8000/api/v1/verify/start \
  -H "Content-Type: application/json" \
  -d '{"username": "your_instagram_username", "method": "bio"}'

# Check status (replace with actual verification_id)
curl -X POST http://localhost:8000/api/v1/verify/check \
  -H "Content-Type: application/json" \
  -d '{"verification_id": "abc123def456"}'
```

## 🔧 Configuration

### Instagram Session Setup (Required)
1. **Log into Instagram** in your browser (Chrome/Firefox)
2. **Open Developer Tools** → Network tab
3. **Make any Instagram request** (refresh page)
4. **Find API request** and copy cookies from headers
5. **Create session.json** with your cookies:
```json
{
  "cookies": {
    "csrftoken": "your-csrf-token",
    "sessionid": "your-session-id",
    "ds_user_id": "your-user-id"
  },
  "user_id": "your-user-id",
  "username": "your-username"
}
```

### Environment Variables (Optional)
```bash
INSTAGRAM_SESSION_FILE=session.json  # Path to session file
JWT_SECRET_KEY=your-secret-key       # JWT token secret
```

## 📖 API Documentation

### Start Verification
```bash
POST /api/v1/verify/start
{
  "username": "instagram_username",
  "method": "bio"  # bio, dm, comment, screenshot, auto
}
```

### Check Verification Status
```bash
POST /api/v1/verify/check
{
  "verification_id": "unique-verification-id"
}
```

### User Management
```bash
POST /api/register  # Create account
POST /api/login     # Login
POST /api/instagram/link  # Link Instagram account
```

## 🔄 How It Works

1. **User initiates verification** → System generates unique token
2. **User adds token to Instagram bio** → Token becomes publicly visible
3. **Auto-polling system activates** → Checks Instagram every 10 seconds
4. **Token detected** → Account automatically verified
5. **30-minute timeout** → Prevents indefinite polling

## 🎨 Frontend Features

- **Modern React UI** with Vite for fast development
- **Real-time verification status** with loading states
- **User dashboard** showing all linked accounts
- **Mobile-responsive design** works on all devices
- **Error handling** with clear user feedback

## 🛡 Security Features

- **Rate limiting** prevents API abuse
- **JWT authentication** for secure user sessions
- **Token expiration** limits verification windows
- **Input validation** prevents malicious requests
- **CORS protection** controls access origins

## 📁 Project Structure

```
├── instagram_verifier.py      # Core verification logic
├── verification_api.py        # FastAPI verification service
├── app_verification/
│   ├── app_backend.py         # User management backend
│   └── frontend/              # React frontend application
├── requirements_verification.txt
└── session.json              # Instagram session data
```

## 🔍 Verification Methods

### 1. Bio Verification (Recommended)
- User temporarily adds token to Instagram bio
- System automatically detects token presence
- Clean, reliable, works for all account types

### 2. DM Verification
- System sends verification code via DM
- User replies with the code
- Requires Instagram messaging permissions

### 3. Comment Verification
- User comments verification code on specific post
- System monitors post comments
- Good for public engagement verification

### 4. Screenshot Verification
- User uploads screenshot showing verification
- Manual or automated image processing
- Fallback method when API access fails

## 🚨 Important Notes

- **Instagram Terms of Service**: Use responsibly and within Instagram's guidelines
- **Rate Limits**: Built-in protection against excessive API calls
- **Session Management**: Keep Instagram sessions fresh and secure
- **Privacy**: Never log or store sensitive user data

## 🐛 Troubleshooting

### Common Issues

#### 1. "login_required" errors
- **Problem**: Instagram session expired or invalid
- **Solution**: Update your `session.json` with fresh cookies from browser
- **Steps**: Open Instagram → Dev Tools → Network → Copy fresh cookies

#### 2. Auto-polling not working  
- **Problem**: Background verification task not running
- **Solution**: Check verification API logs for errors
- **Debug**: Look for "Auto-polling task started" message in logs

#### 3. Frontend not loading
- **Problem**: React development server not running
- **Solution**: Ensure all 3 servers are running:
  ```bash
  # Terminal 1: Verification API
  python verification_api.py
  
  # Terminal 2: App Backend  
  cd app_verification && python app_backend.py
  
  # Terminal 3: Frontend
  cd app_verification/frontend && npm run dev
  ```

#### 4. Token not detected
- **Problem**: Instagram scraping not working
- **Solution**: Verify Instagram endpoint is accessible
- **Test**: Run `python test_session.py` to check Instagram connectivity

#### 5. CORS errors in browser
- **Problem**: Frontend can't connect to backend
- **Solution**: Check that backends are running on correct ports (8000, 8003)

#### 6. Database errors
- **Problem**: SQLite database locked or corrupted
- **Solution**: Delete `*.db` files and restart servers (will recreate)

### Debug Mode
```bash
# Run with verbose logging
python verification_api.py --log-level=DEBUG
```

## 🤝 Contributing

Contributions welcome! Please read our contributing guidelines and submit pull requests for any improvements.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This tool is for educational and legitimate verification purposes only. Users are responsible for complying with Instagram's Terms of Service and applicable laws. The authors are not responsible for any misuse of this software.

---

**Built with ❤️ for the developer community**