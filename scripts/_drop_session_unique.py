from pathlib import Path
import sys
PROJ = Path(__file__).resolve().parents[1]
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from app import create_app
from models import db
from sqlalchemy import text

app = create_app()
with app.app_context():
    conn = db.session.connection()
    rows = conn.execute(text("PRAGMA index_list('attendance_sessions')"))
    idxs = rows.fetchall()
    print('indexes:', idxs)
    # try drop known names
    for name in ['uq_session_per_class_per_day_bucket']:
        try:
            conn.execute(text(f"DROP INDEX IF EXISTS {name}"))
            print('dropped index', name)
        except Exception as e:
            print('drop failed', name, e)
    # print after
    rows2 = conn.execute(text("PRAGMA index_list('attendance_sessions')"))
    after = rows2.fetchall()
    print('after indexes:', after)
    # inspect columns of autoindexes
    for row in after:
        name = row[1]
        cols = conn.execute(text(f"PRAGMA index_info('{name}')")).fetchall()
        print('index', name, 'cols:', cols)
    db.session.commit()
