#!/usr/bin/env python3
"""
End-to-end test: start session -> save one attendance linked to session -> finalize per-session -> verify absent rows.
"""
from pathlib import Path
import sys
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from models import db, ClassSection, Enrollment, Attendance
from ai.face_attendance import save_attendance

def main():
    app = create_app()
    client = app.test_client()
    with app.app_context():
        cs = ClassSection.query.first()
        if not cs:
            print('No class section')
            return
        # log in as teacher (sample user created by create_sample_data)
        login_res = client.post('/login', data={'username': 'teacher', 'password': 'password123'}, follow_redirects=True)
        print('login status', login_res.status_code)
        # start attendance (this uses controller logic and will create a session)
        res = client.post(f'/teacher/start_attendance/{cs.id}')
        data = res.get_json()
        print('start_attendance response:', data)
        session_id = data.get('session_id')
        if not session_id:
            print('No session_id returned')
            return

        # pick one enrolled student and save attendance linked to session
        enroll = Enrollment.query.filter_by(class_section_id=cs.id).first()
        sid = enroll.student_id
        save_attendance(sid, cs.id, source='e2e', attendance_session_id=session_id, attendance_type='start')

        # finalize per session
        res2 = client.post(f'/teacher/finalize_attendance/{cs.id}', data={'session_id': session_id, 'attendance_type': 'start'})
        print('finalize response:', res2.get_json())

        # counts
        atts = Attendance.query.filter_by(class_section_id=cs.id, attendance_session_id=session_id).all()
        print('attendance rows for session:', [(a.id, a.student_id, a.attendance_type, a.status) for a in atts])

if __name__ == '__main__':
    main()
