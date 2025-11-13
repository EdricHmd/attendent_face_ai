#!/usr/bin/env python3
"""
Inspect the current SQLite database and print summary information.

Outputs:
- List of tables
- Row counts for main models
- Sample rows for attendances (up to 5)
- Whether attendance_date column exists and whether unique index uix_attendance_student_class_date exists
"""
import sys
import os
import traceback

# Ensure project root is importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def main():
    try:
        # Import models first and monkeypatch create_sample_data to avoid
        # create_sample_data being executed inside app.create_app() on import.
        import models
        # replace create_sample_data with a no-op if present
        if hasattr(models, 'create_sample_data'):
            models.create_sample_data = lambda: None
        from app import create_app
        from models import db, Attendance, Enrollment, BackgroundProcess, Student, Teacher, ClassSection, User, Course
        from sqlalchemy import text
    except Exception as e:
        print('Import failure:', e)
        traceback.print_exc()
        sys.exit(2)

    app = create_app()
    with app.app_context():
        try:
            # list tables
            tbls = [r[0] for r in db.session.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")).fetchall()]
            print('Tables:', tbls)

            # counts
            counts = {
                'attendances': Attendance.query.count(),
                'enrollments': Enrollment.query.count(),
                'background_processes': BackgroundProcess.query.count(),
                'students': Student.query.count(),
                'teachers': Teacher.query.count(),
                'class_sections': ClassSection.query.count(),
                'courses': Course.query.count(),
                'users': User.query.count(),
            }
            print('Counts:', counts)

            # sample attendances
            samples = []
            for a in Attendance.query.limit(5).all():
                samples.append({
                    'id': a.id,
                    'student_id': a.student_id,
                    'class_section_id': a.class_section_id,
                    'timestamp': getattr(a, 'timestamp', None),
                    'attendance_date': getattr(a, 'attendance_date', None),
                })
            print('Attendance samples (up to 5):', samples)

            # check attendance_date column
            res = db.session.execute(text("PRAGMA table_info('attendances')")).fetchall()
            cols = [r[1] for r in res]
            print('Attendance columns:', cols)
            print('attendance_date present?', 'attendance_date' in cols)

            # check index
            idx = db.session.execute(text("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='attendances'")).fetchall()
            idx_names = [r[0] for r in idx]
            print('Attendance indexes:', idx_names)
            print("Has uix_attendance_student_class_date?", 'uix_attendance_student_class_date' in idx_names)

        except Exception as e:
            print('Exception during inspect:', e)
            traceback.print_exc()
            sys.exit(1)


if __name__ == '__main__':
    main()
