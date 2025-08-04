from django.shortcuts import redirect
from portal.global_var import SESSION_COOKIE_NAME
from portal.models import Session
import logging

logger = logging.getLogger("portal")


class TeacherAuthMixin:
    """
    Mixin to handle teacher authentication for views.
    Checks session cookies and redirects to login if needed.
    """

    def get_user_from_session(self, request):
        """
        Extract teacher from session cookie if valid session exists.
        Returns None if no valid session found.
        """
        try:
            # Check if session cookie exists
            token = request.COOKIES.get(SESSION_COOKIE_NAME)
            if not token:
                return None
            
            # Look up the session in database
            session = Session.objects.filter(session_token=token).first()
            if not session:
                return None
            
            # Check if session has expired
            if session.is_expired():
                logger.info("Expired session token encountered for teacher=%s; deleting", 
                        session.teacher.username)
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

    def dispatch(self, request, *args, **kwargs):
        """
        Override dispatch to check authentication before processing request.
        Redirects to login page if teacher is not authenticated.
        """
        try:
            teacher = self.get_user_from_session(request)
            if not teacher:
                logger.debug("Unauthenticated access attempt, redirecting to login.")
                return redirect('portal:login')
            
            # Add teacher to request object for easy access in views
            request.teacher = teacher
            return super().dispatch(request, *args, **kwargs)
            
        except AttributeError as e:
            logger.error("AttributeError in dispatch: %s", e, exc_info=True)
            return redirect('portal:login')
        except Exception as e:
            logger.error("Unexpected error in dispatch: %s", e, exc_info=True)
            return redirect('portal:login')