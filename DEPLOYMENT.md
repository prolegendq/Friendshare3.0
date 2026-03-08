# FriendShare Deployment Guide (Without Docker)

This guide covers multiple deployment options for FriendShare without using Docker.

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Local Development](#local-development)
3. [Linux Production Deployment](#linux-production-deployment)
4. [Windows Production Deployment](#windows-production-deployment)
5. [Cloud Platform Deployment](#cloud-platform-deployment)
6. [Configuration](#configuration)
7. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Prerequisites
- Python 3.11 or higher
- pip (Python package manager)

### Steps

```bash
# 1. Install dependencies
python -m pip install -r requirements.txt

# 2. Copy environment file
cp .env.example .env

# 3. Edit .env with your settings
# (See Configuration section below)

# 4. Run the application
python app.py
```

Access at: http://localhost:5000

---

## Local Development

### Option 1: Direct Run

```bash
# Install dependencies
pip install -r requirements.txt

# Run Flask development server
python app.py
```

### Option 2: Using Run Script (Linux/Mac)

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

### Option 3: Using Run Script (Windows)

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

---

## Linux Production Deployment

### Step 1: Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install -y python3.11 python3.11-venv python3-pip nginx

# Install gunicorn
pip3 install gunicorn
```

### Step 2: Set Up Application

```bash
# Create application directory
sudo mkdir -p /var/www/friendshare
sudo chown $USER:$USER /var/www/friendshare

# Copy application files
cd /var/www/friendshare
# Copy your application files here

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Set up environment file
cp .env.example .env
nano .env  # Edit with your settings
```

### Step 3: Create Upload Directory

```bash
mkdir -p /var/www/friendshare/static/uploads
chmod 755 /var/www/friendshare/static/uploads
```

### Step 4: Set Up Systemd Service

```bash
# Copy service file
sudo cp friendshare.service /etc/systemd/system/friendshare.service

# Edit service file if needed (change user, paths)
sudo nano /etc/systemd/system/friendshare.service

# Reload systemd
sudo systemctl daemon-reload

# Enable service (start on boot)
sudo systemctl enable friendshare

# Start service
sudo systemctl start friendshare

# Check status
sudo systemctl status friendshare
```

### Step 5: Configure Nginx (Optional but Recommended)

```bash
# Copy nginx configuration
sudo cp nginx.conf /etc/nginx/sites-available/friendshare

# Edit with your domain
sudo nano /etc/nginx/sites-available/friendshare

# Enable site
sudo ln -s /etc/nginx/sites-available/friendshare /etc/nginx/sites-enabled/friendshare

# Test configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx
```

### Step 6: Set Up SSL (Recommended)

```bash
# Install certbot
sudo apt install -y certbot python3-certbot-nginx

# Obtain SSL certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# Auto-renewal is set up automatically
```

### Step 7: Configure Firewall

```bash
# Allow HTTP and HTTPS
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

---

## Windows Production Deployment

### Step 1: Install Python

1. Download Python 3.11+ from https://www.python.org/downloads/
2. Run installer and check "Add Python to PATH"

### Step 2: Set Up Application

```cmd
REM Open Command Prompt or PowerShell

REM Navigate to application directory
cd C:\friendshare

REM Create virtual environment
python -m venv venv

REM Activate virtual environment
venv\Scripts\activate

REM Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

REM Copy environment file
copy .env.example .env

REM Edit .env with your settings
notepad .env
```

### Step 3: Run with Waitress (Windows-compatible WSGI server)

```cmd
REM Install waitress
pip install waitress

REM Run the application
python -m waitress --listen=0.0.0.0:5000 --threads=4 app:app
```

### Step 4: Set Up as Windows Service (Optional)

1. Install NSSM (Non-Sucking Service Manager):
   - Download from https://nssm.cc/download
   - Extract to a folder

2. Create Windows service:
```cmd
nssm install FriendShare "C:\friendshare\venv\Scripts\python.exe" "-m waitress --listen=0.0.0.0:5000 --threads=4 app:app"
nssm set FriendShare AppDirectory "C:\friendshare"
nssm set FriendShare AppStdout "C:\friendshare\friendshare.log"
nssm set FriendShare AppStderr "C:\friendshare\friendshare.error.log"
nssm start FriendShare
```

### Step 5: Configure IIS as Reverse Proxy (Optional)

1. Install URL Rewrite and Application Request Routing (ARR) modules
2. Create a new site in IIS
3. Configure URL Rewrite to proxy to localhost:5000

---

## Cloud Platform Deployment

### Heroku

```bash
# Install Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Create app
heroku create friendshare-your-name

# Set environment variables
heroku config:set FLASK_SECRET_KEY=$(openssl rand -hex 32)
heroku config:set FLASK_ENV=production
heroku config:set MAIL_USERNAME=your-email@gmail.com
heroku config:set MAIL_PASSWORD=your-app-password

# Deploy
git add .
git commit -m "Deploy FriendShare"
git push heroku main

# Open app
heroku open
```

### Railway

1. Connect GitHub repository to Railway
2. Set environment variables in Railway dashboard
3. Deploy automatically on push

### Render

1. Create new Web Service on Render
2. Connect GitHub repository
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `gunicorn --workers 4 --threads 2 app:app`
5. Set environment variables
6. Deploy

### DigitalOcean App Platform

1. Create new App
2. Connect GitHub repository
3. Configure as Python application
4. Set start command: `gunicorn --workers 4 --threads 2 app:app`
5. Add environment variables
6. Deploy

---

## Configuration

### Environment Variables (.env)

```bash
# Flask Configuration
FLASK_SECRET_KEY=your-secret-key-change-this-in-production
FLASK_ENV=production

# Server Configuration
HOST=0.0.0.0
PORT=5000

# Email Configuration (Gmail SMTP)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_DEFAULT_SENDER=FriendShare <your-email@gmail.com>
```

### Gmail App Password Setup

1. Go to https://myaccount.google.com/
2. Enable 2-Factor Authentication
3. Visit https://myaccount.google.com/apppasswords
4. Create a new app password for "Mail"
5. Use this password in `MAIL_PASSWORD`

### Production Checklist

- [ ] Change `FLASK_SECRET_KEY` to a random 32-character string
- [ ] Set `FLASK_ENV=production`
- [ ] Configure email settings
- [ ] Set up HTTPS/SSL
- [ ] Configure firewall
- [ ] Set up log rotation
- [ ] Configure backup for database
- [ ] Set up monitoring/alerting

---

## Troubleshooting

### Application Won't Start

```bash
# Check Python version
python --version  # Should be 3.11+

# Check dependencies
pip install -r requirements.txt

# Check logs
tail -f friendshare.error.log
```

### Port Already in Use

```bash
# Find process using port 5000
lsof -i :5000  # Linux/Mac
netstat -ano | findstr :5000  # Windows

# Kill the process
kill -9 <PID>  # Linux/Mac
taskkill /PID <PID> /F  # Windows

# Or change port
export PORT=8080
```

### Permission Denied

```bash
# Fix ownership (Linux)
sudo chown -R www-data:www-data /var/www/friendshare

# Fix permissions
sudo chmod -R 755 /var/www/friendshare
```

### Database Issues

```bash
# Reset database (WARNING: deletes all data)
rm friendshare.db
# Restart application to recreate database
```

### File Upload Issues

```bash
# Check upload directory permissions
ls -la static/uploads

# Fix permissions
chmod 755 static/uploads
```

### Memory Issues

```bash
# Reduce number of workers
export WORKERS=2

# Check memory usage
htop  # Linux/Mac
Task Manager  # Windows
```

---

## Monitoring and Maintenance

### Log Rotation (Linux)

Create `/etc/logrotate.d/friendshare`:

```
/var/log/friendshare/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    postrotate
        systemctl reload friendshare
    endscript
}
```

### Database Backup

```bash
#!/bin/bash
# backup.sh
DATE=$(date +%Y%m%d_%H%M%S)
cp /var/www/friendshare/friendshare.db /var/backups/friendshare_$DATE.db

# Keep only last 7 backups
find /var/backups -name "friendshare_*.db" -mtime +7 -delete
```

Add to crontab:
```bash
0 2 * * * /var/www/friendshare/backup.sh
```

### Health Check

```bash
# Check if application is responding
curl -f http://localhost:5000/ || echo "Application is down!"

# Check systemd service
systemctl status friendshare

# Check logs
journalctl -u friendshare -n 50
```

---

## Support

For issues or questions:
- Check logs: `friendshare.error.log`
- Review configuration: `.env`
- Verify dependencies: `pip list`
- Check system resources: memory, disk space, CPU
