#!/usr/bin/env python3
"""
Delete duplicate attendance rows keeping the latest timestamp per
(student_id, class_section_id, attendance_date).

Destructive operation (no backup). Run with the project's Python interpreter:
  .\.venv\Scripts\python.exe scripts\merge_attendances_keep_latest.py
"""
import sys
import os
import traceback

# ensure project root importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def main():
    try:
        from app import create_app
        from models import db
        from sqlalchemy import text
    except Exception as e:
        print('Import failure:', e)
        traceback.print_exc()
        sys.exit(2)

    app = create_app()
    with app.app_context():
        try:
            groups = db.session.execute(text(
                "SELECT student_id, class_section_id, attendance_date, COUNT(*) as cnt "
                "FROM attendances GROUP BY student_id, class_section_id, attendance_date HAVING cnt>1"
            )).fetchall()
            print('Duplicate groups found:', len(groups))
            total_deleted = 0
            for g in groups:
                student_id, class_section_id, attendance_date, cnt = g
                # find id to keep: latest timestamp
                keep = db.session.execute(text(
                    "SELECT id FROM attendances WHERE student_id=:s AND class_section_id=:c AND attendance_date=:d ORDER BY timestamp DESC LIMIT 1"
                ), {'s': student_id, 'c': class_section_id, 'd': attendance_date}).fetchone()
                if not keep:
                    continue
                keep_id = keep[0]
                # delete others
                res = db.session.execute(text(
                    "DELETE FROM attendances WHERE student_id=:s AND class_section_id=:c AND attendance_date=:d AND id<>:keep"
                ), {'s': student_id, 'c': class_section_id, 'd': attendance_date, 'keep': keep_id})
                # SQLAlchemy result may not expose rowcount on SQLite, approximate
                try:
                    total_deleted += res.rowcount if res.rowcount is not None else (cnt - 1)
                except Exception:
                    total_deleted += (cnt - 1)
                db.session.commit()

            print('Total deleted (approx):', total_deleted)
        except Exception as e:
            print('Exception during merge:', e)
            traceback.print_exc()
            sys.exit(1)

if __name__ == '__main__':
    main()
