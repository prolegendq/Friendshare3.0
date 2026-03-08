"""
database.py — FriendShare SQLite Database Layer
Handles all database operations for users, circles, files, and friends.
"""

import sqlite3
import os
import json
import random
import string
from datetime import datetime, timedelta

DATABASE_PATH = 'friendshare.db'

def get_db_connection():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    """Initialize the database with all required tables."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            avatar TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Friends table (many-to-many relationship)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS friends (
            user_email TEXT NOT NULL,
            friend_email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_email, friend_email),
            FOREIGN KEY (user_email) REFERENCES users(email) ON DELETE CASCADE,
            FOREIGN KEY (friend_email) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')

    # Friend requests table (pending requests)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS friend_requests (
            id TEXT PRIMARY KEY,
            sender_email TEXT NOT NULL,
            receiver_email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (sender_email) REFERENCES users(email) ON DELETE CASCADE,
            FOREIGN KEY (receiver_email) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')
    
    # Circles table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS circles (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'vault',
            invite_code TEXT UNIQUE NOT NULL,
            color TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by TEXT NOT NULL,
            FOREIGN KEY (created_by) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')
    
    # Circle members table (many-to-many relationship)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS circle_members (
            circle_id TEXT NOT NULL,
            user_email TEXT NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (circle_id, user_email),
            FOREIGN KEY (circle_id) REFERENCES circles(id) ON DELETE CASCADE,
            FOREIGN KEY (user_email) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')
    
    # Files table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id TEXT PRIMARY KEY,
            circle_id TEXT NOT NULL,
            name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            size_display TEXT NOT NULL,
            ext TEXT NOT NULL,
            subject TEXT,
            uploaded_by TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            read_count INTEGER DEFAULT 0,
            FOREIGN KEY (circle_id) REFERENCES circles(id) ON DELETE CASCADE,
            FOREIGN KEY (uploaded_by) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')
    
    # OTP store table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS otp_store (
            email TEXT PRIMARY KEY,
            otp TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Deleted files table (for soft deletes by non-uploaders)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS deleted_files (
            file_id TEXT NOT NULL,
            user_email TEXT NOT NULL,
            deleted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (file_id, user_email),
            FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE,
            FOREIGN KEY (user_email) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')

    # Lockers table (markdown folders for organizing files)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lockers (
            id TEXT PRIMARY KEY,
            circle_id TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            subject TEXT,
            color TEXT NOT NULL,
            created_by TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (circle_id) REFERENCES circles(id) ON DELETE CASCADE,
            FOREIGN KEY (created_by) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')

    # Update files table to add locker_id column (if not exists)
    try:
        cursor.execute('ALTER TABLE files ADD COLUMN locker_id TEXT REFERENCES lockers(id) ON DELETE CASCADE')
    except sqlite3.OperationalError:
        # Column already exists, skip
        pass

    # Create indexes for better query performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_files_circle ON files(circle_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_files_subject ON files(subject)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_files_locker ON files(locker_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_circle_members ON circle_members(user_email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_friends ON friends(user_email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_deleted_files ON deleted_files(user_email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_lockers_circle ON lockers(circle_id)')
    
    conn.commit()
    conn.close()
    
    # Seed initial data if empty
    seed_initial_data()

def seed_initial_data():
    """Seed initial demo data if database is empty."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if we already have data
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] > 0:
        conn.close()
        return
    
    # Create demo user
    demo_user = {
        'id': 'u1',
        'name': 'Alex Rivera',
        'email': 'demo@friendshare.app',
        'avatar': 'AR'
    }
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, name, email, avatar)
        VALUES (?, ?, ?, ?)
    ''', (demo_user['id'], demo_user['name'], demo_user['email'], demo_user['avatar']))
    
    # Create demo circles
    demo_circles = [
        {
            'id': 'c1',
            'name': 'CS Study Vault',
            'type': 'vault',
            'invite_code': 'CSSTD-X91',
            'color': '#6C63FF',
            'description': 'Computer Science resources & notes',
            'created_by': 'demo@friendshare.app'
        },
        {
            'id': 'c2',
            'name': 'JEE Prep BTW',
            'type': 'btw',
            'invite_code': 'JEE24-BTW',
            'color': '#FF6B6B',
            'description': 'JEE 2025 study materials',
            'created_by': 'demo@friendshare.app'
        },
        {
            'id': 'c3',
            'name': 'Design Resources',
            'type': 'vault',
            'invite_code': 'DSGN-K44',
            'color': '#43E97B',
            'description': 'UI/UX design assets and references',
            'created_by': 'demo@friendshare.app'
        }
    ]
    
    for circle in demo_circles:
        cursor.execute('''
            INSERT OR IGNORE INTO circles (id, name, type, invite_code, color, description, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (circle['id'], circle['name'], circle['type'], circle['invite_code'], 
              circle['color'], circle['description'], circle['created_by']))
    
    # Add demo user to all circles
    for circle in demo_circles:
        cursor.execute('''
            INSERT OR IGNORE INTO circle_members (circle_id, user_email)
            VALUES (?, ?)
        ''', (circle['id'], demo_user['email']))
    
    # Add demo friends
    demo_friends = ['jane@example.com', 'mark@example.com']
    for friend_email in demo_friends:
        # Create friend user if not exists
        friend_avatar = ''.join([w[0].upper() for w in friend_email.split('@')[0].split('.')[:2]])
        cursor.execute('''
            INSERT OR IGNORE INTO users (id, name, email, avatar)
            VALUES (?, ?, ?, ?)
        ''', (f'u_{friend_email}', friend_email.split('@')[0].title(), friend_email, friend_avatar))
        
        # Add friendship
        cursor.execute('''
            INSERT OR IGNORE INTO friends (user_email, friend_email)
            VALUES (?, ?)
        ''', (demo_user['email'], friend_email))
    
    # Add sample files to JEE Prep BTW circle
    sample_files = [
        {'id': 'f1', 'name': 'Mechanics Notes.pdf', 'subject': 'Physics', 'size': 2516582, 'ext': 'pdf'},
        {'id': 'f2', 'name': 'Electrostatics.pdf', 'subject': 'Physics', 'size': 1887436, 'ext': 'pdf'},
        {'id': 'f3', 'name': 'Organic Chemistry.pdf', 'subject': 'Chemistry', 'size': 3250585, 'ext': 'pdf'},
        {'id': 'f4', 'name': 'p-Block Elements.pdf', 'subject': 'Chemistry', 'size': 1258291, 'ext': 'pdf'},
        {'id': 'f5', 'name': 'Calculus Revision.pdf', 'subject': 'Mathematics', 'size': 2831155, 'ext': 'pdf'},
        {'id': 'f6', 'name': 'Probability.pdf', 'subject': 'Mathematics', 'size': 943718, 'ext': 'pdf'}
    ]
    
    for file in sample_files:
        cursor.execute('''
            INSERT OR IGNORE INTO files (id, circle_id, name, stored_name, size_bytes, size_display, ext, subject, uploaded_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (file['id'], 'c2', file['name'], f'demo_{file["name"]}', 
              file['size'], format_file_size(file['size']), file['ext'], 
              file['subject'], 'demo@friendshare.app'))
    
    conn.commit()
    conn.close()

def format_file_size(size_bytes):
    """Format file size in human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"

# ─── User Operations ──────────────────────────────────────────────────────────

def get_user(email):
    """Get user by email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None

def create_user(name, email):
    """Create a new user."""
    avatar = ''.join([w[0].upper() for w in name.split()[:2]])
    user_id = f"u{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO users (id, name, email, avatar)
        VALUES (?, ?, ?, ?)
    ''', (user_id, name, email, avatar))
    conn.commit()
    conn.close()
    
    return get_user(email)

def get_user_friends(email):
    """Get all friends for a user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.* FROM users u
        JOIN friends f ON u.email = f.friend_email
        WHERE f.user_email = ?
    ''', (email,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def add_friend(user_email, friend_email):
    """Add a friend for a user (mutual friendship)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Add both directions for mutual friendship
        cursor.execute('''
            INSERT INTO friends (user_email, friend_email)
            VALUES (?, ?)
        ''', (user_email, friend_email))
        cursor.execute('''
            INSERT INTO friends (user_email, friend_email)
            VALUES (?, ?)
        ''', (friend_email, user_email))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

# ─── Friend Request Operations ────────────────────────────────────────────────

def create_friend_request(sender_email, receiver_email):
    """Create a friend request."""
    from datetime import datetime
    request_id = f"fr{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO friend_requests (id, sender_email, receiver_email, status)
            VALUES (?, ?, ?, 'pending')
        ''', (request_id, sender_email, receiver_email))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_pending_friend_requests(email):
    """Get pending friend requests for a user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT fr.*, u.name as sender_name, u.avatar as sender_avatar
        FROM friend_requests fr
        JOIN users u ON fr.sender_email = u.email
        WHERE fr.receiver_email = ? AND fr.status = 'pending'
        ORDER BY fr.created_at DESC
    ''', (email,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def accept_friend_request(request_id):
    """Accept a friend request."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get the request
    cursor.execute('SELECT * FROM friend_requests WHERE id = ?', (request_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return False, "Request not found"
    
    if row['status'] != 'pending':
        conn.close()
        return False, "Request already processed"
    
    sender_email = row['sender_email']
    receiver_email = row['receiver_email']
    
    try:
        # Add mutual friendship
        cursor.execute('''
            INSERT INTO friends (user_email, friend_email)
            VALUES (?, ?)
        ''', (sender_email, receiver_email))
        cursor.execute('''
            INSERT INTO friends (user_email, friend_email)
            VALUES (?, ?)
        ''', (receiver_email, sender_email))
        
        # Update request status
        cursor.execute('''
            UPDATE friend_requests SET status = 'accepted' WHERE id = ?
        ''', (request_id,))
        
        conn.commit()
        conn.close()
        return True, "Friend request accepted"
    except sqlite3.IntegrityError:
        # Friendship already exists
        conn.close()
        return False, "Already friends"

def decline_friend_request(request_id):
    """Decline a friend request."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE friend_requests SET status = 'declined' WHERE id = ?
    ''', (request_id,))
    conn.commit()
    conn.close()
    return True

def has_pending_request(sender_email, receiver_email):
    """Check if there's already a pending request between users."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT COUNT(*) FROM friend_requests
        WHERE ((sender_email = ? AND receiver_email = ?)
           OR (sender_email = ? AND receiver_email = ?))
        AND status = 'pending'
    ''', (sender_email, receiver_email, receiver_email, sender_email))
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

# ─── Circle Operations ────────────────────────────────────────────────────────

def get_user_circles(email):
    """Get all circles a user is a member of."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.*, 
               (SELECT COUNT(*) FROM circle_members WHERE circle_id = c.id) as members_count,
               (SELECT COUNT(*) FROM files WHERE circle_id = c.id) as files_count
        FROM circles c
        JOIN circle_members cm ON c.id = cm.circle_id
        WHERE cm.user_email = ?
    ''', (email,))
    rows = cursor.fetchall()
    conn.close()
    
    circles = []
    for row in rows:
        circle = dict(row)
        circle['members'] = circle['members_count']
        circle['files'] = circle['files_count']
        del circle['members_count']
        del circle['files_count']
        circles.append(circle)
    
    return circles

def get_circle(circle_id):
    """Get a circle by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.*, 
               (SELECT COUNT(*) FROM circle_members WHERE circle_id = c.id) as members_count,
               (SELECT COUNT(*) FROM files WHERE circle_id = c.id) as files_count
        FROM circles c
        WHERE c.id = ?
    ''', (circle_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        circle = dict(row)
        circle['members'] = circle['members_count']
        circle['files'] = circle['files_count']
        del circle['members_count']
        del circle['files_count']
        return circle
    return None

def get_circle_by_invite_code(invite_code):
    """Get a circle by invite code."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM circles WHERE invite_code = ?', (invite_code,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def create_circle(name, circle_type, description, created_by):
    """Create a new circle."""
    invite_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) + \
                  '-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=3))
    colors_list = ["#6C63FF", "#FF6B6B", "#43E97B", "#F7971E", "#4FACFE", "#FA709A"]
    color = random.choice(colors_list)
    circle_id = f"c{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO circles (id, name, type, invite_code, color, description, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (circle_id, name, circle_type, invite_code, color, description, created_by))
    
    # Add creator as member
    cursor.execute('''
        INSERT INTO circle_members (circle_id, user_email)
        VALUES (?, ?)
    ''', (circle_id, created_by))
    
    conn.commit()
    conn.close()
    
    return get_circle(circle_id)

def join_circle(circle_id, user_email):
    """Add a user to a circle."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO circle_members (circle_id, user_email)
            VALUES (?, ?)
        ''', (circle_id, user_email))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def is_circle_member(circle_id, user_email):
    """Check if user is a member of a circle."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT COUNT(*) FROM circle_members
        WHERE circle_id = ? AND user_email = ?
    ''', (circle_id, user_email))
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def get_circle_members(circle_id):
    """Get all members of a circle."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.* FROM users u
        JOIN circle_members cm ON u.email = cm.user_email
        WHERE cm.circle_id = ?
    ''', (circle_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# ─── File Operations ──────────────────────────────────────────────────────────

def get_circle_files(circle_id, subject=None, user_email=None):
    """Get all files in a circle (excluding locker files and user's soft-deleted files)."""
    conn = get_db_connection()
    cursor = conn.cursor()

    if subject:
        if user_email:
            cursor.execute('''
                SELECT f.* FROM files f
                LEFT JOIN deleted_files df ON f.id = df.file_id AND df.user_email = ?
                WHERE f.circle_id = ? AND f.subject = ? AND f.locker_id IS NULL AND df.file_id IS NULL
                ORDER BY f.uploaded_at DESC
            ''', (user_email, circle_id, subject))
        else:
            cursor.execute('''
                SELECT * FROM files
                WHERE circle_id = ? AND subject = ? AND locker_id IS NULL
                ORDER BY uploaded_at DESC
            ''', (circle_id, subject))
    else:
        if user_email:
            cursor.execute('''
                SELECT f.* FROM files f
                LEFT JOIN deleted_files df ON f.id = df.file_id AND df.user_email = ?
                WHERE f.circle_id = ? AND f.locker_id IS NULL AND df.file_id IS NULL
                ORDER BY f.uploaded_at DESC
            ''', (user_email, circle_id))
        else:
            cursor.execute('''
                SELECT * FROM files
                WHERE circle_id = ? AND locker_id IS NULL
                ORDER BY f.uploaded_at DESC
            ''', (circle_id,))

    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_file(file_id):
    """Get a file by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM files WHERE id = ?', (file_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_file(file_id, circle_id, name, stored_name, size_bytes, ext, subject, uploaded_by, locker_id=None):
    """Add a file to a circle (optionally to a locker)."""
    size_display = format_file_size(size_bytes)

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO files (id, circle_id, name, stored_name, size_bytes, size_display, ext, subject, uploaded_by, locker_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (file_id, circle_id, name, stored_name, size_bytes, size_display, ext, subject, uploaded_by, locker_id))
    conn.commit()
    conn.close()

    return get_file(file_id)

def increment_file_read_count(file_id):
    """Increment the read count for a file."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE files SET read_count = read_count + 1 WHERE id = ?
    ''', (file_id,))
    conn.commit()
    conn.close()

def get_week_highlights(user_email):
    """Get the most-read files from user's circles in the past 7 days."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    seven_days_ago = (datetime.now() - timedelta(days=7)).isoformat()
    
    cursor.execute('''
        SELECT f.*, c.name as circle_name
        FROM files f
        JOIN circles c ON f.circle_id = c.id
        JOIN circle_members cm ON c.id = cm.circle_id
        WHERE cm.user_email = ? AND f.uploaded_at >= ?
        ORDER BY f.read_count DESC
        LIMIT 10
    ''', (user_email, seven_days_ago))
    
    rows = cursor.fetchall()
    conn.close()
    
    highlights = []
    for row in rows:
        file_data = dict(row)
        highlights.append({
            'title': file_data['name'],
            'circle': file_data['circle_name'],
            'reads': file_data['read_count'],
            'size': file_data['size_display']
        })
    
    return highlights

def get_btw_subjects(circle_id, user_email=None):
    """Get all subjects and their files for a BTW circle (excluding locker files and user's soft-deleted files)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT DISTINCT subject FROM files
        WHERE circle_id = ? AND subject IS NOT NULL AND locker_id IS NULL
        ORDER BY subject
    ''', (circle_id,))

    subjects = [row['subject'] for row in cursor.fetchall()]

    result = {}
    for subject in subjects:
        if user_email:
            cursor.execute('''
                SELECT f.* FROM files f
                LEFT JOIN deleted_files df ON f.id = df.file_id AND df.user_email = ?
                WHERE f.circle_id = ? AND f.subject = ? AND f.locker_id IS NULL AND df.file_id IS NULL
                ORDER BY f.uploaded_at DESC
            ''', (user_email, circle_id, subject))
        else:
            cursor.execute('''
                SELECT * FROM files
                WHERE circle_id = ? AND subject = ? AND locker_id IS NULL
                ORDER BY uploaded_at DESC
            ''', (circle_id, subject))
        result[subject] = [dict(row) for row in cursor.fetchall()]

    conn.close()
    return result

# ─── OTP Operations ───────────────────────────────────────────────────────────

def store_otp(email, otp):
    """Store OTP for email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO otp_store (email, otp, created_at)
        VALUES (?, ?, ?)
    ''', (email, otp, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_otp(email):
    """Get OTP for email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT otp FROM otp_store WHERE email = ?', (email,))
    row = cursor.fetchone()
    conn.close()
    return row['otp'] if row else None

def delete_otp(email):
    """Delete OTP after successful verification."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM otp_store WHERE email = ?', (email,))
    conn.commit()
    conn.close()

# ─── Locker Operations ────────────────────────────────────────────────────────

def create_locker(circle_id, name, description, subject, created_by, color=None):
    """Create a new locker in a circle."""
    import random
    locker_id = f"l{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    colors_list = ["#6C63FF", "#FF6B6B", "#43E97B", "#F7971E", "#4FACFE", "#FA709A", "#A18CD1", "#FDB99B"]
    locker_color = color or random.choice(colors_list)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO lockers (id, circle_id, name, description, subject, color, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (locker_id, circle_id, name, description, subject, locker_color, created_by))
    conn.commit()
    conn.close()
    
    return get_locker(locker_id)


def get_locker(locker_id):
    """Get a locker by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT l.*, 
               (SELECT COUNT(*) FROM files WHERE locker_id = l.id) as files_count
        FROM lockers l
        WHERE l.id = ?
    ''', (locker_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        locker = dict(row)
        locker['files'] = locker['files_count']
        del locker['files_count']
        return locker
    return None


def get_lockers_for_circle(circle_id, subject=None):
    """Get all lockers in a circle, optionally filtered by subject."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if subject:
        cursor.execute('''
            SELECT l.*, 
                   (SELECT COUNT(*) FROM files WHERE locker_id = l.id) as files_count
            FROM lockers l
            WHERE l.circle_id = ? AND (l.subject = ? OR l.subject IS NULL)
            ORDER BY l.created_at DESC
        ''', (circle_id, subject))
    else:
        cursor.execute('''
            SELECT l.*, 
                   (SELECT COUNT(*) FROM files WHERE locker_id = l.id) as files_count
            FROM lockers l
            WHERE l.circle_id = ?
            ORDER BY l.created_at DESC
        ''', (circle_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    lockers = []
    for row in rows:
        locker = dict(row)
        locker['files'] = locker['files_count']
        del locker['files_count']
        lockers.append(locker)
    
    return lockers


def get_locker_files(locker_id, user_email=None):
    """Get all files in a locker, excluding user's soft-deleted files."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if user_email:
        cursor.execute('''
            SELECT f.* FROM files f
            LEFT JOIN deleted_files df ON f.id = df.file_id AND df.user_email = ?
            WHERE f.locker_id = ? AND df.file_id IS NULL
            ORDER BY f.uploaded_at DESC
        ''', (user_email, locker_id))
    else:
        cursor.execute('''
            SELECT * FROM files
            WHERE locker_id = ?
            ORDER BY uploaded_at DESC
        ''', (locker_id,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_locker(locker_id, name=None, description=None, subject=None):
    """Update locker details."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    updates = []
    values = []
    
    if name is not None:
        updates.append('name = ?')
        values.append(name)
    if description is not None:
        updates.append('description = ?')
        values.append(description)
    if subject is not None:
        updates.append('subject = ?')
        values.append(subject)
    
    if updates:
        values.extend([locker_id])
        cursor.execute(f'''
            UPDATE lockers SET {', '.join(updates)}
            WHERE id = ?
        ''', values)
        conn.commit()
    
    conn.close()
    return get_locker(locker_id)


def delete_locker(locker_id, user_email):
    """Delete a locker (only creator can delete)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT created_by FROM lockers WHERE id = ?', (locker_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return False, "Locker not found"
    
    if row['created_by'] != user_email:
        conn.close()
        return False, "Only the creator can delete this locker"
    
    cursor.execute('DELETE FROM lockers WHERE id = ?', (locker_id,))
    conn.commit()
    conn.close()
    return True, "Locker deleted successfully"


# ─── File Deletion with Permissions ──────────────────────────────────────────

def delete_file_db(file_id, user_email):
    """
    Delete a file with permission logic:
    - If uploader deletes: delete for all members (hard delete)
    - If other member deletes: soft delete (add to deleted_files table)
    Returns: (success, message, is_hard_delete)
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get file info
    cursor.execute('SELECT * FROM files WHERE id = ?', (file_id,))
    file = cursor.fetchone()
    
    if not file:
        conn.close()
        return False, "File not found", False
    
    uploaded_by = file['uploaded_by']
    
    # Check if user is the uploader
    if user_email == uploaded_by:
        # Hard delete - remove from database entirely
        cursor.execute('DELETE FROM files WHERE id = ?', (file_id,))
        conn.commit()
        conn.close()
        return True, "File deleted for all members", True
    else:
        # Soft delete - add to deleted_files table
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO deleted_files (file_id, user_email, deleted_at)
                VALUES (?, ?, ?)
            ''', (file_id, user_email, datetime.now().isoformat()))
            conn.commit()
            conn.close()
            return True, "File removed from your view", False
        except sqlite3.IntegrityError:
            conn.close()
            return False, "Failed to delete file", False


def get_deleted_files_for_user(circle_id, user_email):
    """Get list of file IDs that a user has deleted (soft deleted) in a circle."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT df.file_id FROM deleted_files df
        JOIN files f ON df.file_id = f.id
        WHERE df.user_email = ? AND f.circle_id = ?
    ''', (user_email, circle_id))
    rows = cursor.fetchall()
    conn.close()
    return [row['file_id'] for row in rows]


def remove_deleted_file_for_user(file_id, user_email):
    """Remove a soft delete (undelete) for a user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM deleted_files WHERE file_id = ? AND user_email = ?', (file_id, user_email))
    conn.commit()
    conn.close()


# ─── Leave Circle ────────────────────────────────────────────────────────────

def leave_circle(circle_id, user_email):
    """Remove a user from a circle."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if user is the creator
    cursor.execute('SELECT created_by FROM circles WHERE id = ?', (circle_id,))
    circle = cursor.fetchone()
    
    if not circle:
        conn.close()
        return False, "Circle not found"
    
    if circle['created_by'] == user_email:
        conn.close()
        return False, "Creator cannot leave the circle. Transfer ownership or delete the circle."
    
    try:
        cursor.execute('DELETE FROM circle_members WHERE circle_id = ? AND user_email = ?', 
                      (circle_id, user_email))
        conn.commit()
        conn.close()
        return True, "Successfully left the circle"
    except sqlite3.Error as e:
        conn.close()
        return False, f"Failed to leave circle: {str(e)}"


# Initialize database when module is imported
if not os.path.exists(DATABASE_PATH):
    init_db()
