import sqlite3
p='instance/app.db'
print('Checking',p)
con=sqlite3.connect(p)
c=con.cursor()
try:
    c.execute("SELECT version_num FROM alembic_version")
    print('alembic_version:', c.fetchone())
except Exception as e:
    print('alembic_version error', e)

c.execute("SELECT name, sql FROM sqlite_master WHERE type='table'")
for row in c.fetchall():
    print('table:', row[0])

print('\nIndexes:')
c.execute("PRAGMA index_list('attendances')")
for idx in c.fetchall():
    print(idx)
    name=idx[1]
    c.execute(f"PRAGMA index_info('{name}')")
    print('  cols:', c.fetchall())

c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='attendances'")
print('\nattendances schema:\n', c.fetchone())
con.close()
