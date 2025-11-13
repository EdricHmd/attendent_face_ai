from pathlib import Path
import sys
from datetime import datetime
PROJ = Path(__file__).resolve().parents[1]
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from app import create_app
from models import db
from sqlalchemy import text

app = create_app()
with app.app_context():
    conn = db.session.connection()
    # detect autoindex enforcing (class_section_id, session_date, time_bucket)
    idxs = conn.execute(text("PRAGMA index_list('attendance_sessions')")).fetchall()
    idx_cols = {}
    for row in idxs:
        name = row[1]
        cols = conn.execute(text(f"PRAGMA index_info('{name}')")).fetchall()
        idx_cols[name] = [c[2] for c in cols]
    need_rebuild = any(
        set(cols) == { 'class_section_id','session_date','time_bucket' } for cols in idx_cols.values()
    )
    print('indexes:', idx_cols)
    if not need_rebuild:
        print('No unique constraint to remove; nothing to do.')
    else:
        print('Rebuilding attendance_sessions to drop unique constraint (SQLite)...')
        conn.execute(text('PRAGMA foreign_keys=OFF'))
        try:
            # create new table without unique constraint
            conn.execute(text('''
                CREATE TABLE attendance_sessions_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    class_section_id INTEGER NOT NULL,
                    session_number INTEGER NOT NULL DEFAULT 1,
                    session_date DATE NOT NULL,
                    time_bucket VARCHAR(16) NOT NULL,
                    started_at DATETIME NOT NULL,
                    ended_at DATETIME,
                    created_by INTEGER,
                    FOREIGN KEY(class_section_id) REFERENCES class_sections (id)
                )
            '''))
            # copy data
            conn.execute(text('''
                INSERT INTO attendance_sessions_new (id,class_section_id,session_number,session_date,time_bucket,started_at,ended_at,created_by)
                SELECT id,class_section_id,session_number,session_date,time_bucket,started_at,ended_at,created_by FROM attendance_sessions
            '''))
            # drop old table and rename
            conn.execute(text('DROP TABLE attendance_sessions'))
            conn.execute(text('ALTER TABLE attendance_sessions_new RENAME TO attendance_sessions'))
            print('Rebuild complete')
        finally:
            conn.execute(text('PRAGMA foreign_keys=ON'))
        db.session.commit()
        # show indexes after
        after = conn.execute(text("PRAGMA index_list('attendance_sessions')")).fetchall()
        print('after index_list:', after)
