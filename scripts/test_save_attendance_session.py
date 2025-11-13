#!/usr/bin/env python3
"""
Create an AttendanceSession and save an attendance linked to it, then print the record.
"""
from pathlib import Path
import sys
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from models import db, AttendanceSession, Attendance, Student, Enrollment, ClassSection
from ai.face_attendance import save_attendance

def main():
    app = create_app()
    with app.app_context():
        # pick an existing class and student
        cs = ClassSection.query.first()
        if not cs:
            print('No class section found')
            return
        enroll = Enrollment.query.filter_by(class_section_id=cs.id).first()
        if not enroll:
            print('No enrollment found')
            return
        student_id = enroll.student_id

        # create a session
        import datetime
        today = datetime.date.today()
        sess = AttendanceSession(class_section_id=cs.id, session_number=1, session_date=today, time_bucket='morning')
        db.session.add(sess)
        db.session.commit()
        print('Created session', sess.id)

    # save attendance tied to session
    save_attendance(student_id, cs.id, source='test', attendance_session_id=sess.id)

    # query the attendance
    att = Attendance.query.filter_by(attendance_session_id=sess.id).first()
    print('Attendance row:', att.id, att.student_id, att.class_section_id, att.attendance_session_id)

if __name__ == '__main__':
    main()
