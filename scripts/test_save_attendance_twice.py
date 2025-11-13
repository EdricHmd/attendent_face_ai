#!/usr/bin/env python3
from pathlib import Path
import sys
proj = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(proj))

from app import create_app
from models import db, Attendance
from ai.face_attendance import save_attendance

def main():
    app = create_app()
    with app.app_context():
        before = Attendance.query.count()
        print('Before count:', before)
        # use student_id=1, class_id=1 (sample data created earlier)
        save_attendance(1, 1, source='test')
        save_attendance(1, 1, source='test')
        after = Attendance.query.count()
        print('After count:', after)

if __name__ == '__main__':
    main()
