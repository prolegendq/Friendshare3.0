import os
import io
import json
import random
import string
import csv
import textwrap
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file

# Import database layer
from database import (
    init_db, get_user, create_user, get_user_friends, add_friend,
    get_user_circles, get_circle, get_circle_by_invite_code, create_circle,
    join_circle, is_circle_member, get_circle_members, get_circle_files,
    get_file, add_file, increment_file_read_count, get_week_highlights,
    get_btw_subjects, store_otp, get_otp, delete_otp,
    delete_file_db, leave_circle,
    create_locker, get_locker, get_lockers_for_circle, get_locker_files,
    update_locker, delete_locker,
    create_friend_request, get_pending_friend_requests, accept_friend_request,
    decline_friend_request, has_pending_request
)

# Import file utilities
from file_utils import (
    allowed_file, get_file_ext, validate_file, generate_stored_filename,
    ensure_upload_directory, get_file_path, format_file_size, get_mime_type,
    FILE_CATEGORIES, FILE_SIZE_LIMITS, delete_file
)

# PDF/Image libraries
from PIL import Image
import pypdf
import pdfplumber
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# Document library
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor

import markdown

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'friendshare-secret-key-2024')
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB

# Email configuration (using Gmail SMTP by default)
# Users can override these with environment variables
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'prolegendq7@gmail.com')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'jotfozouggifohbb')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER', 'FriendShare <prolegendq7@gmail.com>')

# Initialize database and create upload directories
init_db()
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def send_email(to_email, subject, body, html_body=None):
    """Send an email using SMTP."""
    if not app.config['MAIL_USERNAME'] or not app.config['MAIL_PASSWORD']:
        # Email not configured, log OTP for development
        return False, "Email not configured (dev mode)"
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = app.config['MAIL_DEFAULT_SENDER']
        msg['To'] = to_email
        
        # Attach plain text body
        msg.attach(MIMEText(body, 'plain'))
        
        # Attach HTML body if provided
        if html_body:
            msg.attach(MIMEText(html_body, 'html'))
        
        # Connect to SMTP server and send
        with smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT']) as server:
            if app.config['MAIL_USE_TLS']:
                server.starttls()
            server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
            server.sendmail(app.config['MAIL_DEFAULT_SENDER'], to_email, msg.as_string())
        
        return True, "Email sent successfully"
    except Exception as e:
        print(f"Email send error: {e}")
        return False, str(e)

# CORS support for local development
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

# ─── Auth Routes ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    if 'user_email' not in session:
        return redirect('/')
    return render_template('dashboard.html')

@app.route('/api/send-otp', methods=['POST'])
def send_otp():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    login_mode = data.get('mode', 'register')  # 'register' or 'login'
    
    if not email:
        return jsonify({'success': False, 'message': 'Email required'})

    # Check if user exists for login mode
    if login_mode == 'login':
        user = get_user(email)
        if not user:
            return jsonify({'success': False, 'message': 'Email not registered. Please register first.'})

    otp = ''.join(random.choices(string.digits, k=4))
    store_otp(email, otp)

    # Create email content
    subject = "FriendShare - Your Verification Code"

    # Plain text body
    body = f"""Hello,

Your FriendShare verification code is: {otp}

This code will expire in 10 minutes.

If you didn't request this code, please ignore this email.

Best regards,
FriendShare Team
"""

    # HTML body
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f6fa; padding: 20px; }}
            .container {{ max-width: 500px; margin: 0 auto; background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
            .header {{ background: linear-gradient(135deg, #52357B 0%, #5459AC 100%); padding: 30px; text-align: center; }}
            .header h1 {{ color: white; margin: 0; font-size: 24px; }}
            .content {{ padding: 30px; }}
            .otp-box {{ background: #f0f2f8; border: 2px dashed #52357B; border-radius: 12px; padding: 20px; text-align: center; margin: 20px 0; }}
            .otp-code {{ font-size: 36px; font-weight: 700; color: #52357B; letter-spacing: 8px; }}
            .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #666; font-size: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🔐 FriendShare</h1>
            </div>
            <div class="content">
                <h2>Verification Code</h2>
                <p>Hello,</p>
                <p>Your FriendShare verification code is:</p>
                <div class="otp-box">
                    <div class="otp-code">{otp}</div>
                </div>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this code, please ignore this email.</p>
            </div>
            <div class="footer">
                <p>© 2024 FriendShare. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """

    # Try to send email
    email_sent, email_msg = send_email(email, subject, body, html_body)

    if email_sent:
        return jsonify({'success': True, 'message': 'OTP sent to your email!'})
    else:
        # Email not configured - return error (no dev mode fallback)
        return jsonify({'success': False, 'message': 'Email service not configured. Please contact administrator.'})

@app.route('/api/verify-otp', methods=['POST'])
def verify_otp():
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        otp_input = data.get('otp', '').strip()
        mode = data.get('mode', 'register')  # 'register' or 'login'

        stored_otp = get_otp(email)
        if not stored_otp:
            return jsonify({'success': False, 'message': 'No OTP found. Request a new one.'})

        if stored_otp != otp_input:
            return jsonify({'success': False, 'message': 'Incorrect OTP. Try again.'})

        # Check user existence based on mode
        user = get_user(email)
        
        if mode == 'login':
            # Login: user must exist
            if not user:
                delete_otp(email)
                return jsonify({'success': False, 'message': 'Email not registered. Please register first.'})
        else:
            # Register: user must NOT exist
            if user:
                delete_otp(email)
                return jsonify({'success': False, 'message': 'Email already registered. Please login instead.'})
            
            # Create new user
            name = data.get('name', email.split('@')[0].title())
            user = create_user(name, email)

        session['user_email'] = email
        delete_otp(email)

        return jsonify({'success': True, 'redirect': '/dashboard'})
    except Exception as e:
        print(f"Verify OTP error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/user', methods=['GET'])
def api_get_user():
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    user = get_user(session['user_email'])
    if not user:
        return jsonify({'success': False, 'message': 'User not found'}), 404
    return jsonify({'success': True, 'user': user})

# ─── Friends Routes ───────────────────────────────────────────────────────────

@app.route('/api/friends', methods=['GET'])
def get_friends():
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    user_email = session['user_email']
    friends_list = get_user_friends(user_email)
    return jsonify({'success': True, 'friends': friends_list})

@app.route('/api/friends/add', methods=['POST'])
def add_friend_route():
    """Send a friend request to a user."""
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    
    data = request.get_json()
    friend_email = data.get('email', '').strip().lower()
    user_email = session['user_email']

    if friend_email == user_email:
        return jsonify({'success': False, 'message': "You can't add yourself!"})

    # Check if already friends
    friends = get_user_friends(user_email)
    if any(f['email'] == friend_email for f in friends):
        return jsonify({'success': False, 'message': 'Already a friend!'})

    # Check if there's already a pending request
    if has_pending_request(user_email, friend_email):
        return jsonify({'success': False, 'message': 'Friend request already sent!'})

    # Create friend request
    success = create_friend_request(user_email, friend_email)
    
    if success:
        # Try to send email notification
        subject = "New Friend Request on FriendShare"
        body = f"""Hello,

You have a new friend request from {user_email} on FriendShare.

Log in to your account to accept or decline the request.

Best regards,
FriendShare Team
"""
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f6fa; padding: 20px; }}
                .container {{ max-width: 500px; margin: 0 auto; background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
                .header {{ background: linear-gradient(135deg, #52357B 0%, #5459AC 100%); padding: 30px; text-align: center; }}
                .header h1 {{ color: white; margin: 0; font-size: 24px; }}
                .content {{ padding: 30px; }}
                .btn {{ display: inline-block; background: linear-gradient(135deg, #52357B, #5459AC); color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; margin-top: 20px; }}
                .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>👥 FriendShare</h1>
                </div>
                <div class="content">
                    <h2>New Friend Request!</h2>
                    <p><strong>{user_email}</strong> wants to be your friend on FriendShare.</p>
                    <p>Log in to your account to accept or decline this request.</p>
                    <a href="http://127.0.0.1:5000/dashboard" class="btn">View Request</a>
                </div>
                <div class="footer">
                    <p>© 2024 FriendShare. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        send_email(friend_email, subject, body, html_body)
        
        return jsonify({'success': True, 'message': f'Friend request sent to {friend_email}!'})
    
    return jsonify({'success': False, 'message': 'Failed to send friend request'})

@app.route('/api/friends/requests', methods=['GET'])
def get_friend_requests():
    """Get pending friend requests for the user."""
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    
    user_email = session['user_email']
    requests = get_pending_friend_requests(user_email)
    return jsonify({'success': True, 'requests': requests})

@app.route('/api/friends/requests/<request_id>/accept', methods=['POST'])
def accept_friend_request_route(request_id):
    """Accept a friend request."""
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    
    user_email = session['user_email']
    success, message = accept_friend_request(request_id)
    
    if success:
        return jsonify({'success': True, 'message': message})
    return jsonify({'success': False, 'message': message})

@app.route('/api/friends/requests/<request_id>/decline', methods=['POST'])
def decline_friend_request_route(request_id):
    """Decline a friend request."""
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    
    decline_friend_request(request_id)
    return jsonify({'success': True, 'message': 'Friend request declined'})

# ─── Circles Routes ───────────────────────────────────────────────────────────

@app.route('/api/circles', methods=['GET'])
def get_circles():
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    user_email = session['user_email']
    circles = get_user_circles(user_email)
    return jsonify({'success': True, 'circles': circles})

@app.route('/api/circles/create', methods=['POST'])
def create_circle_route():
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    data = request.get_json()
    name = data.get('name', '').strip()
    circle_type = data.get('type', 'vault')
    description = data.get('description', '')

    if not name:
        return jsonify({'success': False, 'message': 'Circle name required'})

    user_email = session['user_email']
    circle = create_circle(name, circle_type, description, user_email)
    
    return jsonify({'success': True, 'circle': circle})

@app.route('/api/circles/join', methods=['POST'])
def join_circle_route():
    if 'user_email' not in session:
        return jsonify({'success': False}), 401

    user_email = session['user_email']
    data = request.get_json()
    invite_code = data.get('code', '').strip().upper()

    circle = get_circle_by_invite_code(invite_code)
    if not circle:
        return jsonify({'success': False, 'message': 'Invalid invite code'})

    if is_circle_member(circle['id'], user_email):
        return jsonify({'success': False, 'message': 'Already in this circle!'})

    success = join_circle(circle['id'], user_email)
    if success:
        updated_circle = get_circle(circle['id'])
        return jsonify({'success': True, 'circle': updated_circle, 'message': f'Joined "{circle["name"]}"!'})
    return jsonify({'success': False, 'message': 'Failed to join circle'})

@app.route('/api/circles/<circle_id>', methods=['GET'])
def get_circle_detail(circle_id):
    if 'user_email' not in session:
        return jsonify({'success': False}), 401

    user_email = session['user_email']
    circle = get_circle(circle_id)

    if not circle:
        return jsonify({'success': False, 'message': 'Circle not found'})

    # Check if user is a member of this circle
    if not is_circle_member(circle_id, user_email):
        return jsonify({'success': False, 'message': 'Access denied. You are not a member of this circle.'}), 403

    # Get files for this circle
    if circle['type'] == 'btw':
        subjects = get_btw_subjects(circle_id)
        circle['subjects'] = subjects
    
    # Get lockers for this circle
    lockers = get_lockers_for_circle(circle_id)
    circle['lockers'] = lockers

    return jsonify({'success': True, 'circle': circle})

# ─── Locker Routes ────────────────────────────────────────────────────────────

@app.route('/api/lockers/create', methods=['POST'])
def create_locker_route():
    """Create a new locker in a circle"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']
    data = request.get_json()
    circle_id = data.get('circle_id')
    name = data.get('name', '').strip()
    description = data.get('description', '')
    subject = data.get('subject')  # For BTW rooms

    if not name:
        return jsonify({'success': False, 'message': 'Locker name required'}), 400

    # Check circle membership
    if not is_circle_member(circle_id, user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403

    locker = create_locker(circle_id, name, description, subject, user_email)
    return jsonify({'success': True, 'locker': locker, 'message': 'Locker created!'})


@app.route('/api/circle/<circle_id>/lockers', methods=['GET'])
def get_circle_lockers_route(circle_id):
    """Get all lockers in a circle"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']

    # Check membership
    if not is_circle_member(circle_id, user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403

    lockers = get_lockers_for_circle(circle_id)
    return jsonify({'success': True, 'lockers': lockers})


@app.route('/api/locker/<locker_id>', methods=['GET'])
def get_locker_detail_route(locker_id):
    """Get locker details and files"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']
    locker = get_locker(locker_id)

    if not locker:
        return jsonify({'success': False, 'message': 'Locker not found'}), 404

    # Check circle membership
    if not is_circle_member(locker['circle_id'], user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403

    # Get files in locker
    files = get_locker_files(locker_id, user_email)
    locker['files'] = files

    return jsonify({'success': True, 'locker': locker})


@app.route('/api/locker/<locker_id>/update', methods=['POST'])
def update_locker_route(locker_id):
    """Update locker details"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']
    locker = get_locker(locker_id)

    if not locker:
        return jsonify({'success': False, 'message': 'Locker not found'}), 404

    # Only creator can update
    if locker['created_by'] != user_email:
        return jsonify({'success': False, 'message': 'Only the creator can update this locker'}), 403

    data = request.get_json()
    name = data.get('name')
    description = data.get('description')
    subject = data.get('subject')

    updated_locker = update_locker(locker_id, name, description, subject)
    return jsonify({'success': True, 'locker': updated_locker, 'message': 'Locker updated!'})


@app.route('/api/locker/<locker_id>/delete', methods=['POST'])
def delete_locker_route(locker_id):
    """Delete a locker (only creator can delete)"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']
    success, message = delete_locker(locker_id, user_email)
    return jsonify({'success': success, 'message': message})


@app.route('/api/highlights', methods=['GET'])
def get_highlights():
    if 'user_email' not in session:
        return jsonify({'success': False}), 401
    highlights = get_week_highlights(session['user_email'])
    return jsonify({'success': True, 'highlights': highlights})

# ─── File Upload Routes ───────────────────────────────────────────────────────

def check_circle_membership_db(circle_id, user_email):
    """Check if user is a member of the circle"""
    circle = get_circle(circle_id)
    if not circle:
        return None, "Circle not found"
    if not is_circle_member(circle_id, user_email):
        return None, "Access denied. You are not a member of this circle."
    return circle, None


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload a file to a vault (direct upload or to a locker)"""
    try:
        if 'user_email' not in session:
            return jsonify({'success': False, 'message': 'Not authenticated'}), 401

        user_email = session['user_email']

        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'})

        file = request.files['file']
        circle_id = request.form.get('circle_id')
        locker_id = request.form.get('locker_id')  # Optional: upload to locker

        print(f"Upload request - circle_id: {circle_id}, locker_id: {locker_id}, file: {file.filename if file else 'None'}")

        # Validate file
        is_valid, error_msg, file_info = validate_file(file)
        if not is_valid:
            return jsonify({'success': False, 'message': error_msg}), 400

        # Check membership
        circle, error = check_circle_membership_db(circle_id, user_email)
        if error:
            return jsonify({'success': False, 'message': error}), 403

        if circle['type'] != 'vault':
            return jsonify({'success': False, 'message': 'This endpoint is for vault circles only'})

        # If uploading to a locker, verify locker exists and belongs to this circle
        if locker_id:
            locker = get_locker(locker_id)
            if not locker or locker['circle_id'] != circle_id:
                return jsonify({'success': False, 'message': 'Invalid locker'}), 400

        # Ensure directory exists
        circle_upload_dir = ensure_upload_directory(app.config['UPLOAD_FOLDER'], circle_id)

        # Generate unique stored filename
        stored_name = generate_stored_filename(file.filename, circle_id=None)
        file_path = os.path.join(circle_upload_dir, stored_name)

        print(f"Saving file to: {file_path}")

        # Save file
        file.save(file_path)

        # Generate unique file ID
        file_id = f"f{datetime.now().strftime('%Y%m%d%H%M%S%f')}"

        # Store file metadata in database
        file_info_db = add_file(
            file_id=file_id,
            circle_id=circle_id,
            name=file.filename,
            stored_name=stored_name,
            size_bytes=file_info['size_bytes'],
            ext=file_info['extension'],
            subject=None,
            uploaded_by=user_email,
            locker_id=locker_id
        )

        return jsonify({'success': True, 'file': file_info_db, 'message': 'File uploaded successfully!'})
    except Exception as e:
        print(f"Upload error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Upload error: {str(e)}'}), 500


@app.route('/api/upload/btw', methods=['POST'])
def upload_file_btw():
    """Upload a file to a BTW room (with optional locker)"""
    try:
        if 'user_email' not in session:
            return jsonify({'success': False, 'message': 'Not authenticated'}), 401

        user_email = session['user_email']

        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'})

        file = request.files['file']
        circle_id = request.form.get('circle_id')
        locker_id = request.form.get('locker_id')  # Optional: upload to locker
        auto_classify = request.form.get('auto_classify', 'true').lower() == 'true'
        manual_subject = request.form.get('subject', '')

        print(f"BTW Upload request - circle_id: {circle_id}, locker_id: {locker_id}, file: {file.filename if file else 'None'}")

        # Validate file
        is_valid, error_msg, file_info = validate_file(file)
        if not is_valid:
            return jsonify({'success': False, 'message': error_msg}), 400

        # Check membership
        circle, error = check_circle_membership_db(circle_id, user_email)
        if error:
            return jsonify({'success': False, 'message': error}), 403

        if circle['type'] != 'btw':
            return jsonify({'success': False, 'message': 'Invalid BTW room'})

        # If uploading to a locker, verify locker exists
        if locker_id:
            locker = get_locker(locker_id)
            if not locker or locker['circle_id'] != circle_id:
                return jsonify({'success': False, 'message': 'Invalid locker'}), 400
            # Use locker's subject if uploading to locker
            subject = locker['subject'] or manual_subject
        else:
            # Will classify after saving based on content
            subject = manual_subject if manual_subject else None

        # Ensure directory exists
        circle_upload_dir = ensure_upload_directory(app.config['UPLOAD_FOLDER'], circle_id)

        # Generate unique stored filename
        stored_name = generate_stored_filename(file.filename, circle_id=None)
        file_path = os.path.join(circle_upload_dir, stored_name)

        print(f"Saving BTW file to: {file_path}")

        # Save file
        file.save(file_path)

        # If not using locker and no manual subject, classify based on content
        if not locker_id and not manual_subject:
            subject = classify_file_to_subject_advanced(file_path, file_info['extension'], auto_classify)
        elif not subject:
            subject = 'General'

        # Generate unique file ID
        file_id = f"f{datetime.now().strftime('%Y%m%d%H%M%S%f')}"

        # Store file metadata in database
        file_info_db = add_file(
            file_id=file_id,
            circle_id=circle_id,
            name=file.filename,
            stored_name=stored_name,
            size_bytes=file_info['size_bytes'],
            ext=file_info['extension'],
            subject=subject,
            uploaded_by=user_email,
            locker_id=locker_id
        )

        return jsonify({'success': True, 'file': file_info_db, 'subject': subject, 'message': f'File uploaded to {subject}!'})
    except Exception as e:
        print(f"BTW Upload error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Upload error: {str(e)}'}), 500


def classify_file_to_subject_advanced(file_path, ext, auto_classify=True):
    """
    Classify file by reading its content (for PDFs) or filename.
    For PDFs: extracts text and analyzes content for more accurate classification.
    For other files: falls back to filename-based classification.
    """
    if not auto_classify:
        return 'General'
    
    text_content = ''
    
    # Extract text from PDF
    if ext == 'pdf':
        try:
            with pdfplumber.open(file_path) as pdf:
                # Extract text from first few pages (usually most relevant)
                for page in pdf.pages[:5]:  # Read first 5 pages
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + ' '
        except Exception as e:
            print(f"Error extracting PDF text: {e}")
            # Fall back to filename classification
    
    # If no text extracted or not a PDF, use filename
    if not text_content.strip():
        # Extract filename from path
        filename = os.path.basename(file_path)
        # Remove timestamp prefix if present
        if '_' in filename:
            filename = '_'.join(filename.split('_')[1:])
        return classify_file_to_subject(filename, auto_classify)
    
    # Classify based on extracted text content
    return classify_text_content(text_content)


def classify_text_content(text):
    """Classify text content into subjects using advanced keyword matching with scoring for 11th-12th grade curriculum."""
    text_lower = text.lower()

    # Pre-process text: extract words and phrases for better matching
    import re
    words = re.findall(r'\b\w+\b', text_lower)
    word_count = len(words)

    # Subject keyword mappings with CBSE/ISC 11th-12th grade specific keywords
    # Format: (keyword, weight) - weight > 1 for more important/chapter-specific terms
    subject_keywords = {
        'Physics': [
            # Class 11 Topics
            ('physics', 3), ('mechanics', 3), ('kinematics', 3.5), ('dynamics', 3),
            ('motion', 2.5), ('force', 2.5), ('laws of motion', 4), ('newton', 2.5),
            ('friction', 2.5), ('work', 2), ('energy', 2.5), ('power', 2),
            ('kinetic energy', 3.5), ('potential energy', 3.5), ('conservation', 2.5),
            ('momentum', 3), ('collision', 3), ('impulse', 3), ('center of mass', 4),
            ('rotational motion', 4.5), ('torque', 3.5), ('angular momentum', 4),
            ('moment of inertia', 4.5), ('gravitation', 3.5), ('kepler', 3.5),
            ('universal law', 3.5), ('acceleration due to gravity', 4.5),
            ('projectile', 3.5), ('simple harmonic motion', 4.5), ('shm', 4),
            ('oscillation', 3), ('pendulum', 3), ('waves', 2.5), ('sound', 2),
            ('doppler effect', 4), ('standing waves', 4), ('superposition', 3.5),
            ('properties of solids', 4), ('elasticity', 3.5), ('stress', 2.5),
            ('strain', 3), ('young modulus', 4), ('bulk modulus', 4),
            ('shear modulus', 4), ('fluid mechanics', 4), ('pressure', 2),
            ('buoyancy', 3.5), ('bernoulli', 3.5), ('viscosity', 3.5),
            ('surface tension', 4), ('thermal properties', 4), ('heat', 2),
            ('temperature', 2), ('specific heat', 3.5), ('calorimetry', 4),
            ('thermal expansion', 4), ('thermodynamics', 4), ('isothermal', 3.5),
            ('adiabatic', 3.5), ('entropy', 3.5), ('enthalpy', 3.5),
            ('kinetic theory', 4), ('ideal gas', 3.5), ('degrees of freedom', 4),
            # Class 12 Topics
            ('electrostatics', 4), ('electric charge', 4), ('coulomb', 3.5),
            ('electric field', 4), ('electric flux', 4), ('gauss law', 4.5),
            ('electric potential', 4), ('capacitance', 4), ('dielectric', 3.5),
            ('parallel plate capacitor', 4.5), ('current electricity', 4.5),
            ('ohm law', 3.5), ('resistance', 2.5), ('resistivity', 3.5),
            ('kirchhoff', 4), ('wheatstone bridge', 4.5), ('potentiometer', 4),
            ('moving charges', 4), ('magnetism', 3.5), ('biot savart', 4.5),
            ('ampere circuital law', 4.5), ('lorentz force', 4.5),
            ('cyclotron', 4), ('galvanometer', 3.5), ('electromagnetic induction', 4.5),
            ('faraday', 3.5), ('lenz law', 4.5), ('self induction', 4),
            ('mutual induction', 4), ('ac circuit', 4), ('alternating current', 4.5),
            ('rms value', 4), ('impedance', 4), ('power factor', 4),
            ('resonance', 3), ('lc circuit', 4), ('transformer', 3.5),
            ('electromagnetic waves', 4.5), ('displacement current', 4.5),
            ('ray optics', 4), ('reflection', 2.5), ('refraction', 3),
            ('total internal reflection', 4.5), ('lens', 2.5), ('mirror formula', 4.5),
            ('lens formula', 4.5), ('optical instruments', 4), ('microscope', 3),
            ('telescope', 3), ('wave optics', 4), ('huygens principle', 4.5),
            ('interference', 3.5), ('young double slit', 4.5), ('diffraction', 3.5),
            ('polarisation', 4), ('dual nature', 4.5), ('photoelectric effect', 5),
            ('einstein equation', 4.5), ('photon', 3.5), ('matter waves', 4),
            ('de broglie', 4.5), ('atoms', 3), ('nuclei', 3), ('bohr model', 4.5),
            ('rydberg', 4), ('radioactivity', 3.5), ('half life', 3.5),
            ('nuclear fission', 4), ('nuclear fusion', 4), ('semiconductor', 4),
            ('pn junction', 4.5), ('diode', 3.5), ('transistor', 4), ('logic gates', 4)
        ],
        'Chemistry': [
            # Class 11 Topics
            ('chemistry', 3), ('some basic concepts', 4), ('mole concept', 4.5),
            ('stoichiometry', 4), ('atomic structure', 4.5), ('electron', 2.5),
            ('proton', 2.5), ('neutron', 2.5), ('bohr model', 4),
            ('quantum numbers', 4.5), ('orbitals', 3.5), ('aufbau principle', 4.5),
            ('hund rule', 4.5), ('pauli exclusion', 4.5), ('electronic configuration', 4.5),
            ('periodic table', 4), ('periodicity', 4), ('atomic radius', 3.5),
            ('ionization enthalpy', 4.5), ('electron gain enthalpy', 4.5),
            ('electronegativity', 3.5), ('chemical bonding', 4.5), ('ionic bond', 3.5),
            ('covalent bond', 3.5), ('lewis structure', 4), ('vapsepr theory', 4.5),
            ('hybridization', 4), ('molecular orbital theory', 5), ('bond order', 4),
            ('hydrogen bonding', 4), ('states of matter', 4), ('gas laws', 4),
            ('ideal gas equation', 4.5), ('kinetic molecular theory', 4.5),
            ('liquefaction', 3.5), ('thermodynamics', 4), ('system', 2.5),
            ('surroundings', 2.5), ('internal energy', 4), ('enthalpy', 3.5),
            ('hess law', 4.5), ('entropy', 3.5), ('gibbs energy', 4.5),
            ('equilibrium', 4), ('le chatelier', 4.5), ('ionic equilibrium', 4.5),
            ('ph', 3), ('buffer solution', 4.5), ('solubility product', 4.5),
            ('redox reactions', 4.5), ('oxidation number', 4), ('balancing', 2.5),
            ('hydrogen', 3), ('s block elements', 4), ('alkali metals', 4.5),
            ('alkaline earth metals', 4.5), ('p block elements', 4),
            ('organic chemistry', 4), ('purification', 3.5), ('characterisation', 3.5),
            ('iupac nomenclature', 5), ('isomerism', 4), ('structural isomerism', 4.5),
            ('stereoisomerism', 4.5), ('reaction mechanism', 4.5),
            ('fission of bond', 4), ('nucleophile', 4), ('electrophile', 4),
            ('inductive effect', 4.5), ('resonance', 3.5), ('hyperconjugation', 4.5),
            ('alkanes', 3.5), ('alkenes', 3.5), ('alkynes', 3.5),
            ('hydrocarbons', 3.5), ('addition reaction', 4), ('substitution', 3.5),
            ('elimination', 3.5), ('markovnikov', 4.5), ('ozonolysis', 4.5),
            # Class 12 Topics
            ('solid state', 4.5), ('crystal lattice', 4.5), ('unit cell', 4.5),
            ('packing efficiency', 4.5), ('defects', 3.5), ('band theory', 4.5),
            ('semiconductor', 4), ('solutions', 4), ('concentration', 2.5),
            ('colligative properties', 5), ('raoult law', 4.5), ('van hoff factor', 4.5),
            ('electrochemistry', 4.5), ('conductance', 3.5), ('molar conductivity', 4.5),
            ('galvanic cell', 4.5), ('standard electrode potential', 5),
            ('nernst equation', 5), ('gibbs energy of cell', 4.5),
            ('batteries', 3.5), ('fuel cell', 4), ('corrosion', 3.5),
            ('chemical kinetics', 4.5), ('rate of reaction', 4.5),
            ('order of reaction', 4.5), ('molecularity', 4.5), ('integrated rate', 4.5),
            ('half life', 3.5), ('collision theory', 4.5), ('activation energy', 4.5),
            ('arrhenius equation', 5), ('surface chemistry', 4.5), ('adsorption', 4),
            ('absorption', 3.5), ('catalysis', 3.5), ('colloids', 4),
            ('emulsion', 3.5), ('brownian motion', 4.5), ('tyndall effect', 4.5),
            ('electrophoresis', 4.5), ('coagulation', 4), ('isolation of elements', 4.5),
            ('concentration of ores', 4.5), ('extraction', 3.5), ('refining', 3.5),
            ('p block elements', 4), ('group 15', 4.5), ('group 16', 4.5),
            ('group 17', 4.5), ('group 18', 4.5), ('d block elements', 4.5),
            ('transition metals', 4.5), ('f block elements', 4.5),
            ('lanthanoids', 4.5), ('actinoids', 4.5), ('coordination compounds', 5),
            ('ligands', 4), ('werner theory', 5), ('crystal field theory', 5),
            ('haloalkanes', 4), ('haloarenes', 4), ('nucleophilic substitution', 4.5),
            ('alcohols', 3.5), ('phenols', 4), ('ethanol', 3), ('ethers', 3.5),
            ('aldehydes', 4), ('ketones', 4), ('carboxylic acids', 4),
            ('amines', 4), ('diazonium salts', 4.5), ('biomolecules', 4.5),
            ('carbohydrates', 4), ('proteins', 4), ('amino acids', 4),
            ('enzymes', 3.5), ('vitamins', 3.5), ('nucleic acids', 4.5),
            ('polymers', 4), ('monomers', 3.5), ('addition polymerisation', 4.5),
            ('condensation polymerisation', 4.5), ('chemistry in everyday life', 4)
        ],
        'Mathematics': [
            # Class 11 Topics
            ('mathematics', 3), ('math', 2.5), ('sets', 3), ('relations', 3.5),
            ('functions', 3.5), ('domain', 3), ('range', 3), ('codomain', 3.5),
            ('trigonometry', 4), ('radian measure', 4.5), ('degree measure', 4),
            ('trigonometric functions', 4.5), ('sin', 2), ('cos', 2), ('tan', 2),
            ('cot', 2), ('sec', 2), ('cosec', 2), ('trigonometric identities', 4.5),
            ('compound angles', 4.5), ('multiple angles', 4.5),
            ('principal general solutions', 5), ('mathematical induction', 4.5),
            ('complex numbers', 4.5), ('imaginary numbers', 4.5), ('iota', 4),
            ('argand plane', 4.5), ('polar representation', 4.5),
            ('quadratic equations', 4), ('linear inequalities', 4),
            ('permutations', 4), ('combinations', 4), ('binomial theorem', 4.5),
            ('pascal triangle', 4.5), ('sequences', 3.5), ('series', 3.5),
            ('arithmetic progression', 4.5), ('geometric progression', 4.5),
            ('arithmetic mean', 3.5), ('geometric mean', 3.5),
            ('straight lines', 4), ('slope', 3), ('equation of line', 4.5),
            ('conic sections', 4.5), ('circle', 3), ('parabola', 4),
            ('ellipse', 4), ('hyperbola', 4), ('three dimensional geometry', 4.5),
            ('coordinates', 3), ('distance formula', 4), ('section formula', 4.5),
            ('limits', 4), ('derivatives', 4), ('mathematical reasoning', 4),
            # Class 12 Topics
            ('relations and functions', 5), ('types of relations', 4.5),
            ('reflexive', 4), ('symmetric', 4), ('transitive', 4),
            ('equivalence relation', 4.5), ('one-one', 4), ('onto', 4),
            ('bijective', 4), ('inverse trigonometric functions', 5),
            ('principal value branch', 4.5), ('matrices', 4.5), ('determinants', 4.5),
            ('matrix operations', 4.5), ('transpose', 3.5), ('symmetric matrix', 4),
            ('skew symmetric', 4), ('inverse of matrix', 4.5),
            ('elementary transformations', 4.5), ('continuity', 4),
            ('differentiability', 4.5), ('differentiation', 4),
            ('chain rule', 4), ('implicit differentiation', 4.5),
            ('logarithmic differentiation', 4.5), ('parametric equations', 4.5),
            ('second order derivative', 4.5), ('mean value theorem', 4.5),
            ('rolle theorem', 4.5), ('lagrange mean value', 4.5),
            ('applications of derivatives', 5), ('rate of change', 4),
            ('increasing decreasing', 4.5), ('tangents normals', 4.5),
            ('approximations', 4), ('maxima minima', 4.5),
            ('first derivative test', 4.5), ('second derivative test', 4.5),
            ('integration', 4.5), ('indefinite integrals', 4.5),
            ('definite integrals', 4.5), ('substitution method', 4.5),
            ('partial fractions', 4.5), ('integration by parts', 4.5),
            ('fundamental theorem of calculus', 5), ('area under curve', 4.5),
            ('area bounded by curve', 5), ('differential equations', 4.5),
            ('order of differential equation', 4.5), ('degree of differential', 4.5),
            ('separable equations', 4.5), ('homogeneous equations', 4.5),
            ('linear differential equations', 4.5), ('vector algebra', 4.5),
            ('scalar product', 4.5), ('dot product', 4.5), ('cross product', 4.5),
            ('triple product', 4.5), ('three dimensional geometry', 4.5),
            ('direction cosines', 4.5), ('direction ratios', 4.5),
            ('equation of line in space', 5), ('equation of plane', 5),
            ('angle between lines', 4.5), ('angle between planes', 4.5),
            ('linear programming', 4.5), ('objective function', 4.5),
            ('constraints', 4), ('feasible region', 4.5), ('corner point method', 5),
            ('probability', 4), ('conditional probability', 4.5),
            ('bayes theorem', 5), ('independent events', 4.5),
            ('random variable', 4.5), ('probability distribution', 4.5),
            ('mean and variance', 4.5), ('binomial distribution', 4.5)
        ],
        'Biology': [
            # Class 11 Topics
            ('biology', 3), ('living world', 4), ('biological classification', 4.5),
            ('five kingdom classification', 5), ('monera', 4), ('protista', 4),
            ('fungi', 3.5), ('plant kingdom', 4.5), ('animal kingdom', 4.5),
            ('morphology of flowering plants', 5), ('anatomy of flowering plants', 5),
            ('plant tissues', 4.5), ('meristematic tissue', 4.5),
            ('permanent tissue', 4.5), ('secondary growth', 4.5),
            ('structural organisation', 4.5), ('cell biology', 4.5),
            ('cell theory', 4.5), ('prokaryotic cell', 4.5),
            ('eukaryotic cell', 4.5), ('cell organelles', 4.5),
            ('mitochondria', 4), ('plastids', 4), ('ribosomes', 4),
            ('endoplasmic reticulum', 4.5), ('golgi apparatus', 4.5),
            ('lysosomes', 4), ('nucleus', 4), ('chromosomes', 4),
            ('biomolecules', 4.5), ('proteins', 4), ('carbohydrates', 4),
            ('lipids', 4), ('nucleic acids', 4.5), ('enzymes', 4),
            ('cell cycle', 4.5), ('cell division', 4.5), ('mitosis', 4.5),
            ('meiosis', 4.5), ('plant nutrition', 4.5), ('mineral nutrition', 4.5),
            ('photosynthesis', 5), ('respiration in plants', 4.5),
            ('glycolysis', 4.5), ('krebs cycle', 5), ('electron transport', 4.5),
            ('plant growth', 4.5), ('plant hormones', 4.5), ('auxins', 4.5),
            ('gibberellins', 4.5), ('cytokinins', 4.5), ('human physiology', 5),
            ('digestion', 4), ('absorption', 3.5), ('breathing', 4),
            ('respiration', 4), ('body fluids', 4.5), ('circulation', 4.5),
            ('blood', 3.5), ('lymph', 4), ('heart', 3.5), ('ecg', 4),
            ('excretory system', 4.5), ('kidney', 4), ('nephron', 4.5),
            ('locomotion', 4.5), ('movement', 4), ('muscles', 4),
            ('skeletal system', 4.5), ('joints', 4), ('neural control', 4.5),
            ('nervous system', 4.5), ('brain', 4), ('spinal cord', 4),
            ('neuron', 4.5), ('synapse', 4.5), ('sense organs', 4.5),
            ('eye', 3.5), ('ear', 3.5), ('chemical coordination', 4.5),
            ('endocrine system', 4.5), ('hormones', 4),
            # Class 12 Topics
            ('reproduction', 4.5), ('asexual reproduction', 4.5),
            ('sexual reproduction', 4.5), ('flowering plants', 4.5),
            ('flower structure', 4.5), ('pollination', 4.5), ('fertilisation', 4.5),
            ('embryo development', 5), ('apomixis', 4.5), ('polyembryony', 4.5),
            ('human reproduction', 5), ('male reproductive system', 5),
            ('female reproductive system', 5), ('gametogenesis', 4.5),
            ('spermatogenesis', 5), ('oogenesis', 5), ('menstrual cycle', 5),
            ('pregnancy', 4), ('embryonic development', 5), ('parturition', 4.5),
            ('lactation', 4), ('reproductive health', 4.5), ('contraception', 4.5),
            ('mtp', 4.5), ('std', 4.5), ('infertility', 4), ('ivf', 4.5),
            ('genetics', 5), ('inheritance', 4.5), ('mendel laws', 5),
            ('monohybrid cross', 5), ('dihybrid cross', 5),
            ('incomplete dominance', 4.5), ('codominance', 4.5),
            ('multiple alleles', 4.5), ('blood groups', 4.5),
            ('sex determination', 4.5), ('mutation', 4), ('pedigree analysis', 4.5),
            ('molecular basis', 5), ('dna', 4.5), ('rna', 4.5),
            ('dna replication', 5), ('transcription', 4.5), ('translation', 4.5),
            ('genetic code', 4.5), ('lac operon', 5), ('human genome', 4.5),
            ('dna fingerprinting', 5), ('evolution', 4.5), ('origin of life', 4.5),
            ('darwin theory', 5), ('natural selection', 5), ('speciation', 4.5),
            ('human evolution', 4.5), ('human health', 4.5), ('diseases', 4),
            ('immunity', 4.5), ('vaccination', 4), ('cancer', 4), ('aids', 4),
            ('drugs', 4), ('alcohol abuse', 4.5), ('food production', 4.5),
            ('tissue culture', 4.5), ('biofortification', 4.5), ('apiculture', 4.5),
            ('pisciculture', 4.5), ('microbes', 4.5), ('biotechnology', 5),
            ('recombinant dna', 5), ('restriction enzymes', 5), ('pcr', 5),
            ('cloning', 4.5), ('transgenic organisms', 5), ('gene therapy', 5),
            ('eli', 4.5), ('gel electrophoresis', 5), ('biopiracy', 4.5),
            ('organisms', 4.5), ('population', 4), ('ecosystem', 4.5),
            ('food chain', 4.5), ('food web', 4.5), ('ecological pyramid', 4.5),
            ('succession', 4.5), ('nutrient cycling', 4.5), ('carbon cycle', 4.5),
            ('phosphorus cycle', 4.5), ('biodiversity', 4.5), ('conservation', 4.5),
            ('hotspots', 4.5), ('endemic species', 4.5), ('environmental issues', 4.5)
        ],
        'Computer Science': [
            # Class 11-12 CBSE Topics
            ('computer science', 4), ('programming', 3.5), ('python', 4),
            ('data types', 4), ('variables', 3.5), ('operators', 3.5),
            ('input output', 4), ('type conversion', 4.5), ('expressions', 3.5),
            ('control flow', 4.5), ('if else', 4), ('elif', 4), ('loops', 4),
            ('for loop', 4.5), ('while loop', 4.5), ('jump statements', 4.5),
            ('break', 3.5), ('continue', 3.5), ('pass', 3.5),
            ('strings', 4), ('string methods', 4.5), ('string slicing', 4.5),
            ('lists', 4.5), ('list methods', 4.5), ('list comprehension', 5),
            ('tuples', 4), ('dictionaries', 4.5), ('sets', 4),
            ('functions', 4), ('parameters', 4), ('arguments', 4),
            ('return statement', 4.5), ('scope', 4), ('lambda', 4.5),
            ('map filter reduce', 5), ('recursion', 4.5), ('modules', 4),
            ('packages', 4), ('import', 3.5), ('file handling', 4.5),
            ('text files', 4.5), ('binary files', 4.5), ('csv files', 4.5),
            ('exception handling', 5), ('try except', 5), ('finally', 4.5),
            ('raise', 4.5), ('custom exceptions', 5), ('stack', 4.5),
            ('queue', 4.5), ('linked list', 5), ('trees', 4.5),
            ('graphs', 4.5), ('data structures', 5), ('algorithms', 4.5),
            ('searching', 4), ('linear search', 4.5), ('binary search', 5),
            ('sorting', 4.5), ('bubble sort', 4.5), ('insertion sort', 4.5),
            ('selection sort', 4.5), ('merge sort', 5), ('quick sort', 5),
            ('complexity', 4.5), ('time complexity', 5), ('space complexity', 5),
            ('big o notation', 5), ('database', 4.5), ('sql', 5),
            ('mysql', 4.5), ('relational database', 5), ('tables', 4),
            ('constraints', 4), ('primary key', 4.5), ('foreign key', 4.5),
            ('candidate key', 4.5), ('alternate key', 4.5), ('degrees', 4),
            ('cardinality', 4), ('select', 4), ('insert', 4), ('update', 4),
            ('delete', 3.5), ('create table', 5), ('alter table', 5),
            ('drop table', 5), ('where clause', 4.5), ('group by', 4.5),
            ('order by', 4.5), ('having clause', 4.5), ('aggregate functions', 5),
            ('count', 4), ('sum', 4), ('avg', 4), ('max', 4), ('min', 4),
            ('join', 4.5), ('cartesian product', 5), ('union', 4.5),
            ('networking', 4.5), ('computer networks', 5), ('internet', 4),
            ('web', 3.5), ('www', 4), ('protocols', 4.5), ('ip address', 5),
            ('mac address', 5), ('tcp/ip', 5), ('http', 4), ('https', 4),
            ('ftp', 4.5), ('smtp', 4.5), ('pop3', 4.5), ('imap', 4.5),
            ('dns', 4.5), ('url', 4), ('domain name', 4.5), ('subnet mask', 5),
            ('gateway', 4.5), ('router', 4), ('switch', 4), ('hub', 4),
            ('topology', 4.5), ('star topology', 5), ('bus topology', 5),
            ('ring topology', 5), ('tree topology', 5), ('mesh topology', 5),
            ('lan', 4.5), ('man', 4.5), ('wan', 4.5), ('pan', 4.5),
            ('network security', 5), ('firewall', 4.5), ('encryption', 4.5),
            ('decryption', 4.5), ('malware', 4.5), ('virus', 4), ('worm', 4.5),
            ('trojan', 4.5), ('phishing', 4.5), ('spam', 4), ('cookies', 4),
            ('cyber crime', 4.5), ('digital footprint', 5), ('eavesdropping', 5)
        ],
        'English': [
            # Core English Literature and Language
            ('english', 3), ('literature', 4), ('prose', 4), ('poetry', 4.5),
            ('drama', 4), ('fiction', 4), ('non-fiction', 4), ('novel', 4),
            ('short story', 4.5), ('play', 4), ('poem', 4), ('stanza', 4),
            ('verse', 4), ('rhyme scheme', 4.5), ('meter', 4), ('rhythm', 4),
            ('literary devices', 5), ('metaphor', 4.5), ('simile', 4.5),
            ('personification', 4.5), ('alliteration', 4.5), ('imagery', 4.5),
            ('symbolism', 4.5), ('irony', 4.5), ('oxymoron', 4.5),
            ('paradox', 4.5), ('hyperbole', 4.5), ('metonymy', 5),
            ('synecdoche', 5), ('onomatopoeia', 5), ('transferred epithet', 5),
            ('synaesthesia', 5), ('enjambment', 5), ('caesura', 5),
            ('theme', 4), ('plot', 4), ('character', 4), ('setting', 4),
            ('point of view', 4.5), ('narrator', 4.5), ('protagonist', 4.5),
            ('antagonist', 4.5), ('conflict', 4), ('climax', 4),
            ('foreshadowing', 4.5), ('flashback', 4.5), ('juxtaposition', 4.5),
            ('contrast', 4), ('comparison', 4), ('tone', 4), ('mood', 4),
            ('style', 4), ('diction', 4.5), ('syntax', 4.5), ('grammar', 4),
            ('composition', 4.5), ('essay writing', 5), ('letter writing', 5),
            ('notice writing', 5), ('report writing', 5), ('article writing', 5),
            ('speech writing', 5), ('debate', 5), ('discussion', 4.5),
            ('reading comprehension', 5), ('note making', 5), ('summary', 4.5),
            ('precis writing', 5), ('vocabulary', 4), ('idioms', 4.5),
            ('phrases', 4.5), ('proverbs', 4.5), ('synonyms', 4),
            ('antonyms', 4), ('one word substitution', 5), ('editing', 4.5),
            ('rearrangement', 4.5), ('gap filling', 4.5), ('dialogue completion', 5)
        ],
        'History': [
            # Class 11-12 CBSE History
            ('history', 3), ('ancient india', 5), ('medieval india', 5),
            ('modern india', 5), ('colonial india', 5), ('independence', 4.5),
            ('freedom struggle', 5), ('national movement', 5), ('gandhi', 4.5),
            ('nehru', 4.5), ('subhas bose', 4.5), ('bhagat singh', 5),
            ('partition', 4.5), ('constitution', 4.5), ('world history', 4.5),
            ('industrial revolution', 5), ('french revolution', 5),
            ('russian revolution', 5), ('chinese revolution', 5),
            ('first world war', 5), ('second world war', 5), ('cold war', 5),
            ('decolonisation', 5), ('rise of nationalism', 5),
            ('harappan civilization', 5), ('vedic period', 5),
            ('mauryan empire', 5), ('ashoka', 4.5), ('gupta empire', 5),
            ('delhi sultanate', 5), ('mughal empire', 5), ('akbar', 4.5),
            ('aurangzeb', 4.5), ('marathas', 4.5), ('sikhs', 4.5),
            ('european traders', 5), ('british east india company', 5),
            ('battle of plassey', 5), ('1857 revolt', 5), ('social reforms', 5),
            ('renaissance', 4.5), ('enlightenment', 4.5)
        ],
        'Physical Education': [
            # Class 11-12 CBSE Physical Education
            ('physical education', 4), ('sports', 4), ('yoga', 4.5),
            ('asanas', 5), ('pranayama', 5), ('meditation', 4.5),
            ('fitness', 4.5), ('health', 4), ('nutrition', 4.5),
            ('balanced diet', 5), ('obesity', 4.5), ('body composition', 5),
            ('sports training', 5), ('warming up', 5), ('cooling down', 5),
            ('stretching', 4.5), ('strength', 4), ('speed', 4),
            ('endurance', 4.5), ('flexibility', 4.5), ('agility', 4.5),
            ('coordination', 4.5), ('balance', 4.5), ('reaction time', 5),
            ('skill related fitness', 5), ('health related fitness', 5),
            ('olympics', 4.5), ('modern olympics', 5), ('ancient olympics', 5),
            ('olympic movement', 5), ('ioc', 5), ('ipa', 5),
            ('sports biomechanics', 5), ('kinesiology', 5), ('mechanics', 4.5),
            ('force', 4), ('gravity', 4), ('friction', 4), ('equilibrium', 4.5),
            ('center of gravity', 5), ('projectile', 4.5), ('lever', 4.5),
            ('sports psychology', 5), ('motivation', 4.5), ('personality', 4.5),
            ('aggression', 4.5), ('anxiety', 4.5), ('stress management', 5),
            ('goal setting', 5), ('self esteem', 5), ('team cohesion', 5),
            ('sports sociology', 5), ('social integration', 5),
            ('gender equity', 5), ('sports for disabled', 5),
            ('special olympics', 5), ('paralympics', 5), ('deaflympics', 5),
            ('adventure sports', 5), ('trekking', 4.5), ('mountaineering', 5),
            ('rock climbing', 5), ('river rafting', 5), ('paragliding', 5),
            ('surfing', 5), ('skiing', 4.5), ('scuba diving', 5),
            ('first aid', 5), ('sports injuries', 5), ('sprain', 4.5),
            ('strain', 4.5), ('fracture', 4.5), ('dislocation', 4.5),
            ('abrasion', 4.5), ('contusion', 4.5), ('ricer therapy', 5),
            ('cardiovascular', 5), ('respiratory system', 5), ('digestive', 4.5)
        ],
    }

    # Score each subject based on keyword frequency and importance
    subject_scores = {}

    for subject, keywords in subject_keywords.items():
        score = 0

        for keyword, weight in keywords:
            # Count occurrences of each keyword/phrase in the text
            count = text_lower.count(keyword.lower())
            if count > 0:
                # Weight by importance and frequency
                # Longer phrases get bonus weight (more specific terms)
                phrase_bonus = 1.5 if ' ' in keyword else 1.0
                # Cap individual keyword contribution to prevent over-scoring
                capped_count = min(count, 5)  # Max 5 occurrences counted
                score += weight * capped_count * phrase_bonus

        if score > 0:
            subject_scores[subject] = score

    # Return the subject with highest score, or General if no matches
    if subject_scores:
        best_subject = max(subject_scores, key=subject_scores.get)
        best_score = subject_scores[best_subject]
        second_best_score = 0
        
        # Get second best score for comparison
        sorted_scores = sorted(subject_scores.values(), reverse=True)
        if len(sorted_scores) > 1:
            second_best_score = sorted_scores[1]

        # Calculate confidence score (how much better is the best vs second best)
        if second_best_score > 0:
            confidence = (best_score - second_best_score) / best_score
        else:
            confidence = 1.0

        # If confidence is too low (< 20%), return General
        if confidence < 0.2:
            return 'General'

        # Minimum score threshold to ensure meaningful classification
        if best_score < 5:
            return 'General'

        return best_subject

    return 'General'


def classify_file_to_subject(filename, auto_classify=True):
    """Automatically classify a file into a subject based on filename keywords with weighted scoring for 11th-12th grade."""
    if not auto_classify:
        return 'General'

    filename_lower = filename.lower()

    # Score-based classification with CBSE/ISC 11th-12th grade keywords
    subject_scores = {}

    # Subject keyword mappings with weights (keyword, weight)
    # Higher weights for more specific/definitive terms from 11th-12th curriculum
    subject_keywords = {
        'Physics': [
            ('physics', 3), ('mechanics', 3), ('kinematics', 4), ('dynamics', 3),
            ('laws of motion', 5), ('newton', 3), ('friction', 3), ('work energy', 4),
            ('kinetic energy', 4), ('potential energy', 4), ('momentum', 3),
            ('collision', 3), ('rotational motion', 5), ('torque', 4),
            ('angular momentum', 4), ('moment of inertia', 5), ('gravitation', 4),
            ('kepler', 4), ('projectile', 4), ('shm', 4), ('simple harmonic', 5),
            ('oscillation', 3), ('pendulum', 3), ('waves', 3), ('doppler', 4),
            ('standing waves', 4), ('elasticity', 4), ('fluid mechanics', 4),
            ('bernoulli', 4), ('surface tension', 4), ('thermodynamics', 4),
            ('kinetic theory', 4), ('electrostatics', 4), ('electric field', 4),
            ('gauss law', 5), ('capacitance', 4), ('current electricity', 5),
            ('ohm law', 4), ('kirchhoff', 4), ('wheatstone', 4), ('potentiometer', 4),
            ('magnetism', 4), ('biot savart', 5), ('ampere', 4), ('emi', 4),
            ('electromagnetic induction', 5), ('faraday', 4), ('lenz law', 5),
            ('ac circuit', 4), ('alternating current', 5), ('transformer', 4),
            ('em waves', 4), ('electromagnetic waves', 5), ('ray optics', 4),
            ('wave optics', 4), ('interference', 4), ('diffraction', 4),
            ('polarisation', 4), ('photoelectric', 5), ('dual nature', 5),
            ('atoms', 3), ('nuclei', 3), ('bohr', 4), ('radioactivity', 4),
            ('semiconductor', 4), ('pn junction', 5), ('transistor', 4),
            ('logic gates', 4)
        ],
        'Chemistry': [
            ('chemistry', 3), ('mole concept', 5), ('stoichiometry', 4),
            ('atomic structure', 5), ('quantum numbers', 5), ('orbitals', 4),
            ('electronic configuration', 5), ('periodic table', 4), ('periodicity', 4),
            ('chemical bonding', 5), ('lewis structure', 4), ('vsepr', 5),
            ('hybridization', 4), ('mot', 4), ('molecular orbital', 5),
            ('states of matter', 4), ('gas laws', 4), ('thermodynamics', 4),
            ('equilibrium', 4), ('le chatelier', 5), ('ionic equilibrium', 5),
            ('ph', 3), ('buffer', 4), ('solubility product', 5), ('redox', 4),
            ('hydrogen', 3), ('s block', 4), ('alkali metals', 5),
            ('organic chemistry', 4), ('iupac', 5), ('isomerism', 4),
            ('reaction mechanism', 5), ('nucleophile', 4), ('electrophile', 4),
            ('inductive effect', 5), ('resonance', 4), ('hyperconjugation', 5),
            ('hydrocarbons', 4), ('alkanes', 3), ('alkenes', 3), ('alkynes', 3),
            ('markovnikov', 5), ('ozonolysis', 5), ('solid state', 5),
            ('crystal lattice', 5), ('solutions', 4), ('colligative', 5),
            ('raoult law', 5), ('electrochemistry', 5), ('nernst', 5),
            ('chemical kinetics', 5), ('arrhenius', 5), ('surface chemistry', 5),
            ('adsorption', 4), ('colloids', 4), ('p block', 4), ('group 15', 5),
            ('group 16', 5), ('group 17', 5), ('d block', 5), ('transition metals', 5),
            ('coordination compounds', 5), ('werner', 5), ('crystal field', 5),
            ('haloalkanes', 4), ('haloarenes', 4), ('alcohols', 4), ('phenols', 4),
            ('aldehydes', 4), ('ketones', 4), ('carboxylic acids', 4), ('amines', 4),
            ('biomolecules', 5), ('carbohydrates', 4), ('proteins', 4),
            ('nucleic acids', 5), ('polymers', 4)
        ],
        'Mathematics': [
            ('mathematics', 3), ('math', 3), ('sets', 3), ('relations', 4),
            ('functions', 4), ('trigonometry', 4), ('trigonometric', 4),
            ('compound angles', 5), ('complex numbers', 5), ('argand', 5),
            ('quadratic equations', 4), ('permutations', 4), ('combinations', 4),
            ('binomial theorem', 5), ('sequences', 4), ('series', 4),
            ('arithmetic progression', 5), ('geometric progression', 5),
            ('straight lines', 4), ('conic sections', 5), ('parabola', 4),
            ('ellipse', 4), ('hyperbola', 4), ('3d geometry', 5),
            ('three dimensional', 5), ('limits', 4), ('derivatives', 4),
            ('relations functions', 5), ('inverse trigonometric', 5),
            ('matrices', 4), ('determinants', 4), ('continuity', 4),
            ('differentiability', 5), ('differentiation', 4), ('applications of derivatives', 5),
            ('maxima minima', 5), ('integration', 5), ('indefinite integrals', 5),
            ('definite integrals', 5), ('area under curve', 5),
            ('differential equations', 5), ('vector algebra', 5),
            ('scalar product', 5), ('cross product', 5), ('3d geometry', 5),
            ('direction cosines', 5), ('direction ratios', 5),
            ('linear programming', 5), ('probability', 4), ('bayes theorem', 5),
            ('random variable', 5), ('binomial distribution', 5)
        ],
        'Biology': [
            ('biology', 3), ('living world', 4), ('biological classification', 5),
            ('five kingdom', 5), ('plant kingdom', 5), ('animal kingdom', 5),
            ('morphology', 4), ('anatomy', 4), ('flowering plants', 4),
            ('structural organisation', 5), ('cell', 4), ('cell theory', 5),
            ('cell organelles', 5), ('biomolecules', 4), ('cell cycle', 5),
            ('mitosis', 4), ('meiosis', 4), ('plant nutrition', 4),
            ('mineral nutrition', 5), ('photosynthesis', 5), ('respiration', 4),
            ('glycolysis', 5), ('krebs cycle', 5), ('plant growth', 4),
            ('plant hormones', 5), ('auxins', 5), ('human physiology', 5),
            ('digestion', 4), ('breathing', 4), ('body fluids', 5),
            ('circulation', 4), ('excretory system', 5), ('locomotion', 4),
            ('neural control', 5), ('chemical coordination', 5), ('reproduction', 4),
            ('sexual reproduction', 5), ('pollination', 4), ('fertilisation', 5),
            ('embryo development', 5), ('human reproduction', 5),
            ('gametogenesis', 5), ('menstrual cycle', 5), ('genetics', 5),
            ('inheritance', 5), ('mendel', 5), ('monohybrid', 5),
            ('dihybrid', 5), ('molecular basis', 5), ('dna', 4), ('rna', 4),
            ('dna replication', 5), ('transcription', 5), ('translation', 5),
            ('lac operon', 5), ('human genome', 5), ('evolution', 4),
            ('darwin', 4), ('natural selection', 5), ('human health', 4),
            ('immunity', 4), ('food production', 4), ('biotechnology', 5),
            ('recombinant dna', 5), ('pcr', 5), ('cloning', 4),
            ('organisms population', 5), ('ecosystem', 4), ('biodiversity', 4)
        ],
        'Computer Science': [
            ('computer science', 4), ('programming', 4), ('python', 4),
            ('data types', 4), ('control flow', 5), ('if else', 4),
            ('loops', 4), ('for loop', 5), ('while loop', 5),
            ('strings', 4), ('lists', 4), ('tuples', 4), ('dictionaries', 4),
            ('functions', 4), ('recursion', 5), ('modules', 4),
            ('file handling', 5), ('exception handling', 5), ('stack', 4),
            ('queue', 4), ('linked list', 5), ('trees', 4), ('graphs', 4),
            ('data structures', 5), ('algorithms', 4), ('searching', 4),
            ('sorting', 4), ('binary search', 5), ('merge sort', 5),
            ('quick sort', 5), ('time complexity', 5), ('space complexity', 5),
            ('big o', 5), ('sql', 5), ('mysql', 4), ('relational database', 5),
            ('primary key', 5), ('foreign key', 5), ('select', 4),
            ('join', 4), ('group by', 4), ('networking', 4), ('protocols', 4),
            ('ip address', 5), ('tcp/ip', 5), ('http', 4), ('dns', 4),
            ('topology', 4), ('lan', 4), ('wan', 4), ('network security', 5),
            ('firewall', 4), ('encryption', 4), ('malware', 4),
            ('digital footprint', 5)
        ],
        'English': [
            ('english', 3), ('literature', 4), ('prose', 4), ('poetry', 4),
            ('poem', 4), ('drama', 4), ('novel', 4), ('short story', 5),
            ('literary devices', 5), ('metaphor', 4), ('simile', 4),
            ('personification', 4), ('imagery', 4), ('symbolism', 4),
            ('irony', 4), ('theme', 4), ('character', 4), ('plot', 4),
            ('grammar', 4), ('composition', 4), ('essay', 4),
            ('letter writing', 5), ('notice', 4), ('report writing', 5),
            ('article writing', 5), ('speech', 4), ('debate', 4),
            ('reading comprehension', 5), ('note making', 5), ('vocabulary', 4),
            ('idioms', 4), ('synonyms', 4), ('antonyms', 4)
        ],
        'History': [
            ('history', 3), ('ancient india', 5), ('medieval india', 5),
            ('modern india', 5), ('colonial india', 5), ('independence', 5),
            ('freedom struggle', 5), ('national movement', 5), ('gandhi', 4),
            ('partition', 4), ('constitution', 4), ('world war', 5),
            ('industrial revolution', 5), ('french revolution', 5),
            ('russian revolution', 5), ('cold war', 5), ('nationalism', 5),
            ('harappan', 5), ('vedic', 5), ('mauryan', 5), ('mughal', 5),
            ('delhi sultanate', 5), ('british', 4), ('1857', 5)
        ],
        'Physical Education': [
            ('physical education', 4), ('pe', 4), ('sports', 4),
            ('yoga', 4), ('asanas', 5), ('pranayama', 5), ('fitness', 4),
            ('nutrition', 4), ('sports training', 5), ('warming up', 5),
            ('olympics', 4), ('biomechanics', 5), ('sports psychology', 5),
            ('sports sociology', 5), ('adventure sports', 5), ('first aid', 5),
            ('sports injuries', 5)
        ],
    }

    # Score each subject based on keyword matches with weights
    for subject, keywords in subject_keywords.items():
        score = 0
        for keyword, weight in keywords:
            if keyword.lower() in filename_lower:
                # Give more weight to longer, more specific keywords (phrase bonus)
                phrase_bonus = 1.5 if ' ' in keyword else 1.0
                score += weight * phrase_bonus
        if score > 0:
            subject_scores[subject] = score

    # Return the subject with highest score, or General if no matches
    if subject_scores:
        best_subject = max(subject_scores, key=subject_scores.get)
        best_score = subject_scores[best_subject]
        second_best_score = 0
        
        # Get second best score for comparison
        sorted_scores = sorted(subject_scores.values(), reverse=True)
        if len(sorted_scores) > 1:
            second_best_score = sorted_scores[1]

        # Calculate confidence score (how much better is the best vs second best)
        if second_best_score > 0:
            confidence = (best_score - second_best_score) / best_score
        else:
            confidence = 1.0

        # If confidence is too low (< 15%), return General
        if confidence < 0.15:
            return 'General'

        # Minimum score threshold to ensure meaningful classification
        if best_score < 3:
            return 'General'

        return best_subject

    return 'General'


def format_file_size(size_bytes):
    """Format file size in human-readable format"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{(size_bytes / 1024):.1f} KB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{(size_bytes / (1024 * 1024)):.1f} MB"
    return f"{(size_bytes / (1024 * 1024 * 1024)):.1f} GB"


@app.route('/api/circle/<circle_id>/files', methods=['GET'])
def get_circle_files_route(circle_id):
    """Get all files in a circle (excluding user's soft-deleted files)"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']

    # Get circle
    circle = get_circle(circle_id)
    if not circle:
        return jsonify({'success': False, 'message': 'Circle not found'}), 404

    # Check membership
    if not is_circle_member(circle_id, user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403

    if circle['type'] == 'btw':
        subjects = get_btw_subjects(circle_id, user_email)
        return jsonify({'success': True, 'type': 'btw', 'subjects': subjects})
    else:
        files = get_circle_files(circle_id, user_email=user_email)
        return jsonify({'success': True, 'type': 'vault', 'files': files})


@app.route('/api/file/<file_id>/delete', methods=['POST'])
def delete_file_route(file_id):
    """Delete a file from a circle with permission-based logic"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']

    # Get file from database
    file = get_file(file_id)
    if not file:
        return jsonify({'success': False, 'message': 'File not found'}), 404

    # Check membership
    if not is_circle_member(file['circle_id'], user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403

    # Delete using permission logic
    success, message, is_hard_delete = delete_file_db(file_id, user_email)
    
    if success and is_hard_delete:
        # Also delete physical file if hard delete
        file_path = get_file_path(app.config['UPLOAD_FOLDER'], file['stored_name'], file['circle_id'])
        delete_file(file_path)
    
    return jsonify({'success': success, 'message': message, 'is_hard_delete': is_hard_delete})


@app.route('/api/circles/<circle_id>/leave', methods=['POST'])
def leave_circle_route(circle_id):
    """Leave a circle (only non-creators can leave)"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']

    # Check membership
    if not is_circle_member(circle_id, user_email):
        return jsonify({'success': False, 'message': 'You are not a member of this circle'}), 403

    # Leave the circle
    success, message = leave_circle(circle_id, user_email)
    
    return jsonify({'success': success, 'message': message})


@app.route('/api/file/<file_id>/download', methods=['GET'])
def download_file(file_id):
    """Download a file from a circle"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']
    
    # Get file from database
    file = get_file(file_id)
    if not file:
        return jsonify({'success': False, 'message': 'File not found'}), 404
    
    # Check membership
    if not is_circle_member(file['circle_id'], user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    # Increment read count
    increment_file_read_count(file_id)
    
    file_path = get_file_path(app.config['UPLOAD_FOLDER'], file['stored_name'], file['circle_id'])
    if os.path.exists(file_path):
        return send_file(
            file_path,
            as_attachment=True,
            download_name=file['name']
        )
    else:
        return jsonify({'success': False, 'message': 'File not found on server'}), 404


@app.route('/api/file/<file_id>/view', methods=['GET'])
def view_file(file_id):
    """View/open a file in browser (for PDFs and images)"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_email = session['user_email']
    
    # Get file from database
    file = get_file(file_id)
    if not file:
        return jsonify({'success': False, 'message': 'File not found'}), 404
    
    # Check membership
    if not is_circle_member(file['circle_id'], user_email):
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    # Increment read count
    increment_file_read_count(file_id)
    
    file_path = get_file_path(app.config['UPLOAD_FOLDER'], file['stored_name'], file['circle_id'])
    if os.path.exists(file_path):
        # Determine MIME type based on extension
        mime_type = get_mime_type(file.get('ext', ''))
        return send_file(file_path, mimetype=mime_type, as_attachment=False)
    else:
        return jsonify({'success': False, 'message': 'File not found on server'}), 404

# ─── File Conversion Routes ───────────────────────────────────────────────────

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'txt', 'md', 'csv', 'docx', 'gif', 'bmp', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_ext(filename):
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''

@app.route('/api/convert', methods=['POST'])
def convert_file():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file uploaded'})
    
    file = request.files['file']
    target_format = request.form.get('target_format', '').lower()
    
    if not file.filename or not allowed_file(file.filename):
        return jsonify({'success': False, 'message': 'File type not supported'})
    
    src_ext = get_file_ext(file.filename)
    file_data = file.read()
    base_name = file.filename.rsplit('.', 1)[0]
    
    try:
        result_buffer, out_mime, out_ext = convert_file_logic(file_data, src_ext, target_format, base_name)
        return send_file(
            result_buffer,
            mimetype=out_mime,
            as_attachment=True,
            download_name=f"{base_name}_converted.{out_ext}"
        )
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Conversion failed: {str(e)}'})


def convert_file_logic(file_data, src_ext, target_format, base_name):
    """Core conversion logic. Returns (BytesIO buffer, mime_type, extension)."""
    
    image_types = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
    
    # ── Image → Image ──────────────────────────────────────────────────────
    if src_ext in image_types and target_format in image_types:
        img = Image.open(io.BytesIO(file_data))
        buf = io.BytesIO()
        fmt_map = {'jpg': 'JPEG', 'jpeg': 'JPEG', 'png': 'PNG', 'gif': 'GIF', 'bmp': 'BMP', 'webp': 'WEBP'}
        save_fmt = fmt_map.get(target_format, 'PNG')
        if save_fmt == 'JPEG' and img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        img.save(buf, format=save_fmt, quality=92)
        buf.seek(0)
        mime = 'image/jpeg' if target_format in ('jpg', 'jpeg') else f'image/{target_format}'
        return buf, mime, target_format
    
    # ── Image → PDF ────────────────────────────────────────────────────────
    if src_ext in image_types and target_format == 'pdf':
        img = Image.open(io.BytesIO(file_data))
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        buf = io.BytesIO()
        img.save(buf, format='PDF')
        buf.seek(0)
        return buf, 'application/pdf', 'pdf'
    
    # ── PDF → Images ───────────────────────────────────────────────────────
    if src_ext == 'pdf' and target_format in image_types:
        # Use pdfplumber + PIL to render each page as image
        # We'll extract text and create an image representation
        try:
            import pdfplumber as _pdfplumber
            with _pdfplumber.open(io.BytesIO(file_data)) as pdf:
                if len(pdf.pages) == 0:
                    raise ValueError("PDF has no pages")
                
                # Create a composite image of all pages
                page_images = []
                for page in pdf.pages[:10]:  # limit to 10 pages
                    img = page.to_image(resolution=150)
                    page_images.append(img.original)
                
                if len(page_images) == 1:
                    img = page_images[0]
                else:
                    total_h = sum(im.height for im in page_images)
                    max_w = max(im.width for im in page_images)
                    combined = Image.new('RGB', (max_w, total_h), 'white')
                    y = 0
                    for im in page_images:
                        combined.paste(im, (0, y))
                        y += im.height
                    img = combined
                
                if img.mode in ('RGBA', 'P') and target_format in ('jpg', 'jpeg'):
                    img = img.convert('RGB')
                
                buf = io.BytesIO()
                fmt_map = {'jpg': 'JPEG', 'jpeg': 'JPEG', 'png': 'PNG', 'gif': 'GIF', 'bmp': 'BMP', 'webp': 'WEBP'}
                img.save(buf, format=fmt_map.get(target_format, 'PNG'))
                buf.seek(0)
                mime = 'image/jpeg' if target_format in ('jpg', 'jpeg') else f'image/{target_format}'
                return buf, mime, target_format
        except Exception as e:
            raise ValueError(f"PDF to image conversion failed: {str(e)}")
    
    # ── TXT → PDF ──────────────────────────────────────────────────────────
    if src_ext == 'txt' and target_format == 'pdf':
        text = file_data.decode('utf-8', errors='replace')
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=72)
        styles = getSampleStyleSheet()
        body_style = ParagraphStyle(
            'Body', parent=styles['Normal'],
            fontSize=11, leading=16, fontName='Helvetica'
        )
        story = []
        for line in text.split('\n'):
            line = line.strip()
            if not line:
                story.append(Spacer(1, 6))
            else:
                story.append(Paragraph(line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'), body_style))
                story.append(Spacer(1, 4))
        if not story:
            story.append(Paragraph("(empty file)", body_style))
        doc.build(story)
        buf.seek(0)
        return buf, 'application/pdf', 'pdf'
    
    # ── MD → PDF ───────────────────────────────────────────────────────────
    if src_ext == 'md' and target_format == 'pdf':
        text = file_data.decode('utf-8', errors='replace')
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=72)
        styles = getSampleStyleSheet()
        story = []
        for line in text.split('\n'):
            stripped = line.strip()
            if stripped.startswith('# '):
                style = ParagraphStyle('H1', parent=styles['Heading1'], fontSize=20, leading=24)
                story.append(Paragraph(stripped[2:], style))
            elif stripped.startswith('## '):
                style = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=16, leading=20)
                story.append(Paragraph(stripped[3:], style))
            elif stripped.startswith('### '):
                style = ParagraphStyle('H3', parent=styles['Heading3'], fontSize=13, leading=18)
                story.append(Paragraph(stripped[4:], style))
            elif stripped == '':
                story.append(Spacer(1, 8))
            else:
                escaped = stripped.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(escaped, styles['Normal']))
                story.append(Spacer(1, 4))
        doc.build(story)
        buf.seek(0)
        return buf, 'application/pdf', 'pdf'
    
    # ── MD → TXT ───────────────────────────────────────────────────────────
    if src_ext == 'md' and target_format == 'txt':
        text = file_data.decode('utf-8', errors='replace')
        # Strip markdown syntax
        import re
        text = re.sub(r'#+\s', '', text)
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
        text = re.sub(r'\*(.*?)\*', r'\1', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        buf = io.BytesIO(text.encode('utf-8'))
        return buf, 'text/plain', 'txt'
    
    # ── PDF → TXT ──────────────────────────────────────────────────────────
    if src_ext == 'pdf' and target_format == 'txt':
        import pdfplumber as _pdfplumber
        with _pdfplumber.open(io.BytesIO(file_data)) as pdf:
            all_text = []
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ''
                all_text.append(f"--- Page {i+1} ---\n{text}\n")
        result = '\n'.join(all_text)
        buf = io.BytesIO(result.encode('utf-8'))
        return buf, 'text/plain', 'txt'
    
    # ── TXT → MD ───────────────────────────────────────────────────────────
    if src_ext == 'txt' and target_format == 'md':
        text = file_data.decode('utf-8', errors='replace')
        md_text = f"# {base_name}\n\n{text}"
        buf = io.BytesIO(md_text.encode('utf-8'))
        return buf, 'text/markdown', 'md'
    
    # ── CSV → PDF ──────────────────────────────────────────────────────────
    if src_ext == 'csv' and target_format == 'pdf':
        text = file_data.decode('utf-8', errors='replace')
        reader = csv.reader(io.StringIO(text))
        rows = list(reader)
        
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                rightMargin=36, leftMargin=36,
                                topMargin=72, bottomMargin=72)
        styles = getSampleStyleSheet()
        story = [Paragraph(base_name, styles['Title']), Spacer(1, 12)]
        
        if rows:
            # Build table
            col_count = max(len(r) for r in rows) if rows else 1
            col_width = (A4[0] - 72) / max(col_count, 1)
            
            table_data = []
            for row in rows[:200]:  # limit rows
                table_data.append([str(cell)[:40] for cell in row])
            
            if table_data:
                t = Table(table_data, colWidths=[col_width]*col_count)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#6C63FF')),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0,0), (-1,-1), 8),
                    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F5F5F5')]),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CCCCCC')),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('TOPPADDING', (0,0), (-1,-1), 4),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ]))
                story.append(t)
        
        doc.build(story)
        buf.seek(0)
        return buf, 'application/pdf', 'pdf'
    
    # ── CSV → TXT ──────────────────────────────────────────────────────────
    if src_ext == 'csv' and target_format == 'txt':
        text = file_data.decode('utf-8', errors='replace')
        reader = csv.reader(io.StringIO(text))
        lines = ['\t'.join(row) for row in reader]
        buf = io.BytesIO('\n'.join(lines).encode('utf-8'))
        return buf, 'text/plain', 'txt'
    
    # ── DOCX → TXT ─────────────────────────────────────────────────────────
    if src_ext == 'docx' and target_format == 'txt':
        doc = Document(io.BytesIO(file_data))
        text = '\n'.join([p.text for p in doc.paragraphs])
        buf = io.BytesIO(text.encode('utf-8'))
        return buf, 'text/plain', 'txt'
    
    # ── DOCX → PDF ─────────────────────────────────────────────────────────
    if src_ext == 'docx' and target_format == 'pdf':
        doc = Document(io.BytesIO(file_data))
        paragraphs_text = [p.text for p in doc.paragraphs]
        
        buf = io.BytesIO()
        doc_pdf = SimpleDocTemplate(buf, pagesize=A4, rightMargin=72, leftMargin=72,
                                    topMargin=72, bottomMargin=72)
        styles = getSampleStyleSheet()
        story = [Paragraph(base_name, styles['Title']), Spacer(1, 16)]
        
        for text in paragraphs_text:
            if text.strip():
                escaped = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(escaped, styles['Normal']))
                story.append(Spacer(1, 6))
        
        doc_pdf.build(story)
        buf.seek(0)
        return buf, 'application/pdf', 'pdf'
    
    # ── TXT → DOCX ─────────────────────────────────────────────────────────
    if src_ext == 'txt' and target_format == 'docx':
        text = file_data.decode('utf-8', errors='replace')
        doc = Document()
        doc.add_heading(base_name, 0)
        for line in text.split('\n'):
            doc.add_paragraph(line)
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        return buf, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'docx'
    
    # ── PDF → MD ───────────────────────────────────────────────────────────
    if src_ext == 'pdf' and target_format == 'md':
        import pdfplumber as _pdfplumber
        with _pdfplumber.open(io.BytesIO(file_data)) as pdf:
            md_parts = [f"# {base_name}\n"]
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ''
                md_parts.append(f"\n## Page {i+1}\n\n{text}\n")
        result = '\n'.join(md_parts)
        buf = io.BytesIO(result.encode('utf-8'))
        return buf, 'text/markdown', 'md'
    
    raise ValueError(f"Conversion from .{src_ext} to .{target_format} is not supported yet.")


@app.route('/api/convert/formats', methods=['GET'])
def get_supported_formats():
    """Return supported conversion pairs."""
    supported = {
        'pdf':  ['png', 'jpg', 'txt', 'md'],
        'png':  ['jpg', 'jpeg', 'pdf', 'gif', 'bmp', 'webp'],
        'jpg':  ['png', 'pdf', 'gif', 'bmp', 'webp'],
        'jpeg': ['png', 'pdf', 'gif', 'bmp', 'webp'],
        'gif':  ['png', 'jpg', 'pdf', 'bmp', 'webp'],
        'bmp':  ['png', 'jpg', 'pdf', 'gif', 'webp'],
        'webp': ['png', 'jpg', 'pdf', 'gif', 'bmp'],
        'txt':  ['pdf', 'md', 'docx'],
        'md':   ['pdf', 'txt'],
        'csv':  ['pdf', 'txt'],
        'docx': ['pdf', 'txt'],
    }
    return jsonify({'success': True, 'formats': supported})


if __name__ == '__main__':
    # Get host and port from environment variables
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV', 'production') != 'production'
    
    print(f"Starting FriendShare on {host}:{port}")
    print(f"Environment: {'Development' if debug else 'Production'}")
    
    app.run(debug=debug, host=host, port=port)
