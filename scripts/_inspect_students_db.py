import sqlite3, json

db='instance/app.db'
con=sqlite3.connect(db)
c=con.cursor()
c.execute('select id, user_id, name, mssv, embedding from students')
rows=c.fetchall()
print('rows:', len(rows))
for r in rows:
    id, user_id, name, mssv, emb = r
    print('id', id, 'name', name, 'mssv', mssv, 'embedding present', bool(emb))
    if emb:
        try:
            data=json.loads(emb)
            print('embedding len', len(data))
        except Exception as e:
            print('embedding parse error', e)
con.close()
