"""Manual migration for project-root app.db: remove attendance_type and session flags
This script performs the necessary steps on the sqlite database file at ./app.db
It will:
 - dedupe attendances where attendance_session_id IS NOT NULL, keeping the row with max(id)
 - recreate attendances table without attendance_type
 - recreate attendance_sessions table without has_start_attendance/has_end_attendance
 - create unique index uq_att_student_session on (student_id, attendance_session_id)

Run with the project's venv Python: D:/backup/face_ai/.venv/Scripts/python.exe scripts\manual_migrate_drop_columns.py

WARNING: you asked not to create a backup. This script will operate in-place on ./app.db.
"""
import sqlite3
import os

DB_PATH = os.path.join(os.getcwd(), 'app.db')
if not os.path.exists(DB_PATH):
    print('Database not found at', DB_PATH)
    raise SystemExit(1)

print('Opening DB:', DB_PATH)
con = sqlite3.connect(DB_PATH)
cur = con.cursor()

try:
    # turn off foreign keys for schema changes
    cur.execute('PRAGMA foreign_keys = OFF')
    con.commit()

    # Step 1: create attendances_new without attendance_type
    print('Creating attendances_new...')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS attendances_new (
        id INTEGER PRIMARY KEY,
        student_id INTEGER NOT NULL,
        class_section_id INTEGER NOT NULL,
        timestamp DATETIME NOT NULL,
        attendance_date DATE,
        status VARCHAR(16) NOT NULL,
        source VARCHAR(32) NOT NULL,
        attendance_session_id INTEGER,
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(class_section_id) REFERENCES class_sections(id),
        FOREIGN KEY(attendance_session_id) REFERENCES attendance_sessions(id)
    )
    ''')

    # Step 2: copy deduped rows into attendances_new
    print('Copying deduped rows into attendances_new...')
    # Insert rows where attendance_session_id IS NULL (keep all)
    cur.execute('''
    INSERT INTO attendances_new (id, student_id, class_section_id, timestamp, attendance_date, status, source, attendance_session_id)
    SELECT id, student_id, class_section_id, timestamp, attendance_date, status, source, attendance_session_id
    FROM attendances
    WHERE attendance_session_id IS NULL
    ''')
    # Insert deduped rows where attendance_session_id IS NOT NULL, keep max(id) per student/session
    cur.execute('''
    INSERT INTO attendances_new (id, student_id, class_section_id, timestamp, attendance_date, status, source, attendance_session_id)
    SELECT a.id, a.student_id, a.class_section_id, a.timestamp, a.attendance_date, a.status, a.source, a.attendance_session_id
    FROM attendances a
    WHERE a.attendance_session_id IS NOT NULL
      AND a.id IN (
        SELECT MAX(id) FROM attendances WHERE attendance_session_id IS NOT NULL GROUP BY student_id, attendance_session_id
      )
    ''')

    con.commit()

    # Step 3: replace old attendances table
    print('Dropping old attendances and renaming attendances_new -> attendances...')
    cur.execute('DROP TABLE attendances')
    cur.execute('ALTER TABLE attendances_new RENAME TO attendances')
    con.commit()

    # Step 4: recreate attendance_sessions without flags
    print('Recreating attendance_sessions without flags...')
    cur.execute("PRAGMA table_info('attendance_sessions')")
    cols = [r[1] for r in cur.fetchall()]
    if 'has_start_attendance' in cols or 'has_end_attendance' in cols:
        # create new table
        cur.execute('''
        CREATE TABLE IF NOT EXISTS attendance_sessions_new (
            id INTEGER PRIMARY KEY,
            class_section_id INTEGER NOT NULL,
            session_number INTEGER NOT NULL DEFAULT 1,
            session_date DATE NOT NULL,
            time_bucket VARCHAR(16) NOT NULL,
            started_at DATETIME NOT NULL,
            ended_at DATETIME,
            created_by INTEGER,
            FOREIGN KEY(class_section_id) REFERENCES class_sections(id)
        )
        ''')
        # copy data excluding the flags
        cur.execute('''
        INSERT INTO attendance_sessions_new (id, class_section_id, session_number, session_date, time_bucket, started_at, ended_at, created_by)
        SELECT id, class_section_id, session_number, session_date, time_bucket, started_at, ended_at, created_by
        FROM attendance_sessions
        ''')
        con.commit()
        cur.execute('DROP TABLE attendance_sessions')
        cur.execute('ALTER TABLE attendance_sessions_new RENAME TO attendance_sessions')
        con.commit()
    else:
        print('No session flags found; skipping attendance_sessions recreation')

    # Step 5: create unique index for (student_id, attendance_session_id)
    print('Creating unique index uq_att_student_session (if not exists)...')
    try:
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_att_student_session ON attendances (student_id, attendance_session_id)")
        con.commit()
    except Exception as e:
        print('Could not create unique index:', e)

    print('Manual migration completed successfully.')
finally:
    cur.execute('PRAGMA foreign_keys = ON')
    con.commit()
    con.close()
