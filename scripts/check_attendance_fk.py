import os
import sys

# ensure project root is on sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import create_app
from models import db

app = create_app()
with app.app_context():
    print('DB URI =', app.config.get('SQLALCHEMY_DATABASE_URI'))
    # show attendance table columns
    from sqlalchemy import text
    cols = db.session.execute(text("PRAGMA table_info('attendances')")).fetchall()
    print('attendances columns:')
    for c in cols:
        print('  ', c)

    # show foreign keys defined for attendances (SQLite)
    try:
        fks = db.session.execute(text("PRAGMA foreign_key_list('attendances')")).fetchall()
        print('foreign keys for attendances:')
        for fk in fks:
            print('  ', fk)
    except Exception as e:
        print('PRAGMA foreign_key_list failed:', e)

    # show attendance_sessions columns too
    as_cols = db.session.execute(text("PRAGMA table_info('attendance_sessions')")).fetchall()
    print('attendance_sessions columns:')
    for c in as_cols:
        print('  ', c)

    # quick sample join to show attendances with session (class_section_id=1)
        rows = db.session.execute(text('''
            SELECT a.id, a.student_id, a.attendance_session_id, a.attendance_type, a.timestamp, s.session_number, s.session_date
            FROM attendances a
            LEFT JOIN attendance_sessions s ON a.attendance_session_id = s.id
            WHERE a.class_section_id = :cs
            ORDER BY a.timestamp DESC
            LIMIT 20
        '''), {'cs': 1}).fetchall()
    print('Sample attendance rows (join):')
    for r in rows:
        print('  ', r)
