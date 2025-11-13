import sqlite3, os
DB = os.path.join(os.getcwd(), 'instance', 'app.db')
if not os.path.exists(DB):
    print('instance app.db not found at', DB)
    raise SystemExit(1)
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
cur = con.cursor()
CLASS_ID = 1
print('Inspecting instance DB, class_section_id =', CLASS_ID)
print('\n== Sessions for class')
cur.execute('SELECT id, session_number, session_date, time_bucket, started_at, ended_at, created_by FROM attendance_sessions WHERE class_section_id=? ORDER BY session_number DESC', (CLASS_ID,))
sessions = cur.fetchall()
for s in sessions:
    print(dict(s))

print('\n== Attendance counts per session')
for s in sessions:
    sid = s['id']
    cur.execute('SELECT COUNT(1) as cnt FROM attendances WHERE class_section_id=? AND attendance_session_id=?', (CLASS_ID, sid))
    cnt = cur.fetchone()['cnt']
    print(f"session {sid} (#{s['session_number']}) -> {cnt} attendances")
    cur.execute('''
        SELECT student_id, COUNT(1) as cnt
        FROM attendances
        WHERE class_section_id=? AND attendance_session_id=?
        GROUP BY student_id
        HAVING cnt>1
    ''', (CLASS_ID, sid))
    dup = cur.fetchall()
    if dup:
        print('  DUPLICATES:')
        for d in dup:
            print('   student', d['student_id'], 'count', d['cnt'])

print('\n== Recent attendances overall (latest 50)')
cur.execute('SELECT id, student_id, attendance_session_id, attendance_date, timestamp, status, source FROM attendances WHERE class_section_id=? ORDER BY timestamp DESC LIMIT 50', (CLASS_ID,))
rows = cur.fetchall()
for r in rows:
    print(dict(r))
con.close()
