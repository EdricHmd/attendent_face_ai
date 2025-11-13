#!/usr/bin/env python3
import os
import sys
from datetime import datetime

# ensure project root is on sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import create_app
from models import db
from sqlalchemy import text

app = create_app()
with app.app_context():
    print('DB URI =', app.config.get('SQLALCHEMY_DATABASE_URI'))
    # total count of NULL attendance_session_id
    total = db.session.execute(text("SELECT COUNT(*) FROM attendances WHERE attendance_session_id IS NULL")).scalar()
    print(f'Total attendances with NULL attendance_session_id: {total}')

    # per class_section counts
    per_class = db.session.execute(text('''
        SELECT class_section_id, COUNT(*) as cnt
        FROM attendances
        WHERE attendance_session_id IS NULL
        GROUP BY class_section_id
        ORDER BY cnt DESC
    ''')).fetchall()
    print('Per class_section counts (class_section_id, cnt):')
    for row in per_class:
        print(' ', row)

    # sample recent rows
    rows = db.session.execute(text('''
        SELECT id, student_id, class_section_id, attendance_type, timestamp, attendance_date
        FROM attendances
        WHERE attendance_session_id IS NULL
        ORDER BY timestamp DESC
        LIMIT 50
    ''')).fetchall()
    print('\nSample recent NULL-session attendance rows (up to 50):')
    for r in rows:
        ts = r['timestamp'] if isinstance(r, dict) and 'timestamp' in r else r[4]
        print('  id=', r[0], 'student_id=', r[1], 'class_section_id=', r[2], 'type=', r[3], 'timestamp=', ts)

    # also show for last created session per class whether there are attendances attached
    sessions = db.session.execute(text('''
        SELECT id, class_section_id, session_number, session_date
        FROM attendance_sessions
        ORDER BY session_date DESC, session_number DESC
        LIMIT 20
    ''')).fetchall()
    print('\nRecent attendance_sessions (id, class_section_id, session_number, session_date):')
    for s in sessions:
        print(' ', s)

    print('\nDone.')
