from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.db import models
from django.db.models import Q, F
from django.db.models.functions import Lower


class Teacher(models.Model):
    username = models.CharField(
        max_length=150,
        unique=True,
        verbose_name=_('Username'),
        help_text=_('Unique username for the teacher')
    )
    password_hash = models.CharField(
        max_length=256,
        verbose_name=_('Password Hash'),
        help_text=_('Hashed password using PBKDF2')
    )
    salt = models.CharField(
        max_length=64,
        verbose_name=_('Salt'),
        help_text=_('Random salt for password hashing')
    )

    class Meta:
        verbose_name = _('Teacher')
        verbose_name_plural = _('Teachers')
        ordering = ['username']
        db_table = 'portal_teacher'

    def __str__(self):
        return self.username

    def clean(self):
        super().clean()
        if not self.username:
            raise ValidationError({'username': _('Username is required.')})
        if len(self.username.strip()) < 3:
            raise ValidationError({'username': _('Username must be at least 3 characters long.')})


class Student(models.Model):
    name = models.CharField(
        max_length=150,
        verbose_name=_('Name'),
        help_text=_('Full name of the student')
    )
    subject = models.CharField(
        max_length=100,
        verbose_name=_('Subject'),
        help_text=_('Subject the student is studying')
    )
    marks = models.PositiveIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name=_('Marks'),
        help_text=_('Student marks (0-100)')
    )
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        verbose_name=_('Teacher'),
        help_text=_('Teacher responsible for this student'),
        related_name='students'
    )

    class Meta:
        verbose_name = _('Student')
        verbose_name_plural = _('Students')
        ordering = ['name', 'subject']
        db_table = 'portal_student'
        constraints = [
            models.UniqueConstraint(
                Lower('name'),
                Lower('subject'),
                'teacher',
                name='unique_student_per_teacher_case_insensitive'
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.subject} ({self.marks}%)"

    def clean(self):
        super().clean()
        if not self.name or len(self.name.strip()) < 2:
            raise ValidationError({'name': _('Student name must be at least 2 characters long.')})
        if not self.subject or len(self.subject.strip()) < 2:
            raise ValidationError({'subject': _('Subject must be at least 2 characters long.')})
        # Normalize whitespace
        self.name = self.name.strip()
        self.subject = self.subject.strip()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('add', _('Add')),
        ('update', _('Update')),
        ('delete', _('Delete')),
    ]

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='audit_logs',
        verbose_name=_('Teacher'),
        help_text=_('Teacher who performed the action')
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='audit_logs',
        verbose_name=_('Student'),
        help_text=_('Student record that was modified')
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name=_('Action'),
        help_text=_('Type of action performed')
    )
    old_marks = models.PositiveIntegerField(null=True, blank=True, verbose_name=_('Old Marks'))
    new_marks = models.PositiveIntegerField(null=True, blank=True, verbose_name=_('New Marks'))
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name=_('Timestamp'))

    class Meta:
        verbose_name = _('Audit Log')
        verbose_name_plural = _('Audit Logs')
        ordering = ['-timestamp']
        db_table = 'portal_audit_log'

    def __str__(self):
        return f"{self.action} - {self.student} by {self.teacher} at {self.timestamp}"

    def clean(self):
        super().clean()
        if not self.action or self.action not in dict(self.ACTION_CHOICES):
            raise ValidationError({'action': _('Invalid action type.')})


class Session(models.Model):
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name=_('Teacher'),
        help_text=_('Teacher this session belongs to')
    )
    session_token = models.CharField(
        max_length=64,
        unique=True,
        verbose_name=_('Session Token'),
        help_text=_('Unique session token')
    )
    expires_at = models.DateTimeField(verbose_name=_('Expires At'), help_text=_('When the session expires'))

    class Meta:
        verbose_name = _('Session')
        verbose_name_plural = _('Sessions')
        ordering = ['-expires_at']
        db_table = 'portal_session'

    def __str__(self):
        return f"Session for {self.teacher} (expires: {self.expires_at})"

    def is_expired(self):
        return timezone.now() > self.expires_at

    def clean(self):
        super().clean()
        if not self.session_token:
            raise ValidationError({'session_token': _('Session token is required.')})
        if self.expires_at and self.expires_at <= timezone.now():
            raise ValidationError({'expires_at': _('Session cannot expire in the past.')})
