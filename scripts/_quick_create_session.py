from pathlib import Path
import sys
PROJ = Path(__file__).resolve().parents[1]
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from app import create_app
from models import db, AttendanceSession, ClassSection
from datetime import date

app = create_app()
with app.app_context():
    cs = ClassSection.query.first()
    print('class_section', cs.id if cs else None)
    s = AttendanceSession(class_section_id=cs.id, session_number=123, session_date=date.today(), time_bucket='morning')
    try:
        db.session.add(s)
        db.session.commit()
        print('created session id', s.id)
    except Exception as e:
        import traceback
        print('commit failed', type(e).__name__, str(e))
        traceback.print_exc()
        try:
            db.session.rollback()
        except Exception:
            pass
