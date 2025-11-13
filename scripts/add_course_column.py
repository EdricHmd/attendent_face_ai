import os
import shutil
import sqlite3
from datetime import datetime

candidates = ["app.db", os.path.join("instance", "app.db")]
found = False
now = datetime.now().strftime("%Y%m%d_%H%M%S")

for dbpath in candidates:
    if os.path.exists(dbpath):
        found = True
        bak = f"{dbpath}.bak_{now}"
        try:
            shutil.copy(dbpath, bak)
            print(f"Backed up {dbpath} -> {bak}")
        except Exception as e:
            print(f"Failed to back up {dbpath}: {e}")
            print("Aborting for safety.")
            raise

        try:
            conn = sqlite3.connect(dbpath)
            cur = conn.cursor()
            cur.execute("PRAGMA table_info('courses')")
            cols = [r[1] for r in cur.fetchall()]
            if 'number_of_sessions' in cols:
                print(f"{dbpath}: column 'number_of_sessions' already exists; skipping")
            else:
                cur.execute("ALTER TABLE courses ADD COLUMN number_of_sessions INTEGER NOT NULL DEFAULT 6")
                conn.commit()
                print(f"{dbpath}: added column 'number_of_sessions' with default 6")
        except Exception as e:
            print(f"Error modifying {dbpath}: {e}")
            raise
        finally:
            try:
                conn.close()
            except Exception:
                pass

if not found:
    print("No candidate database file found (checked: app.db, instance/app.db).")
    raise SystemExit(1)

print("Done.")
