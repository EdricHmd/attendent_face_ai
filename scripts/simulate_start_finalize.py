#!/usr/bin/env python3
"""Simulate: create a session, add one 'start' attendance for student 1, call finalize, and print Attendance rows.

This uses the application's create_app() and runs inside app context/test client.
"""
import sys
from pathlib import Path
import os
proj = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(proj))

from app import create_app
from models import db, Attendance, AttendanceSession, Enrollment
from datetime import date


def main():
    app = create_app()
    with app.app_context():
        # Ensure class_section_id=1 and student_id=1 exist in sample data
        # Create or reuse today's session for class 1 / current bucket
        now = date.today()
        bucket = 'evening'
        existing = AttendanceSession.query.filter_by(class_section_id=1, session_date=now, time_bucket=bucket).order_by(AttendanceSession.session_number.desc()).first()
        if existing:
            session = existing
            print('Reusing existing session id', session.id)
        else:
            last = AttendanceSession.query.filter_by(class_section_id=1).order_by(AttendanceSession.session_number.desc()).first()
            next_num = (last.session_number + 1) if last else 1
            session = AttendanceSession(class_section_id=1, session_number=next_num, session_date=now, time_bucket=bucket, created_by=1)
            db.session.add(session)
            db.session.commit()
            print('Created session id', session.id)

        # Add a 'start' attendance for student_id=1 if not exists for today
        existing_att = Attendance.query.filter_by(student_id=1, class_section_id=1, attendance_date=date.today()).first()
        if existing_att:
            print('Attendance for student 1 already exists (by date):', existing_att.id)
            # update to mark as start/present for this simulation
            existing_att.status = 'present'
            existing_att.attendance_session_id = session.id
            try:
                db.session.add(existing_att)
                db.session.commit()
                print('Updated existing attendance to start/present')
            except Exception:
                db.session.rollback()
                print('Failed to update existing attendance; leaving as-is')
        else:
            a = Attendance(student_id=1, class_section_id=1, status='present', source='simulate', attendance_date=date.today(), attendance_session_id=session.id)
            db.session.add(a)
            db.session.commit()
            print('Inserted start attendance for student 1')

        # Now call finalize for this session (simulate what UI would do)
        from flask import url_for
        with app.test_client() as c:
            # login as teacher (test fixtures assume teacher/password123)
            c.post('/login', data={'username': 'teacher', 'password': 'password123'})
            res = c.post(f'/teacher/finalize_attendance/1', data={'session_id': str(session.id)})
            print('Finalize response', res.status_code, res.get_data(as_text=True))

        # Print attendance rows for this session
        rows = Attendance.query.filter(Attendance.attendance_session_id == session.id).order_by(Attendance.student_id.asc()).all()
        print('\nAttendance rows for session', session.id)
        for r in rows:
            print(dict(
                id=r.id,
                student_id=r.student_id,
                # attendance_type removed in single-session mode
                status=r.status,
                timestamp=str(r.timestamp) if r.timestamp else None,
            ))


if __name__ == '__main__':
    main()
