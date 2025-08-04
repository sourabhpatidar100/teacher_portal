# Teacher Portal - Secure Student Management System

A Django-based web application that provides teachers with a secure portal to manage student records with custom authentication, inline editing capabilities, and comprehensive audit logging.

## Setup Instructions

### Prerequisites
- Python 3.8 or higher
- Django 4.0+
- Virtual environment (recommended)

### Installation Steps

1. **Clone and Setup Environment**
   ```bash
   git clone <repository-url>
   cd teacher-portal
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install django
   ```

3. **Database Setup**
   ```bash
   python manage.py makemigrations portal
   python manage.py migrate
   ```

4. **Create Teacher Account**
   ```bash
   python create_teacher.py admin mypassword123
   ```
   
   The script requires:
   - Username: minimum 3 characters, must be unique
   - Password: minimum 4 characters

5. **Start Development Server**
   ```bash
   python manage.py runserver
   ```

6. **Access Application**
   - Navigate to `http://127.0.0.1:8000/`
   - Login with your teacher credentials

## Features

### Authentication System
- **Custom Login System**: Manual implementation without Django's built-in authentication
- **Secure Password Storage**: PBKDF2-SHA256 hashing with random salt and 100,000 iterations
- **Session Management**: Custom token-based sessions stored in database
- **Rate Limiting**: Automatic blocking after multiple failed login attempts
- **Secure Logout**: Complete session destruction and cookie cleanup

### Student Management
- **Student Dashboard**: Clean interface displaying all students with name, subject, and marks
- **Add New Students**: Modal-based form for adding student records
- **Smart Mark Addition**: If student-subject combination exists, automatically adds new marks to existing total
- **Inline Editing**: Edit student information directly from the main page
- **Inline Deletion**: Remove student records with confirmation
- **Mark Validation**: Enforces 0-100 mark range on both client and server side
- **Duplicate Prevention**: Prevents creating duplicate name-subject combinations per teacher

### Audit and Logging
- **Complete Audit Trail**: Every action (add, update, delete) is logged with timestamp
- **Teacher Attribution**: All actions are tied to the performing teacher
- **Mark History**: Tracks old and new mark values for all changes
- **Comprehensive Error Logging**: Detailed logging for debugging and monitoring

### Data Validation
- **Server-Side Validation**: All inputs validated regardless of client-side checks
- **Required Field Validation**: Name, subject, and marks are mandatory
- **Length Validation**: Minimum character requirements for names and subjects
- **Range Validation**: Marks must be between 0 and 100
- **Business Logic Validation**: Total marks cannot exceed 100 when adding to existing students

## Security Considerations

### Password Security
- **Strong Hashing Algorithm**: PBKDF2-SHA256 with 100,000 iterations
- **Random Salt Generation**: Unique 16-byte salt for each password
- **Timing Attack Prevention**: Uses secure comparison functions to prevent timing attacks
- **No Plain Text Storage**: Passwords are never stored in plain text

### Session Security
- **Cryptographically Secure Tokens**: 64-character hex tokens generated using secrets module
- **Database Storage**: Sessions stored in database rather than cookies for better security
- **Automatic Expiration**: Sessions expire after configured duration
- **Secure Cookie Settings**: HTTPOnly, SameSite=Lax, and Secure flags in production

### Authentication Security
- **Rate Limiting**: Blocks users after multiple failed login attempts within time window
- **User Enumeration Prevention**: Same error message for invalid username and password
- **Session Validation**: Every request validates session token and expiration
- **Automatic Session Cleanup**: Expired sessions are automatically removed

### Input Security
- **SQL Injection Prevention**: Uses Django ORM parameterized queries exclusively
- **XSS Protection**: Django's built-in template escaping enabled
- **CSRF Protection**: Django's CSRF middleware prevents cross-site request forgery
- **Input Sanitization**: All user inputs are cleaned and validated before processing

### Data Protection
- **Teacher Isolation**: Teachers can only access their own student records
- **Transaction Safety**: Database operations wrapped in transactions for consistency
- **Error Handling**: Graceful error handling that doesn't expose system information
- **Logging Security**: Sensitive information excluded from log files

## Challenges Faced

### 1. Custom Authentication Implementation
**Challenge**: Building secure authentication without Django's built-in system
**Solution**: Implemented PBKDF2 password hashing, secure session management, and rate limiting from scratch
**Complexity**: Required deep understanding of cryptographic principles and session security

### 2. Rate Limiting Logic
**Challenge**: Preventing brute force attacks without external dependencies
**Solution**: Built in-memory tracking system with configurable attempt limits and time windows
**Consideration**: Memory-based approach suitable for single-server deployment

### 3. Inline Editing with Validation
**Challenge**: Providing seamless user experience while maintaining data integrity
**Solution**: AJAX-based editing with comprehensive server-side validation and error handling
**Balance**: User convenience vs. security requirements

### 4. Audit Trail Implementation
**Challenge**: Ensuring all data changes are properly tracked without impacting performance
**Solution**: Implemented efficient logging system that captures all relevant details
**Trade-off**: Storage overhead vs. compliance requirements

### 5. Error Handling Strategy
**Challenge**: Providing user-friendly errors while maintaining security
**Solution**: Multi-layer error handling with different messages for users vs. detailed logging
**Security**: Avoiding information disclosure while helping legitimate users

### 6. Mark Addition Logic
**Challenge**: Implementing smart mark addition that prevents exceeding 100 total
**Solution**: Helper function with validation that checks totals before saving
**Business Logic**: Balancing flexibility with educational constraints

### 7. Database Design
**Challenge**: Ensuring data integrity with case-insensitive uniqueness constraints
**Solution**: Used Django's database functions for case-insensitive unique constraints
**Performance**: Optimized queries while maintaining data consistency

### 8. Session Management
**Challenge**: Building secure session handling without framework dependencies
**Solution**: Token-based system with database storage and automatic cleanup
**Scalability**: Designed for easy migration to Redis or other session stores

## Approximate Time Taken

### Development Phases
- **Project Planning and Architecture**: 1.5 hours
- **Database Models and Migrations**: 1 hour
- **Custom Authentication System**: 3 hours
- **Session Management Implementation**: 2 hours
- **Student Management Views**: 2.5 hours
- **Form Validation and Error Handling**: 2 hours
- **Audit Logging System**: 1 hour
- **Security Implementation**: 2 hours
- **Rate Limiting and Protection**: 1.5 hours
- **Frontend Integration and AJAX**: 1.5 hours
- **Testing and Bug Fixes**: 2 hours
- **Documentation and Code Comments**: 1 hour

### **Total Development Time: Approximately 21 hours**

### Time Distribution
- **Backend Logic (60%)**: 12.5 hours
- **Security Implementation (25%)**: 5.5 hours
- **Frontend Integration (10%)**: 2 hours
- **Documentation (5%)**: 1 hour

### Learning and Research
- **Security Best Practices**: 2 hours
- **Django Framework Deep Dive**: 1.5 hours
- **Cryptography Research**: 1 hour
- **Database Optimization**: 0.5 hours

### **Total Time Including Research: 26 hours**

## Project Structure

```
teacher_portal/
├── portal/                    # Main Django application
│   ├── models.py             # Database models
│   ├── views.py              # View controllers
│   ├── forms.py              # Form validation
│   ├── utils.py              # Authentication utilities
│   ├── mixin.py              # Authentication mixin
│   ├── urls.py               # URL routing
│   ├── global_var.py         # Configuration constants
│   └── templates/portal/     # HTML templates
├── create_teacher.py         # Teacher account creation script
├── manage.py                 # Django management
└── requirements.txt          # Dependencies
```

## Production Considerations

- Set `DEBUG = False` for production deployment
- Configure proper database (PostgreSQL/MySQL) instead of SQLite
- Use HTTPS with proper SSL certificates
- Set secure cookie flags and security headers
- Implement proper logging and monitoring
- Consider Redis for session storage in multi-server environments
- Set up automated backup systems for audit logs