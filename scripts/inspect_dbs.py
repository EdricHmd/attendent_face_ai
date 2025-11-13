import sqlite3, os
for path in ['app.db', os.path.join('instance','app.db')]:
    print('DB:', path, 'exists=', os.path.exists(path))
    if os.path.exists(path):
        con=sqlite3.connect(path)
        cur=con.cursor()
        cur.execute("SELECT name, type, sql FROM sqlite_master WHERE type in ('table','index') ORDER BY type, name")
        rows=cur.fetchall()
        print('  Objects:')
        for r in rows:
            print('   ', r[0], r[1])
        con.close()
    print()
