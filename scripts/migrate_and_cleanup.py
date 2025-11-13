"""Maintenance script: cleanup BackgroundProcess and add attendance_date + unique index.
This script uses retries on sqlite3.OperationalError to work around transient 'database is locked'.
Run with the project's venv Python from the project root.
"""
import time
import sys
import os
import logging

sys.path.insert(0, os.getcwd())

from app import create_app
from sqlalchemy import text

RETRIES = 8
SLEEP = 0.5

app = create_app()

with app.app_context():
    from models import BackgroundProcess, db
    import psutil
    # 1) Cleanup BackgroundProcess
    print('Cleaning BackgroundProcess entries...')
    bps = BackgroundProcess.query.filter_by(status='running').all()
    for bp in bps:
        pid = getattr(bp, 'pid', None)
        stop = False
        try:
            if pid is None:
                stop = True
            else:
                p = psutil.Process(pid)
                if not p.is_running():
                    stop = True
        except psutil.NoSuchProcess:
            stop = True
        except Exception as e:
            print('psutil check failed for pid', pid, e)

        if stop:
            success = False
            for attempt in range(RETRIES):
                try:
                    BackgroundProcess.query.filter_by(id=bp.id).update({'status': 'stopped'})
                    db.session.commit()
                    print('Marked bp id=%s pid=%s stopped' % (bp.id, pid))
                    success = True
                    break
                except Exception as e:
                    db.session.rollback()
                    print('Attempt', attempt + 1, 'failed to update bp', bp.id, '->', e)
                    time.sleep(SLEEP * (attempt + 1))
            if not success:
                print('Failed to mark bp id=%s stopped after retries' % bp.id)

    # 2) Add attendance_date column + unique index
    print('Ensuring attendance_date column and unique index...')
    for attempt in range(RETRIES):
        try:
            res = db.session.execute(text("PRAGMA table_info('attendances')")).fetchall()
            cols = [r[1] for r in res]
            if 'attendance_date' not in cols:
                print('Adding attendance_date column')
                db.session.execute(text("ALTER TABLE attendances ADD COLUMN attendance_date DATE"))
                db.session.commit()
            print('Creating unique index (if not exists)')
            db.session.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uix_attendance_student_class_date ON attendances (student_id, class_section_id, attendance_date)"))
            db.session.commit()
            print('Migration done')
            break
        except Exception as e:
            db.session.rollback()
            print('Attempt', attempt + 1, 'migration failed:', e)
            time.sleep(SLEEP * (attempt + 1))
    else:
        print('Migration failed after retries')

print('Done')
