#!/usr/bin/env python3
"""
Command-line helper to finalize attendance for a class_section (mark absents).
Usage:
  .\.venv\Scripts\python.exe scripts\finalize_attendance.py 1
"""
import sys
from pathlib import Path
proj = Path(__file__).resolve().parents[1]
import sys
if str(proj) not in sys.path:
    sys.path.insert(0, str(proj))

from app import create_app
from models import db, Enrollment, Attendance
import argparse


def main():
    parser = argparse.ArgumentParser(description='Finalize attendance by class or session')
    parser.add_argument('class_section_id', type=int)
    parser.add_argument('--session_id', type=int, help='AttendanceSession id to finalize (optional)')
    args = parser.parse_args()

    class_section_id = args.class_section_id
    session_id = args.session_id
    attendance_type = None

    app = create_app()
    with app.app_context():
        if session_id:
            # finalize for the specific session (single attendance per student)
            enrolls = Enrollment.query.filter_by(class_section_id=class_section_id).all()
            student_ids = [e.student_id for e in enrolls]
            created = 0
            for sid in student_ids:
                q = Attendance.query.filter(Attendance.student_id == sid, Attendance.class_section_id == class_section_id, Attendance.attendance_session_id == session_id)
                exists = q.first()
                if not exists:
                    a = Attendance(student_id=sid, class_section_id=class_section_id, status='absent', source='system', attendance_date=__import__('datetime').date.today(), attendance_session_id=session_id)
                    db.session.add(a)
                    created += 1
            if created:
                db.session.commit()
            print('Created', created, 'absent records for session', session_id)
            return

        # Backwards-compatible: finalize by date if no session_id provided
        today = __import__('datetime').date.today()
        enrolls = Enrollment.query.filter_by(class_section_id=class_section_id).all()
        student_ids = [e.student_id for e in enrolls]
        created = 0
        for sid in student_ids:
            exists = Attendance.query.filter(Attendance.student_id==sid, Attendance.class_section_id==class_section_id, getattr(Attendance,'attendance_date')==today).first()
            if not exists:
                a = Attendance(student_id=sid, class_section_id=class_section_id, status='absent', source='system', attendance_date=today)
                db.session.add(a)
                created += 1
        if created:
            db.session.commit()
        print('Created', created, 'absent records')

if __name__ == '__main__':
    main()
