import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'app.db')
print('DB_PATH:', DB_PATH)
if not os.path.exists(DB_PATH):
    print('Database file not found')
    raise SystemExit(1)

con = sqlite3.connect(DB_PATH)
c = con.cursor()

# Check alembic_version
try:
    c.execute("SELECT version_num FROM alembic_version")
    row = c.fetchone()
    print('alembic_version:', row[0] if row else None)
except Exception as e:
    print('alembic_version table not found or error:', e)

# List indexes on attendances
try:
    c.execute("PRAGMA index_list('attendances')")
    indexes = c.fetchall()
    print('\nIndexes on attendances:')
    for idx in indexes:
        # idx format: seq, name, unique, origin, partial
        print(idx)
        name = idx[1]
        c.execute(f"PRAGMA index_info('{name}')")
        print('  columns:', c.fetchall())
except Exception as e:
    print('Error listing indexes on attendances:', e)

# Check table schema for attendances
try:
    c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='attendances'")
    row = c.fetchone()
    print('\nattendances table SQL:')
    print(row[0] if row else '(not found)')
except Exception as e:
    print('Error reading attendances table SQL:', e)

con.close()
