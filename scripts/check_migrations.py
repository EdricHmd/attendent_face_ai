import sqlite3, os
files=[r'D:\PythonProject\face_ai\app.db', r'D:\PythonProject\face_ai\instance\app.db']
for f in files:
    print('DB:',f)
    if not os.path.exists(f):
        print('  NOT FOUND')
        continue
    try:
        conn=sqlite3.connect(f)
        cur=conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables=[r[0] for r in cur.fetchall()]
        print('  tables:', tables)
        if 'alembic_version' in tables:
            try:
                cur.execute('SELECT * FROM alembic_version')
                rows=cur.fetchall()
                print('  alembic_version rows:', rows)
            except Exception as e:
                print('  Could not read alembic_version:', e)
        else:
            print('  alembic_version table not present')
        conn.close()
    except Exception as e:
        print('  Error opening DB:', e)
