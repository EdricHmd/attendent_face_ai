import sqlite3, os
p = os.path.join(os.getcwd(), 'app.db')
if not os.path.exists(p):
    print('app.db not found at', p)
    raise SystemExit(1)
con = sqlite3.connect(p)
cur = con.cursor()
try:
    cur.execute("SELECT COUNT(1) FROM sqlite_master WHERE type='table' AND name='alembic_version'")
    has = cur.fetchone()[0]
    print('alembic_version table present:', bool(has))
    if has:
        cur.execute("UPDATE alembic_version SET version_num = ?", ('20251027_drop_attendance_type_and_session_flags',))
        con.commit()
        print('alembic_version updated to 20251027_drop_attendance_type_and_session_flags')
    else:
        cur.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
        cur.execute("INSERT INTO alembic_version (version_num) VALUES (?)", ('20251027_drop_attendance_type_and_session_flags',))
        con.commit()
        print('alembic_version table created and set')
finally:
    con.close()
