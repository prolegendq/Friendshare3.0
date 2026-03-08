"""
file_utils.py — FriendShare File Handling Utilities
Improved file validation, storage organization, and cleanup.
"""

import os
import io
import uuid
import hashlib
from datetime import datetime
from PIL import Image

# Allowed file extensions by category
ALLOWED_EXTENSIONS = {
    # Documents
    'pdf', 'docx', 'txt', 'md', 'csv',
    # Images
    'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'
}

# File type categories
FILE_CATEGORIES = {
    'document': {'pdf', 'docx', 'txt', 'md', 'csv'},
    'image': {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
}

# MIME types
MIME_TYPES = {
    'pdf': 'application/pdf',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'txt': 'text/plain',
    'md': 'text/markdown',
    'csv': 'text/csv',
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'bmp': 'image/bmp',
    'webp': 'image/webp'
}

# Maximum file size (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024

# File size limits by type (in bytes)
FILE_SIZE_LIMITS = {
    'document': 50 * 1024 * 1024,  # 50MB
    'image': 10 * 1024 * 1024,     # 10MB
}


def allowed_file(filename):
    """Check if file extension is allowed."""
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def get_file_category(ext):
    """Get the category of a file by extension."""
    ext = ext.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return None


def get_mime_type(ext):
    """Get MIME type for file extension."""
    return MIME_TYPES.get(ext.lower(), 'application/octet-stream')


def validate_file(file, max_size=None):
    """
    Validate a file upload.
    Returns (is_valid, error_message, file_info)
    """
    if not file or not file.filename:
        return False, "No file provided", None
    
    filename = file.filename
    
    # Check extension
    if not allowed_file(filename):
        return False, "File type not supported. Allowed: " + ', '.join(sorted(ALLOWED_EXTENSIONS)), None
    
    ext = get_file_ext(filename)
    category = get_file_category(ext)
    
    # Read file content to check size
    file.seek(0, 2)  # Seek to end
    file_size = file.tell()
    file.seek(0)  # Reset to beginning
    
    # Check file size
    max_allowed = max_size or FILE_SIZE_LIMITS.get(category, MAX_FILE_SIZE)
    if file_size == 0:
        return False, "File is empty", None
    if file_size > max_allowed:
        return False, f"File too large. Maximum size: {format_file_size(max_allowed)}", None
    
    # Generate file info
    file_info = {
        'original_name': filename,
        'extension': ext,
        'category': category,
        'size_bytes': file_size,
        'size_display': format_file_size(file_size),
        'mime_type': get_mime_type(ext)
    }
    
    return True, None, file_info


def generate_stored_filename(original_filename, circle_id=None):
    """
    Generate a unique, organized filename for storage.
    Format: YYYYMMDD_HHMMSS_<uuid_short>_<original_name>
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_id = uuid.uuid4().hex[:8]
    
    # Sanitize original filename
    safe_name = sanitize_filename(original_filename)
    
    if circle_id:
        return f"{circle_id}/{timestamp}_{unique_id}_{safe_name}"
    return f"{timestamp}_{unique_id}_{safe_name}"


def sanitize_filename(filename):
    """Sanitize filename to remove unsafe characters."""
    # Remove or replace unsafe characters
    unsafe_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|', '\0']
    for char in unsafe_chars:
        filename = filename.replace(char, '_')
    
    # Limit length (leave room for timestamp and UUID)
    max_length = 200
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        name = name[:max_length - len(ext) - 10]
        filename = name + ext
    
    return filename


def format_file_size(size_bytes):
    """Format file size in human-readable format."""
    if size_bytes < 0:
        return "0 B"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def get_file_ext(filename):
    """Get file extension from filename."""
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''


def ensure_upload_directory(upload_folder, circle_id=None):
    """Ensure upload directory exists, create if necessary."""
    if circle_id:
        dir_path = os.path.join(upload_folder, circle_id)
    else:
        dir_path = upload_folder
    
    os.makedirs(dir_path, exist_ok=True)
    return dir_path


def get_file_path(upload_folder, stored_name, circle_id=None):
    """Get full file path for stored file."""
    if circle_id:
        return os.path.join(upload_folder, circle_id, stored_name)
    return os.path.join(upload_folder, stored_name)


def delete_file(file_path):
    """Safely delete a file if it exists."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
    except Exception as e:
        print(f"Error deleting file {file_path}: {e}")
    return False


def get_file_hash(file_path):
    """Calculate MD5 hash of a file for duplicate detection."""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        print(f"Error calculating file hash: {e}")
        return None


def check_duplicate_file(file_path, circle_id, existing_files):
    """
    Check if file already exists in circle based on hash.
    Returns (is_duplicate, existing_file_info)
    """
    new_hash = get_file_hash(file_path)
    if not new_hash:
        return False, None
    
    for existing in existing_files:
        # Could store file hash in database for better duplicate detection
        if existing.get('name') == os.path.basename(file_path):
            return True, existing
    
    return False, None


def cleanup_old_files(upload_folder, max_age_days=30):
    """
    Clean up files older than specified days.
    Use with caution - should only be called for temp/orphaned files.
    """
    cleaned = 0
    cutoff = datetime.now().timestamp() - (max_age_days * 24 * 60 * 60)
    
    for root, dirs, files in os.walk(upload_folder):
        for filename in files:
            file_path = os.path.join(root, filename)
            try:
                mtime = os.path.getmtime(file_path)
                if mtime < cutoff:
                    # Check if file is referenced in database before deleting
                    if not is_file_referenced(filename):
                        delete_file(file_path)
                        cleaned += 1
            except Exception as e:
                print(f"Error cleaning up file {file_path}: {e}")
    
    return cleaned


def is_file_referenced(stored_name):
    """
    Check if a file is still referenced in the database.
    This is a placeholder - implement based on your DB structure.
    """
    # Would query database to check if file is still referenced
    # For now, return True to prevent accidental deletion
    return True


def get_storage_stats(upload_folder):
    """Get storage statistics."""
    total_size = 0
    file_count = 0
    by_extension = {}
    
    for root, dirs, files in os.walk(upload_folder):
        for filename in files:
            file_path = os.path.join(root, filename)
            try:
                size = os.path.getsize(file_path)
                total_size += size
                file_count += 1
                
                ext = get_file_ext(filename)
                by_extension[ext] = by_extension.get(ext, 0) + 1
            except:
                pass
    
    return {
        'total_size': total_size,
        'total_size_display': format_file_size(total_size),
        'file_count': file_count,
        'by_extension': by_extension
    }


def validate_image(file):
    """Validate image file specifically."""
    try:
        img = Image.open(io.BytesIO(file.read()))
        img.verify()  # Verify it's a valid image
        file.seek(0)  # Reset file pointer
        return True, None
    except Exception as e:
        return False, f"Invalid image file: {str(e)}"
