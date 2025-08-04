
#!/usr/bin/env python
"""
Quick teacher creation script
Usage: python quick_teacher.py username password
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'teacher_portal.settings')
django.setup()

from portal.models import Teacher
from portal.utils import AuthManager

def create_teacher(username, password):
    """Create a single teacher with given credentials"""
    
    # Basic validation
    if len(username) < 3:
        print(f"Username '{username}' too short (min 3 chars)")
        return False
    
    if len(password) < 4:
        print(f"Password too short (min 4 chars)")
        return False
    
    # Check if exists
    if Teacher.objects.filter(username=username).exists():
        print(f"Teacher '{username}' already exists!")
        return False
    
    try:
        # Hash password
        salt, password_hash = AuthManager.hash_password(password)
        
        if not salt or not password_hash:
            print(" Password hashing failed!")
            return False
        
        # Create teacher
        teacher = Teacher.objects.create(
            username=username,
            salt=salt,
            password_hash=password_hash
        )
        
        print(f"Teacher '{username}' created successfully! (ID: {teacher.id})")
        return True
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python quick_teacher.py <username> <password>")
        print("Example: python quick_teacher.py admin mypassword123")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    create_teacher(username, password)