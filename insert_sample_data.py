#!/usr/bin/env python
"""
Sample Data Insertion Script for Teacher Portal
Creates 3 teachers and 30 random students for each teacher

Usage: python insert_sample_data.py
"""

import os
import sys
import django
import random
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'teacher_portal.settings')
django.setup()

from portal.models import Teacher, Student
from portal.utils import AuthManager

# Sample data for generating realistic student records
FIRST_NAMES = [
    'Aarav', 'Vivaan', 'Aditya', 'Vihaan', 'Arjun', 'Sai', 'Reyansh', 'Ayaan', 'Krishna', 'Ishaan',
    'Shaurya', 'Atharv', 'Advik', 'Pranav', 'Vivek', 'Kabir', 'Aarush', 'Darsh', 'Hrithik', 'Yash',
    'Ananya', 'Diya', 'Priya', 'Aadhya', 'Kavya', 'Anika', 'Riya', 'Navya', 'Sara', 'Myra',
    'Avni', 'Kiara', 'Tara', 'Isha', 'Pari', 'Zara', 'Nisha', 'Shreya', 'Aditi', 'Khushi',
    'Rajesh', 'Suresh', 'Ramesh', 'Mahesh', 'Dinesh', 'Naresh', 'Hitesh', 'Jignesh', 'Kailash', 'Ganesh'
]

LAST_NAMES = [
    'Sharma', 'Verma', 'Gupta', 'Singh', 'Kumar', 'Agarwal', 'Jain', 'Patel', 'Shah', 'Mehta',
    'Chopra', 'Malhotra', 'Kapoor', 'Arora', 'Bansal', 'Agrawal', 'Goyal', 'Mittal', 'Joshi', 'Tiwari',
    'Saxena', 'Pandey', 'Mishra', 'Shukla', 'Yadav', 'Chandra', 'Bhatia', 'Khanna', 'Sinha', 'Dubey'
]

SUBJECTS = [
    'Mathematics', 'Physics', 'Chemistry', 'Biology', 'English', 'Hindi', 'Computer Science',
    'History', 'Geography', 'Economics', 'Political Science', 'Psychology', 'Sociology',
    'Philosophy', 'Statistics', 'Business Studies', 'Accountancy', 'Physical Education',
    'Art', 'Music', 'Sanskrit', 'French', 'German', 'Spanish'
]

def create_teachers():
    """Create 3 teachers with usernames teacher1, teacher2, teacher3 and password 1234"""
    
    teachers_created = []
    password = "1234"
    
    for i in range(1, 4):
        username = f"teacher{i}"
        
        # Check if teacher already exists
        if Teacher.objects.filter(username=username).exists():
            print(f"Teacher '{username}' already exists, skipping creation.")
            teacher = Teacher.objects.get(username=username)
            teachers_created.append(teacher)
            continue
        
        try:
            # Hash password using AuthManager
            salt, password_hash = AuthManager.hash_password(password)
            
            if not salt or not password_hash:
                print(f"❌ Failed to hash password for teacher '{username}'")
                continue
            
            # Create teacher
            teacher = Teacher.objects.create(
                username=username,
                salt=salt,
                password_hash=password_hash
            )
            
            teachers_created.append(teacher)
            print(f"✅ Created teacher '{username}' (ID: {teacher.id})")
            
        except Exception as e:
            print(f"❌ Error creating teacher '{username}': {str(e)}")
    
    return teachers_created

def generate_student_name():
    """Generate a random student name"""
    first_name = random.choice(FIRST_NAMES)
    last_name = random.choice(LAST_NAMES)
    return f"{first_name} {last_name}"

def generate_unique_students_for_teacher(teacher, count=30):
    """Generate unique student-subject combinations for a teacher"""
    
    students_created = 0
    attempts = 0
    max_attempts = count * 3  # Allow some retries for uniqueness
    
    while students_created < count and attempts < max_attempts:
        attempts += 1
        
        # Generate random student data
        name = generate_student_name()
        subject = random.choice(SUBJECTS)
        marks = random.randint(0, 100)
        
        # Check if this name-subject combination already exists for this teacher
        if Student.objects.filter(
            teacher=teacher,
            name__iexact=name,
            subject__iexact=subject
        ).exists():
            continue  # Try again with different combination
        
        try:
            # Create student record
            student = Student.objects.create(
                name=name,
                subject=subject,
                marks=marks,
                teacher=teacher
            )
            
            students_created += 1
            
            if students_created % 10 == 0:  # Progress indicator
                print(f"  📚 Created {students_created}/{count} students for {teacher.username}")
                
        except Exception as e:
            print(f"  ❌ Error creating student '{name}' for {teacher.username}: {str(e)}")
    
    return students_created

def insert_sample_data():
    """Main function to insert sample data"""
    
    print("🚀 Starting sample data insertion...")
    print("=" * 50)
    
    # Step 1: Create teachers
    print("👨‍🏫 Creating teachers...")
    teachers = create_teachers()
    
    if not teachers:
        print("❌ No teachers were created. Exiting.")
        return
    
    print(f"✅ Successfully created/found {len(teachers)} teachers")
    print()
    
    # Step 2: Create students for each teacher
    print("👩‍🎓 Creating students for each teacher...")
    
    total_students_created = 0
    
    for teacher in teachers:
        print(f"📝 Generating students for {teacher.username}...")
        
        # Check existing student count
        existing_count = Student.objects.filter(teacher=teacher).count()
        
        if existing_count >= 30:
            print(f"  ⚠️  {teacher.username} already has {existing_count} students, skipping.")
            continue
        
        students_to_create = 30 - existing_count
        students_created = generate_unique_students_for_teacher(teacher, students_to_create)
        
        total_students_created += students_created
        final_count = Student.objects.filter(teacher=teacher).count()
        
        print(f"  ✅ {teacher.username} now has {final_count} total students ({students_created} newly created)")
        print()
    
    # Step 3: Summary
    print("=" * 50)
    print("📊 SUMMARY")
    print("=" * 50)
    
    for teacher in teachers:
        student_count = Student.objects.filter(teacher=teacher).count()
        subjects = Student.objects.filter(teacher=teacher).values_list('subject', flat=True).distinct()
        unique_subjects = len(set(subjects))
        
        print(f"👨‍🏫 {teacher.username}:")
        print(f"   📚 Total Students: {student_count}")
        print(f"   📖 Unique Subjects: {unique_subjects}")
        
        if student_count > 0:
            avg_marks = Student.objects.filter(teacher=teacher).aggregate(
                avg_marks=django.db.models.Avg('marks')
            )['avg_marks']
            print(f"   📊 Average Marks: {avg_marks:.1f}")
        print()
    
    print(f"🎉 Total students created in this run: {total_students_created}")
    print("✅ Sample data insertion completed successfully!")

def show_statistics():
    """Show current database statistics"""
    
    teacher_count = Teacher.objects.count()
    student_count = Student.objects.count()
    
    print("\n📈 Current Database Statistics:")
    print(f"👨‍🏫 Total Teachers: {teacher_count}")
    print(f"👩‍🎓 Total Students: {student_count}")
    
    if teacher_count > 0:
        print("\nPer Teacher Breakdown:")
        for teacher in Teacher.objects.all():
            count = Student.objects.filter(teacher=teacher).count()
            print(f"  {teacher.username}: {count} students")

if __name__ == "__main__":
    print("🎓 Teacher Portal - Sample Data Generator")
    print("=" * 50)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    try:
        # Show current statistics
        show_statistics()
        
        # Insert sample data
        insert_sample_data()
        
        # Show final statistics
        show_statistics()
        
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user.")
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")