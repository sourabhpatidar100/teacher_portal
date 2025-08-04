from portal.global_var import (
    SESSION_COOKIE_NAME,
    SESSION_DURATION_MINUTES,
    LOGIN_ATTEMPTS,
    MAX_ATTEMPTS,
    BLOCK_WINDOW_SECONDS
)
from portal.models import Session, AuditLog
import os
import hashlib
import secrets
import hmac
from datetime import timedelta
from django.utils import timezone
import logging

logger = logging.getLogger("portal")

class AuthManager:
    @staticmethod
    def is_blocked(key):
        try:
            # Get login attempt info for this user
            entry = LOGIN_ATTEMPTS.get(key)
            if not entry:
                return False
            
            count, first_ts = entry
            elapsed = (timezone.now() - first_ts).total_seconds()
            
            # Check if user has too many attempts within the block window
            if count >= MAX_ATTEMPTS and elapsed < BLOCK_WINDOW_SECONDS:
                return True
            
            # Clean up old entries if block window expired
            if elapsed >= BLOCK_WINDOW_SECONDS:
                LOGIN_ATTEMPTS.pop(key, None)
                return False
            
            return False
        except (TypeError, AttributeError) as e:
            logger.error("Error checking if user is blocked for key=%s: %s", key, e, exc_info=True)
            return False
        except Exception as e:
            logger.error("Unexpected error in is_blocked for key=%s: %s", key, e, exc_info=True)
            return False

    @staticmethod 
    def record_attempt(key):
        try:
            now = timezone.now()
            
            if key in LOGIN_ATTEMPTS:
                # Increment existing attempt counter
                count, first_ts = LOGIN_ATTEMPTS[key]
                LOGIN_ATTEMPTS[key] = (count + 1, first_ts)
            else:
                # First failed attempt for this user
                LOGIN_ATTEMPTS[key] = (1, now)
        except (TypeError, AttributeError) as e:
            logger.error("Error recording attempt for key=%s: %s", key, e, exc_info=True)
        except Exception as e:
            logger.error("Unexpected error in record_attempt for key=%s: %s", key, e, exc_info=True)

    @staticmethod
    def hash_password(password, salt=None):
        try:
            # Generate random salt if none provided
            if salt is None:
                salt = os.urandom(16)
            elif isinstance(salt, str):
                salt = bytes.fromhex(salt)
            
            # Use PBKDF2 with SHA256 and 100k iterations for security    
            derived = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100_000)
            return salt.hex(), derived.hex()
        except (ValueError, TypeError) as e:
            logger.error("Error hashing password: %s", e, exc_info=True)
            return None, None
        except Exception as e:
            logger.error("Unexpected error in hash_password: %s", e, exc_info=True)
            return None, None

    @staticmethod
    def verify_password(password, salt, stored_hash):
        try:
            # Hash the provided password with same salt
            _, test_hash = AuthManager.hash_password(password, salt)
            if test_hash is None:
                return False
            # Use timing-safe comparison to prevent timing attacks
            return hmac.compare_digest(test_hash, stored_hash)
        except (TypeError, ValueError) as e:
            logger.error("Error verifying password: %s", e, exc_info=True)
            return False
        except Exception as e:
            logger.error("Unexpected error in verify_password: %s", e, exc_info=True)
            return False

    @staticmethod
    def create_session(teacher):
        try:
            # Generate secure random token
            token = secrets.token_hex(32)
            expires_at = timezone.now() + timedelta(minutes=SESSION_DURATION_MINUTES)
            
            # Save session to database
            Session.objects.create(teacher=teacher, session_token=token, expires_at=expires_at)
            logger.info("Created new session for teacher=%s, expires_at=%s", teacher.username, expires_at)
            
            return token, expires_at
        except AttributeError as e:
            logger.error("AttributeError creating session for teacher: %s", e, exc_info=True)
            return None, None
        except Exception as e:
            logger.error("Unexpected error creating session: %s", e, exc_info=True)
            return None, None

    @staticmethod
    def get_user_from_session(request):
        try:
            # Extract session token from cookie
            token = request.COOKIES.get(SESSION_COOKIE_NAME)
            if not token:
                return None
                
            # Look up session in database    
            session = Session.objects.filter(session_token=token).first()
            if not session:
                return None
                
            # Check if session has expired
            if session.is_expired():
                logger.info("Expired session token encountered for teacher=%s; deleting", session.teacher.username)
                session.delete()
                return None
                
            return session.teacher
        except Session.DoesNotExist:
            logger.warning("Session lookup failed - session does not exist")
            return None
        except AttributeError as e:
            logger.error("AttributeError in get_user_from_session: %s", e, exc_info=True)
            return None
        except Exception as e:
            logger.error("Unexpected error in get_user_from_session: %s", e, exc_info=True)
            return None

    @staticmethod
    def destroy_session(request):
        try:
            token = request.COOKIES.get(SESSION_COOKIE_NAME)
            if token:
                # Remove session from database
                Session.objects.filter(session_token=token).delete()
                logger.info("Session destroyed for token=%s", token)
        except AttributeError as e:
            logger.error("AttributeError destroying session: %s", e, exc_info=True)
        except Exception as e:
            logger.error("Unexpected error destroying session: %s", e, exc_info=True)


def calculate_new_marks(existing, new):
    """Simple helper to add marks together"""
    try:
        return existing + new
    except (TypeError, ValueError) as e:
        logger.error("Error calculating new marks - existing=%s, new=%s: %s", existing, new, e, exc_info=True)
        return existing  # Return original marks if calculation fails
    except Exception as e:
        logger.error("Unexpected error in calculate_new_marks: %s", e, exc_info=True)
        return existing


def log_action(teacher, student, action, old_marks, new_marks):
    """Create audit log entry for student actions"""
    try:
        AuditLog.objects.create(
            teacher=teacher,
            student=student,
            action=action,
            old_marks=old_marks,
            new_marks=new_marks
        )
        logger.info("AuditLog: teacher=%s action=%s student=%s old=%s new=%s",
                    teacher.username, action, student.id, old_marks, new_marks)
    except AttributeError as e:
        logger.error("AttributeError creating audit log: %s", e, exc_info=True)
    except Exception as e:
        logger.error("Unexpected error creating audit log: %s", e, exc_info=True)