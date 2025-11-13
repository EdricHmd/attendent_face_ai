"""End-to-end test script (instance DB)

This script uses the app factory to create an app context pointing at
`instance/app.db` and performs the following steps:
 1. Create a new AttendanceSession for class_section_id=1 (if teacher owns it)
 2. Save one attendance (student_id=1) into that session using save_attendance
 3. Print attendance rows for that session
 4. End the session (set ended_at)
 5. Attempt to create a new session (should be allowed now) and verify it's empty

Run with project venv Python:
D:/backup/face_ai/.venv/Scripts/python.exe scripts\e2e_test_instance_db.py
"""
import os
import sys
from datetime import datetime

# Ensure project root in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Force the script to use instance DB
os.environ['DATABASE_URL'] = 'sqlite:///instance/app.db'

from app import create_app
from models import db, AttendanceSession, Attendance, Enrollment, Student, ClassSection
from ai.face_attendance import save_attendance

app = create_app()

CLASS_ID = 1
STUDENT_ID = 1

with app.app_context():
    print('Using DB:', app.config.get('SQLALCHEMY_DATABASE_URI'))

    # Ensure class_section exists
    cs = ClassSection.query.get(CLASS_ID)
    if not cs:
        print('ClassSection', CLASS_ID, 'not found. Existing class sections:')
        for c in ClassSection.query.all():
            print(' -', c.id, c.name)
        raise SystemExit(1)

    # Create session if none open
    open_sess = AttendanceSession.query.filter_by(class_section_id=CLASS_ID, ended_at=None).order_by(AttendanceSession.started_at.desc()).first()
    if open_sess:
        print('Found existing open session id=', open_sess.id)
    else:
        sess = AttendanceSession(class_section_id=CLASS_ID, session_number=(AttendanceSession.query.filter_by(class_section_id=CLASS_ID).count() + 1), session_date=datetime.now().date(), time_bucket='morning')
        db.session.add(sess)
        db.session.commit()
        open_sess = sess
        print('Created new session id=', open_sess.id)

    # Save attendance for student
    print('Saving attendance for student', STUDENT_ID, 'into session', open_sess.id)
    try:
        save_attendance(STUDENT_ID, CLASS_ID, source='test-e2e', attendance_session_id=open_sess.id)
    except Exception as e:
        print('save_attendance raised', e)

    # Query attendances for session
    rows = Attendance.query.filter_by(class_section_id=CLASS_ID, attendance_session_id=open_sess.id).all()
    print('Attendances for session', open_sess.id, 'count=', len(rows))
    for r in rows:
        print(' - id=', r.id, 'student=', r.student_id, 'ts=', r.timestamp, 'status=', r.status)

    # Try duplicate save (should be skipped)
    print('Attempt duplicate save for same student/session (should be skipped)')
    save_attendance(STUDENT_ID, CLASS_ID, source='test-e2e', attendance_session_id=open_sess.id)
    rows = Attendance.query.filter_by(class_section_id=CLASS_ID, attendance_session_id=open_sess.id).all()
    print('Attendances for session after duplicate attempt count=', len(rows))

    # End the session
    print('Ending session', open_sess.id)
    open_sess.ended_at = datetime.now()
    db.session.add(open_sess)
    db.session.commit()

    # Create a new session now that previous is ended
    new_sess = AttendanceSession(class_section_id=CLASS_ID, session_number=(AttendanceSession.query.filter_by(class_section_id=CLASS_ID).count() + 1), session_date=datetime.now().date(), time_bucket='morning')
    db.session.add(new_sess)
    db.session.commit()
    print('Created new session id=', new_sess.id)

    # Verify new session has no attendances
    rows_new = Attendance.query.filter_by(class_section_id=CLASS_ID, attendance_session_id=new_sess.id).all()
    print('Attendances for new session', new_sess.id, 'count=', len(rows_new))

    print('E2E test completed')
