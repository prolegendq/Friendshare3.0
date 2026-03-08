# FriendShare

A secure document sharing platform for study groups and friend circles with smart file conversion tools.

## Features

- 🔒 **Vault Circles** - Create encrypted vaults to share documents exclusively with trusted friends
- 📚 **BTW Study Rooms** - Specialized rooms with auto-organized subject folders (Physics, Chemistry, Maths, etc.)
- 🔄 **File Converter** - Convert between PDF, DOCX, TXT, Markdown, CSV, and image formats
- 📈 **Week Highlights** - See trending documents in your circles
- 👥 **Friend Network** - Add friends and collaborate securely
- 🔐 **OTP Authentication** - Secure email-based login

## Quick Start

### Local Development

1. **Install Python 3.11+**

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment (optional):**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

5. **Open your browser:**
   ```
   http://localhost:5000
   ```

## Deployment Options (Without Docker)

### Option 1: Quick Start Script (Recommended)

**Linux/Mac:**
```bash
# Setup (first time only)
./run.sh setup

# Start the application
./run.sh start

# Check status
./run.sh status

# Stop the application
./run.sh stop
```

**Windows:**
```cmd
REM Setup (first time only)
run.bat setup

REM Start the application
run.bat start

REM Check status
run.bat status

REM Stop the application
run.bat stop
```

### Option 2: Manual Production Deployment (Linux)

**Prerequisites:** Python 3.11+, pip

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables:**
   ```bash
   export FLASK_SECRET_KEY=$(openssl rand -hex 32)
   export FLASK_ENV=production
   export MAIL_USERNAME=your-email@gmail.com
   export MAIL_PASSWORD=your-app-password
   export PORT=5000
   ```

3. **Run with Gunicorn:**
   ```bash
   gunicorn --bind 0.0.0.0:$PORT --workers 4 --threads 2 app:app
   ```

4. **(Optional) Set up as systemd service:**
   ```bash
   sudo cp friendshare.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable friendshare
   sudo systemctl start friendshare
   ```

### Option 3: Windows Production

**Prerequisites:** Python 3.11+

1. **Install Waitress (already in requirements.txt):**
   ```cmd
   pip install -r requirements.txt
   ```

2. **Run with Waitress:**
   ```cmd
   python -m waitress --listen=0.0.0.0:5000 --threads=4 app:app
   ```

3. **(Optional) Set up as Windows Service using NSSM:**
   - Download NSSM from https://nssm.cc/download
   - Run: `nssm install FriendShare "C:\path\to\venv\Scripts\python.exe" "-m waitress --listen=0.0.0.0:5000 --threads=4 app:app"`

### Option 4: Cloud Platforms

**Heroku:**
```bash
heroku login
heroku create friendshare-your-name
heroku config:set FLASK_SECRET_KEY=$(openssl rand -hex 32)
heroku config:set FLASK_ENV=production
heroku config:set MAIL_USERNAME=your-email@gmail.com
heroku config:set MAIL_PASSWORD=your-app-password
git push heroku main
heroku open
```

**Railway / Render / Fly.io:**
- Connect your GitHub repository
- Set environment variables in platform dashboard
- Deploy automatically

For detailed deployment instructions, see [DEPLOYMENT.md](DEPLOYMENT.md)

---

## Deployment Options (Docker - Legacy)

> Note: Docker deployment is still supported but not required. See above for non-Docker options.

### Docker Compose

**Prerequisites:** Heroku CLI installed

1. **Login to Heroku:**
   ```bash
   heroku login
   ```

2. **Create a new app:**
   ```bash
   heroku create friendshare-your-name
   ```

3. **Set environment variables:**
   ```bash
   heroku config:set FLASK_SECRET_KEY=$(openssl rand -hex 32)
   heroku config:set FLASK_ENV=production
   heroku config:set MAIL_USERNAME=your-email@gmail.com
   heroku config:set MAIL_PASSWORD=your-app-password
   heroku config:set MAIL_DEFAULT_SENDER="FriendShare <your-email@gmail.com>"
   ```

4. **Deploy:**
   ```bash
   git add .
   git commit -m "Initial deployment"
   git push heroku main
   ```

5. **Open the app:**
   ```bash
   heroku open
   ```

### Option 4: Manual Production Deployment

**Using Gunicorn:**

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables:**
   ```bash
   export FLASK_SECRET_KEY=$(openssl rand -hex 32)
   export FLASK_ENV=production
   export MAIL_USERNAME=your-email@gmail.com
   export MAIL_PASSWORD=your-app-password
   export PORT=5000
   ```

3. **Run with Gunicorn:**
   ```bash
   cd files
   gunicorn --bind 0.0.0.0:$PORT --workers 4 --threads 2 app:app
   ```

### Option 5: Railway / Render / Fly.io

These platforms auto-detect Python applications:

1. **Connect your GitHub repository**

2. **Set environment variables in the platform dashboard:**
   - `FLASK_SECRET_KEY` - Random secret (use `openssl rand -hex 32`)
   - `FLASK_ENV` - `production`
   - `MAIL_USERNAME` - Your Gmail address
   - `MAIL_PASSWORD` - Gmail App Password
   - `MAIL_DEFAULT_SENDER` - FriendShare <your-email@gmail.com>

3. **Deploy automatically**

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FLASK_SECRET_KEY` | Secret key for sessions | `friendshare-secret-key-2024` |
| `FLASK_ENV` | Environment (`production` or `development`) | `production` |
| `HOST` | Host to bind to | `0.0.0.0` |
| `PORT` | Port to listen on | `5000` |
| `MAIL_SERVER` | SMTP server | `smtp.gmail.com` |
| `MAIL_PORT` | SMTP port | `587` |
| `MAIL_USE_TLS` | Use TLS for SMTP | `true` |
| `MAIL_USERNAME` | Gmail address for sending emails | - |
| `MAIL_PASSWORD` | Gmail App Password | - |
| `MAIL_DEFAULT_SENDER` | Sender name and email | `FriendShare <noreply@friendshare.app>` |

### Gmail App Password Setup

1. Go to [Google Account Settings](https://myaccount.google.com/)
2. Enable 2-Factor Authentication
3. Visit [App Passwords](https://myaccount.google.com/apppasswords)
4. Create a new app password for "Mail"
5. Use this password in `MAIL_PASSWORD`

## Project Structure

```
Friendshare-main/
├── files/
│   ├── app.py              # Main Flask application
│   ├── database.py         # SQLite database layer
│   ├── file_utils.py       # File handling utilities
│   ├── templates/          # HTML templates
│   │   ├── index.html
│   │   └── dashboard.html
│   └── static/
│       ├── css/
│       │   └── style.css
│       ├── js/
│       │   ├── app.js
│       │   ├── index.js
│       │   └── dashboard.js
│       ├── uploads/        # Uploaded files (created automatically)
│       └── LOGO.png
├── requirements.txt        # Python dependencies
├── Dockerfile             # Docker configuration
├── docker-compose.yml     # Docker Compose configuration
├── Procfile              # Heroku deployment
├── .env.example          # Environment variables template
└── .dockerignore         # Docker ignore patterns
```

## Demo Credentials

The app includes demo data for testing:

- **Demo User:** `demo@friendshare.app` (login via OTP)
- **Demo Circles:**
  - `CSSTD-X91` - CS Study Vault
  - `JEE24-BTW` - JEE Prep BTW Room
  - `DSGN-K44` - Design Resources

## Supported File Types

- **Documents:** PDF, DOCX, TXT, MD, CSV
- **Images:** PNG, JPG, JPEG, GIF, BMP, WEBP

## File Size Limits

- Documents: 50 MB
- Images: 10 MB

## Security Features

- OTP-based authentication (no passwords stored)
- Session-based authentication
- File type validation
- Circle-based access control
- Soft delete for files (per-user deletion)

## Technologies Used

- **Backend:** Flask (Python)
- **Database:** SQLite
- **Frontend:** Vanilla JavaScript, CSS3
- **File Processing:** Pillow, pypdf, pdfplumber, reportlab, python-docx
- **Production Server:** Gunicorn

## License

MIT License

## Support

For issues or questions, please open an issue on the repository.
