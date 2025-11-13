import sqlite3
import os

cwd = os.getcwd()
paths = ['app.db', os.path.join('instance','app.db')]
for p in paths:
    full = os.path.join(cwd, p) if not os.path.isabs(p) else p
    print('---', full)
    if os.path.exists(full):
        con = sqlite3.connect(full)
        cur = con.cursor()
        try:
            cur.execute('SELECT version_num FROM alembic_version')
            print('alembic_version:', cur.fetchone())
        except Exception as e:
            print('alembic_version error:', e)
        try:
            cur.execute("PRAGMA table_info('attendances')")
            print('attendance cols:', [r[1] for r in cur.fetchall()])
        except Exception as e:
            print('pragma error:', e)
        con.close()
    else:
        print('NOT FOUND')
