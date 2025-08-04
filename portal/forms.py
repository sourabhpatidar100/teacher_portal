from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import Student

class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter username',
            'autocomplete': 'username'
        }),
        label=_('Username'),
        help_text=_('Enter your username')
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password',
            'autocomplete': 'current-password'
        }),
        label=_('Password'),
        help_text=_('Enter your password')
    )

    def clean_username(self):
        username = self.cleaned_data.get('username', '')
        if not username.strip():
            raise ValidationError(_('Username is required.'))
        return username.strip()

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        if not password:
            raise ValidationError(_('Password is required.'))
        return password


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['name', 'subject', 'marks']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter student name'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter subject'}),
            'marks': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100, 'placeholder': 'Enter marks (0-100)'}),
        }
        labels = {'name': _('Name'), 'subject': _('Subject'), 'marks': _('Marks')}
        help_texts = {
            'name': _("Enter the student's full name"),
            'subject': _('Enter the subject name'),
            'marks': _('Enter marks between 0 and 100')
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '')
        if not name.strip():
            raise ValidationError(_('Student name is required.'))
        if len(name.strip()) < 2:
            raise ValidationError(_('Student name must be at least 2 characters long.'))
        return name.strip()

    def clean_subject(self):
        subject = self.cleaned_data.get('subject', '')
        if not subject.strip():
            raise ValidationError(_('Subject is required.'))
        if len(subject.strip()) < 2:
            raise ValidationError(_('Subject must be at least 2 characters long.'))
        return subject.strip()

    def clean_marks(self):
        marks = self.cleaned_data.get('marks')
        if marks is None:
            raise ValidationError(_('Marks are required.'))
        if marks < 0 or marks > 100:
            raise ValidationError(_('Marks must be between 0 and 100.'))
        return marks

    def clean(self):
        cleaned = super().clean()
        name = cleaned.get('name')
        subject = cleaned.get('subject')
        if name and subject and self.instance.pk is None:
            # Need teacher to check uniqueness; instance.teacher should be set by view before calling is_valid
            teacher = getattr(self.instance, 'teacher', None)
            if teacher:
                exists = Student.objects.filter(
                    teacher=teacher,
                    name__iexact=name,
                    subject__iexact=subject
                ).exists()
                if exists:
                    raise ValidationError(_('A student with this name and subject already exists.'))
        return cleaned
