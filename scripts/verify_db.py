#!/usr/bin/env python3
"""
Verify database contents by printing counts of key tables.
Run: python scripts/verify_db.py
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from models import User, Student, Teacher, ClassSection, Enrollment, Attendance, Course

def main():
    app = create_app()
    with app.app_context():
        print('users', User.query.count())
        print('teachers', Teacher.query.count())
        print('students', Student.query.count())
        print('courses', Course.query.count())
        print('class_sections', ClassSection.query.count())
        print('enrollments', Enrollment.query.count())
        print('attendances', Attendance.query.count())

if __name__ == '__main__':
    main()
