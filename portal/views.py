import os
import hashlib
import secrets
import hmac
from datetime import timedelta
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.utils import timezone
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, FormView
from django.views.generic.base import View
from django.urls import reverse_lazy
from django.db import transaction, DatabaseError
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.conf import settings
from portal.mixin import TeacherAuthMixin
from .models import Teacher, Student, AuditLog, Session
from .forms import LoginForm, StudentForm
from portal.utils import AuthManager, calculate_new_marks, log_action
from portal.global_var import (
    SESSION_COOKIE_NAME,
    LOGIN_ATTEMPTS,
)
import logging

# Set up logging for this module
logger = logging.getLogger("portal")

# Initialize auth manager
auth = AuthManager()

class LoginView(FormView, TeacherAuthMixin):
    template_name = 'portal/login.html'
    form_class = LoginForm
    success_url = reverse_lazy('portal:home')

    def get(self, request, *args, **kwargs):
        try:
            # Redirect if already logged in
            if self.get_user_from_session(request):
                return redirect('portal:home')
            return super().get(request, *args, **kwargs)
        except Exception as e:
            logger.error("Error in LoginView.get: %s", e, exc_info=True)
            # Fallback to rendering login page
            return render(request, self.template_name, {'form': self.form_class()})

    def form_valid(self, form):
        try:
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            key = username  # We could add IP throttling here later

            # Check if this user is currently blocked
            try:
                if auth.is_blocked(key):
                    logger.warning("Login throttled for key=%s", key)
                    form.add_error(None, 'Too many login attempts. Try again later.')
                    return self.form_invalid(form)
            except Exception as e:
                logger.error("Error checking if user is blocked: %s", e, exc_info=True)
                # Continue with login attempt even if throttling check fails

            try:
                # Look up teacher by username
                teacher = Teacher.objects.get(username=username)
                
                try:
                    # Verify the password hash
                    if auth.verify_password(password, teacher.salt, teacher.password_hash):
                        try:
                            # Create new session
                            token, expires_at = auth.create_session(teacher)
                            response = super().form_valid(form)
                            
                            # Set the session cookie
                            response.set_cookie(
                                SESSION_COOKIE_NAME,
                                token,
                                httponly=True,
                                samesite='Lax',
                                secure=not settings.DEBUG
                            )
                            
                            # Clear any failed attempts on successful login
                            try:
                                LOGIN_ATTEMPTS.pop(key, None)
                            except Exception as e:
                                logger.warning("Error clearing login attempts: %s", e)
                            
                            logger.info("Successful login for teacher=%s", username)
                            return response
                        except Exception as e:
                            logger.error("Error creating session for teacher=%s: %s", username, e, exc_info=True)
                            form.add_error(None, 'Login failed. Please try again.')
                            return self.form_invalid(form)
                    else:
                        # Wrong password - record the attempt
                        try:
                            auth.record_attempt(key)
                        except Exception as e:
                            logger.error("Error recording login attempt: %s", e, exc_info=True)
                        
                        logger.warning("Invalid password for username=%s", username)
                        form.add_error(None, 'Invalid credentials')
                        return self.form_invalid(form)
                except Exception as e:
                    logger.error("Error verifying password for username=%s: %s", username, e, exc_info=True)
                    form.add_error(None, 'Authentication error. Please try again.')
                    return self.form_invalid(form)
                    
            except Teacher.DoesNotExist:
                # User doesn't exist - still record attempt to prevent enumeration
                try:
                    auth.record_attempt(key)
                except Exception as e:
                    logger.error("Error recording login attempt for non-existent user: %s", e, exc_info=True)
                
                logger.warning("Login attempt for non-existent username=%s", username)
                form.add_error(None, 'Invalid credentials')
                return self.form_invalid(form)
            except DatabaseError as e:
                logger.error("Database error during login for username=%s: %s", username, e, exc_info=True)
                form.add_error(None, 'System error. Please try again later.')
                return self.form_invalid(form)
            except Exception as e:
                logger.error("Unexpected error during login for username=%s: %s", username, e, exc_info=True)
                form.add_error(None, 'An unexpected error occurred. Please try again.')
                return self.form_invalid(form)

        except Exception as e:
            logger.error("Critical error in LoginView.form_valid: %s", e, exc_info=True)
            form.add_error(None, 'System error. Please contact support.')
            return self.form_invalid(form)

    def form_invalid(self, form):
        try:
            return self.render_to_response(self.get_context_data(form=form))
        except Exception as e:
            logger.error("Error rendering invalid form: %s", e, exc_info=True)
            # Fallback rendering
            return render(self.request, self.template_name, {'form': form})


class LogoutView(View):
    def get(self, request, *args, **kwargs):
        try:
            # Destroy the session and clear cookie
            try:
                auth.destroy_session(request)
            except Exception as e:
                logger.warning("Error destroying session during logout: %s", e, exc_info=True)
            
            response = redirect('portal:login')
            try:
                response.delete_cookie(SESSION_COOKIE_NAME)
            except Exception as e:
                logger.warning("Error deleting session cookie: %s", e, exc_info=True)
            
            return response
        except Exception as e:
            logger.error("Critical error in LogoutView: %s", e, exc_info=True)
            # Fallback redirect
            return redirect('portal:login')


class HomeView(TeacherAuthMixin, ListView):
    template_name = 'portal/home.html'
    context_object_name = 'students'

    def get_queryset(self):
        try:
            # Only show students belonging to this teacher
            return Student.objects.filter(teacher=self.request.teacher)
        except Exception as e:
            logger.error("Error fetching students for teacher=%s: %s", 
                        getattr(self.request, 'teacher', 'unknown'), e, exc_info=True)
            return Student.objects.none()  # Return empty queryset

    def get_context_data(self, **kwargs):
        try:
            context = super().get_context_data(**kwargs)
            try:
                context['student_form'] = StudentForm()
            except Exception as e:
                logger.warning("Error creating student form: %s", e, exc_info=True)
                context['student_form'] = None
            
            context['teacher'] = getattr(self.request, 'teacher', None)
            return context
        except Exception as e:
            logger.error("Error building context for HomeView: %s", e, exc_info=True)
            return {'students': [], 'student_form': None, 'teacher': None}


class AddStudentView(TeacherAuthMixin, CreateView):
    model = Student
    form_class = StudentForm
    success_url = reverse_lazy('portal:home')

    def form_valid(self, form):
        try:
            teacher = getattr(self.request, 'teacher', None)
            if not teacher:
                logger.warning("AddStudentView invoked without authenticated teacher.")
                return redirect('portal:login')

            name = form.cleaned_data.get('name', '').strip()
            subject = form.cleaned_data.get('subject', '').strip()
            marks = form.cleaned_data.get('marks', 0)

            # Additional validation
            if not name or not subject:
                form.add_error(None, 'Name and subject are required.')
                return self._render_home_with_errors(form)

            try:
                with transaction.atomic():
                    try:
                        # Check if student already exists (case insensitive)
                        existing = Student.objects.filter(
                            teacher=teacher,
                            name__iexact=name,
                            subject__iexact=subject
                        ).first()
                    except DatabaseError as e:
                        logger.error("Database error checking existing student: %s", e, exc_info=True)
                        form.add_error(None, 'Database error. Please try again.')
                        return self._render_home_with_errors(form)

                    if existing:
                        # Student exists - add to their marks using helper function
                        try:
                            new_marks = calculate_new_marks(existing.marks, marks)
                        except Exception as e:
                            logger.error("Error calculating new marks: %s", e, exc_info=True)
                            form.add_error('marks', 'Error calculating marks. Please try again.')
                            return self._render_home_with_errors(form)
                        
                        if new_marks > 100:
                            form.add_error('marks', 'Total marks cannot exceed 100.')
                            logger.warning("Attempt to exceed marks cap for student=%s by teacher=%s", 
                                        existing.id, teacher.username)
                            return self._render_home_with_errors(form)
                        
                        old_marks = existing.marks
                        existing.marks = new_marks
                        try:
                            existing.full_clean()
                            existing.save()
                        except ValidationError as ve:
                            logger.error("Validation error updating student=%s: %s", existing.id, ve, exc_info=True)
                            form.add_error(None, ve)
                            return self._render_home_with_errors(form)
                        except DatabaseError as e:
                            logger.error("Database error saving student=%s: %s", existing.id, e, exc_info=True)
                            form.add_error(None, 'Database error. Please try again.')
                            return self._render_home_with_errors(form)
                        
                        try:
                            log_action(teacher, existing, 'update', old_marks, new_marks)
                        except Exception as e:
                            logger.warning("Error logging action for student update: %s", e, exc_info=True)
                    else:
                        # New student - validate marks first
                        if marks > 100:
                            form.add_error('marks', 'Marks cannot exceed 100.')
                            logger.warning("Invalid new student marks for teacher=%s", teacher.username)
                            return self._render_home_with_errors(form)
                        
                        student = form.save(commit=False)
                        student.teacher = teacher
                        try:
                            student.full_clean()
                            student.save()
                        except ValidationError as ve:
                            logger.error("Validation error creating student for teacher=%s: %s", 
                                    teacher.username, ve, exc_info=True)
                            form.add_error(None, ve)
                            return self._render_home_with_errors(form)
                        except DatabaseError as e:
                            logger.error("Database error creating student for teacher=%s: %s", 
                                    teacher.username, e, exc_info=True)
                            form.add_error(None, 'Database error. Please try again.')
                            return self._render_home_with_errors(form)
                        
                        try:
                            log_action(teacher, student, 'add', None, marks)
                        except Exception as e:
                            logger.warning("Error logging action for student creation: %s", e, exc_info=True)

            except Exception as e:
                logger.error("Transaction error in AddStudentView: %s", e, exc_info=True)
                form.add_error(None, 'An error occurred while saving. Please try again.')
                return self._render_home_with_errors(form)

            return redirect(self.success_url)
        except Exception as e:
            logger.error("Critical error in AddStudentView.form_valid: %s", e, exc_info=True)
            form.add_error(None, 'System error. Please try again.')
            return self._render_home_with_errors(form)

    def form_invalid(self, form):
        return self._render_home_with_errors(form)

    def _render_home_with_errors(self, form):
        """Helper method to render home page with form errors"""
        try:
            students = Student.objects.filter(teacher=self.request.teacher)
        except Exception as e:
            logger.error("Error fetching students for error rendering: %s", e, exc_info=True)
            students = []
        
        context = {
            'students': students,
            'student_form': form,
            'teacher': getattr(self.request, 'teacher', None),
        }
        try:
            return render(self.request, 'portal/home.html', context)
        except Exception as e:
            logger.error("Error rendering home template with errors: %s", e, exc_info=True)
            # Fallback response
            return JsonResponse({'error': 'System error occurred'}, status=500)


class EditStudentView(TeacherAuthMixin, UpdateView):
    model = Student
    form_class = StudentForm

    def get_queryset(self):
        try:
            # Only allow editing students that belong to this teacher
            return Student.objects.filter(teacher=self.request.teacher)
        except Exception as e:
            logger.error("Error getting queryset for EditStudentView: %s", e, exc_info=True)
            return Student.objects.none()

    def post(self, request, *args, **kwargs):
        try:
            try:
                student = self.get_object()
            except Student.DoesNotExist:
                logger.warning("EditStudentView student not found for pk=%s", kwargs.get('pk'))
                return JsonResponse({'error': 'Student not found.'}, status=404)
            except Exception as e:
                logger.error("Error getting student object: %s", e, exc_info=True)
                return JsonResponse({'error': 'Error accessing student data.'}, status=500)
            
            try:
                name = request.POST.get('name', '').strip()
                subject = request.POST.get('subject', '').strip()
                marks_raw = request.POST.get('marks', '')
            except Exception as e:
                logger.error("Error extracting POST data: %s", e, exc_info=True)
                return JsonResponse({'error': 'Invalid request data.'}, status=400)

            # Basic validation
            if not name or not subject:
                logger.warning("EditStudentView missing name or subject for student=%s", student.id)
                return JsonResponse({'error': 'Name and Subject are required.'}, status=400)

            try:
                marks = int(marks_raw)
                if marks < 0 or marks > 100:
                    logger.warning("EditStudentView marks out of bounds for student=%s by teacher=%s", 
                                student.id, request.teacher.username)
                    return JsonResponse({'error': 'Marks must be between 0 and 100.'}, status=400)
            except (ValueError, TypeError):
                logger.warning("EditStudentView invalid marks type for student=%s", student.id)
                return JsonResponse({'error': 'Marks must be a valid number.'}, status=400)

            # Update the student record
            try:
                with transaction.atomic():
                    old_marks = student.marks
                    student.name = name
                    student.subject = subject
                    student.marks = marks
                    try:
                        student.full_clean()
                        student.save()
                    except ValidationError as ve:
                        logger.error("Validation error editing student=%s: %s", student.id, ve, exc_info=True)
                        return JsonResponse({'error': ve.message_dict}, status=400)
                    except DatabaseError as e:
                        logger.error("Database error editing student=%s: %s", student.id, e, exc_info=True)
                        return JsonResponse({'error': 'Database error. Please try again.'}, status=500)
                    
                    try:
                        log_action(self.request.teacher, student, 'update', old_marks, marks)
                    except Exception as e:
                        logger.warning("Error logging edit action: %s", e, exc_info=True)

                return JsonResponse({'success': True, 'name': name, 'subject': subject, 'marks': marks})
            except Exception as e:
                logger.error("Transaction error in EditStudentView: %s", e, exc_info=True)
                return JsonResponse({'error': 'An error occurred while updating the student.'}, status=500)
            
        except Exception as e:
            logger.error("Unexpected error in EditStudentView: %s", e, exc_info=True)
            return JsonResponse({'error': 'An error occurred while updating the student.'}, status=500)


class DeleteStudentView(TeacherAuthMixin, DeleteView):
    model = Student

    def get_queryset(self):
        try:
            # Only allow deleting students that belong to this teacher
            return Student.objects.filter(teacher=self.request.teacher)
        except Exception as e:
            logger.error("Error getting queryset for DeleteStudentView: %s", e, exc_info=True)
            return Student.objects.none()

    def post(self, request, *args, **kwargs):
        try:
            try:
                student = self.get_object()
            except Student.DoesNotExist:
                logger.warning("DeleteStudentView attempted on non-existent student pk=%s", kwargs.get('pk'))
                return JsonResponse({'error': 'Student not found.'}, status=404)
            except Exception as e:
                logger.error("Error getting student object for deletion: %s", e, exc_info=True)
                return JsonResponse({'error': 'Error accessing student data.'}, status=500)
            
            try:
                with transaction.atomic():
                    # Log the deletion before actually deleting
                    try:
                        log_action(self.request.teacher, student, 'delete', student.marks, None)
                    except Exception as e:
                        logger.warning("Error logging delete action: %s", e, exc_info=True)
                    
                    try:
                        student.delete()
                    except DatabaseError as e:
                        logger.error("Database error deleting student=%s: %s", student.id, e, exc_info=True)
                        return JsonResponse({'error': 'Database error. Please try again.'}, status=500)
                
                return JsonResponse({'success': True})
            except Exception as e:
                logger.error("Transaction error in DeleteStudentView: %s", e, exc_info=True)
                return JsonResponse({'error': 'An error occurred while deleting the student.'}, status=500)
            
        except Exception as e:
            logger.error("Unexpected error in DeleteStudentView: %s", e, exc_info=True)
            return JsonResponse({'error': 'An error occurred while deleting the student.'}, status=500)