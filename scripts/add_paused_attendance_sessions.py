"""Safely add `paused` column to attendance_sessions in the local SQLite DB.
Creates a timestamped backup of `instance/app.db` before applying ALTER.
"""
import shutil
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'app.db')

if not os.path.exists(DB_PATH):
    print('Database not found at', DB_PATH)
    raise SystemExit(1)

bak_path = DB_PATH + '.bak-' + datetime.now().strftime('%Y%m%d_%H%M%S')
print('Backing up', DB_PATH, '->', bak_path)
shutil.copy2(DB_PATH, bak_path)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
try:
    # Check whether column already exists
    cur.execute("PRAGMA table_info('attendance_sessions')")
    cols = [r[1] for r in cur.fetchall()]
    if 'paused' in cols:
        print('Column `paused` already exists; nothing to do.')
    else:
        print('Altering table to add `paused` column (INTEGER NOT NULL DEFAULT 0)')
        cur.execute("ALTER TABLE attendance_sessions ADD COLUMN paused INTEGER NOT NULL DEFAULT 0")
        conn.commit()
        print('ALTER completed successfully')
except Exception as e:
    print('Failed to ALTER table:', e)
    conn.rollback()
    raise
finally:
    conn.close()

print('Done')
