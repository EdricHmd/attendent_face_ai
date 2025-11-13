#!/usr/bin/env python3
"""
Populate `attendance_date` from `timestamp` where missing and remove duplicate
attendance rows so only one record per (student_id, class_section_id, attendance_date)
remains. This script performs destructive deletes in-place.

Run with the project's Python interpreter (use the .venv one):
  .\.venv\Scripts\python.exe scripts\dedupe_attendances.py
"""
import sys
import os
import traceback
from datetime import date

# ensure project root importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

def main():
    try:
        from app import create_app
        from models import db, Attendance
        from sqlalchemy import text
    except Exception as e:
        print('Import failure:', e)
        traceback.print_exc()
        sys.exit(2)

    app = create_app()
    with app.app_context():
        try:
            # Process rows with NULL attendance_date one-by-one to avoid UNIQUE constraint
            rows = db.session.execute(text("SELECT id, student_id, class_section_id, timestamp FROM attendances WHERE attendance_date IS NULL")).fetchall()
            print('Null attendance_date rows found:', len(rows))
            deleted = 0
            updated = 0
            for r in rows:
                aid, student_id, class_section_id, ts = r
                if not ts:
                    # if no timestamp, skip deletion (or set to today)
                    dt = date.today()
                else:
                    dt = ts.split(' ')[0] if isinstance(ts, str) else ts.date()

                # check if an attendance already exists for this student/class/date
                existing = db.session.execute(text(
                    "SELECT id FROM attendances WHERE student_id=:s AND class_section_id=:c AND attendance_date=:d"
                ), {'s': student_id, 'c': class_section_id, 'd': dt}).fetchone()

                if existing:
                    # delete this duplicate row
                    db.session.execute(text("DELETE FROM attendances WHERE id=:id"), {'id': aid})
                    db.session.commit()
                    deleted += 1
                else:
                    # update this row to set attendance_date
                    db.session.execute(text("UPDATE attendances SET attendance_date=:d WHERE id=:id"), {'d': dt, 'id': aid})
                    db.session.commit()
                    updated += 1

            print('Rows updated:', updated, 'Rows deleted:', deleted)

            # Final sanity: remove any remaining exact duplicates (should be none)
            final_dups = db.session.execute(text(
                "SELECT student_id, class_section_id, attendance_date, COUNT(*) as cnt FROM attendances GROUP BY student_id, class_section_id, attendance_date HAVING cnt>1"
            )).fetchall()
            if final_dups:
                print('Warning: still duplicate groups after pass:', len(final_dups))
            else:
                print('No duplicate groups remain')

        except Exception as e:
            print('Exception during dedupe:', e)
            traceback.print_exc()
            sys.exit(1)

if __name__ == '__main__':
    main()
