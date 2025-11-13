#!/usr/bin/env python3
"""Clear all data rows from the application's database while preserving schema.

This script is intended to work with the project's current schema where
`attendance_type` and the session flags were removed and `attendance_session_id`
is used to link `attendances` to `attendance_sessions`.

It deletes rows from tables in an order that respects foreign key
relationships (children first) and prints counts before and after deletion.

Run with the project's Python interpreter (use the .venv one).
"""
import sys
import traceback
import os

# Ensure project root is on sys.path so `import app` works when running from scripts/
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def main():
    try:
        from app import create_app
        from models import db, Attendance, Enrollment, BackgroundProcess, Student, Teacher, ClassSection, User, Course,AttendanceSession
    except Exception as e:
        print('Import failure:', e)
        traceback.print_exc()
        sys.exit(2)

    app = create_app()
    with app.app_context():
        # Ensure attendance_sessions table exists so ORM queries don't fail
        try:
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            if 'attendance_sessions' not in inspector.get_table_names():
                # create the table from the model if it doesn't exist
                print('attendance_sessions table not found - creating from model')
                AttendanceSession.__table__.create(bind=db.engine, checkfirst=True)
        except Exception as e:
            # If introspection fails, continue and let subsequent operations handle errors gracefully
            print('Warning: could not introspect attendance_sessions table:', e)

        try:
            from sqlalchemy import inspect, text
            inspector = inspect(db.engine)

            def tbl_exists(name: str) -> bool:
                try:
                    return name in inspector.get_table_names()
                except Exception:
                    return False

            def safe_count(model, table_name: str):
                if not tbl_exists(table_name):
                    return None
                try:
                    return model.query.count()
                except Exception:
                    return None

            counts_before = {
                'attendances': safe_count(Attendance, 'attendances'),
                'enrollments': safe_count(Enrollment, 'enrollments'),
                'background_processes': safe_count(BackgroundProcess, 'background_processes'),
                'students': safe_count(Student, 'students'),
                'teachers': safe_count(Teacher, 'teachers'),
                'class_sections': safe_count(ClassSection, 'class_sections'),
                'courses': safe_count(Course, 'courses'),
                'users': safe_count(User, 'users'),
                'attendance_sessions': safe_count(AttendanceSession, 'attendance_sessions'),
            }
            print('Counts before:', counts_before)

            # Disable FK checks for sqlite while deleting to avoid ordering problems
            is_sqlite = db.engine.dialect.name == 'sqlite'
            if is_sqlite:
                try:
                    db.session.execute(text('PRAGMA foreign_keys = OFF'))
                    db.session.commit()
                except Exception:
                    db.session.rollback()

            # Use direct table deletes for efficiency and to avoid ORM flush complexities
            def table_delete(table_obj, table_name: str):
                if not tbl_exists(table_name):
                    print(f"Table {table_name} not found, skipping")
                    return
                try:
                    db.session.execute(table_obj.delete())
                    db.session.commit()
                    print(f"Deleted rows from {table_name}")
                except Exception:
                    db.session.rollback()
                    print(f"Failed to delete rows from {table_name}")

            # Delete in safe order: attendances -> attendance_sessions -> enrollments -> background_processes -> students/teachers/class_sections/courses/users
            table_delete(Attendance.__table__, 'attendances')
            table_delete(AttendanceSession.__table__, 'attendance_sessions')
            table_delete(Enrollment.__table__, 'enrollments')
            table_delete(BackgroundProcess.__table__, 'background_processes')

            # optional: delete people and class data
            # If you want to keep users/sections, comment out the following block.
            table_delete(Student.__table__, 'students')
            table_delete(Teacher.__table__, 'teachers')
            table_delete(ClassSection.__table__, 'class_sections')
            table_delete(Course.__table__, 'courses')
            table_delete(User.__table__, 'users')

            # Re-enable FK checks for sqlite
            if is_sqlite:
                try:
                    db.session.execute(text('PRAGMA foreign_keys = ON'))
                    db.session.commit()
                except Exception:
                    db.session.rollback()

            counts_after = {
                'attendances': safe_count(Attendance, 'attendances'),
                'enrollments': safe_count(Enrollment, 'enrollments'),
                'background_processes': safe_count(BackgroundProcess, 'background_processes'),
                'students': safe_count(Student, 'students'),
                'teachers': safe_count(Teacher, 'teachers'),
                'class_sections': safe_count(ClassSection, 'class_sections'),
                'courses': safe_count(Course, 'courses'),
                'users': safe_count(User, 'users'),
                'attendance_sessions': safe_count(AttendanceSession, 'attendance_sessions'),
            }
            print('Counts after:', counts_after)
            print('Clear completed')
        except Exception as e:
            print('Exception during clear:', e)
            traceback.print_exc()
            sys.exit(1)


if __name__ == '__main__':
    main()
