"""Apply schema changes that add has_start_attendance and has_end_attendance to attendance_sessions
and drop the unique constraint for (class_section_id, session_date, time_bucket).

This script is idempotent and safe for SQLite and basic SQLAlchemy engines.
Run from project root inside your virtualenv:

    py -3 scripts\apply_session_flags_schema.py

"""
import sys
import os
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

# Ensure project root is on sys.path so `from config import Config` works when
# running the script from the scripts/ directory or from elsewhere.
SCRIPT_DIR = os.path.dirname(__file__)
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

try:
    from config import Config
except Exception:
    Config = None


def main():
    # use Flask SQLALCHEMY_DATABASE_URI from Config if available; fallback to env var
    db_url = None
    if Config is not None:
        db_url = getattr(Config, 'SQLALCHEMY_DATABASE_URI', None)
    if not db_url:
        db_url = os.getenv('DATABASE_URL') or os.getenv('SQLALCHEMY_DATABASE_URI')
    if not db_url:
        # fallback to default sqlite used by config.py
        db_url = 'sqlite:///app.db'
        print("No DB URL found in Config or env; falling back to", db_url)

    try:
        engine = create_engine(db_url)
    except Exception as e:
        print('Failed to create engine. Is SQLAlchemy installed? Error:', e)
        return
    with engine.begin() as conn:
        # detect dialect
        dialect = engine.dialect.name
        print('Connected to', dialect)

        # Add columns if not exists (SQLite supports ADD COLUMN; other DBs will also accept if missing)
        try:
            if dialect == 'sqlite':
                # check if table exists
                t = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='attendance_sessions'")).fetchall()
                if not t:
                    print("attendance_sessions table not found - creating minimal table")
                    conn.execute(text(
                        """
                        CREATE TABLE attendance_sessions (
                            id INTEGER PRIMARY KEY,
                            class_section_id INTEGER NOT NULL,
                            session_number INTEGER NOT NULL DEFAULT 1,
                            session_date DATE NOT NULL,
                            time_bucket VARCHAR(16) NOT NULL,
                            started_at DATETIME NOT NULL,
                            ended_at DATETIME,
                            created_by INTEGER,
                            has_start_attendance BOOLEAN DEFAULT 0 NOT NULL,
                            has_end_attendance BOOLEAN DEFAULT 0 NOT NULL
                        )
                        """
                    ))
                # check table info
                res = conn.execute(text("PRAGMA table_info('attendance_sessions')")).fetchall()
                cols = [r[1] for r in res]
                if 'has_start_attendance' not in cols:
                    print('Adding column has_start_attendance')
                    conn.execute(text("ALTER TABLE attendance_sessions ADD COLUMN has_start_attendance BOOLEAN DEFAULT 0 NOT NULL"))
                else:
                    print('has_start_attendance already exists')
                if 'has_end_attendance' not in cols:
                    print('Adding column has_end_attendance')
                    conn.execute(text("ALTER TABLE attendance_sessions ADD COLUMN has_end_attendance BOOLEAN DEFAULT 0 NOT NULL"))
                else:
                    print('has_end_attendance already exists')

                # Drop unique index if exists - SQLite uses index name created earlier 'uq_session_per_class_per_day_bucket' as constraint name
                # We created unique constraint originally which became an index named uq_session_per_class_per_day_bucket
                try:
                    idxs = conn.execute(text("PRAGMA index_list('attendance_sessions')")).fetchall()
                    idx_names = [r[1] for r in idxs]
                    if 'uq_session_per_class_per_day_bucket' in idx_names:
                        print('Dropping unique index uq_session_per_class_per_day_bucket')
                        conn.execute(text("DROP INDEX IF EXISTS uq_session_per_class_per_day_bucket"))
                    else:
                        print('Unique index not present or already removed')
                except Exception as e:
                    print('Failed to inspect/drop index:', e)

            else:
                # Generic attempt for other DBs: add columns and drop constraint by name
                # Add columns safely using ALTER TABLE ADD COLUMN
                try:
                    conn.execute(text("ALTER TABLE attendance_sessions ADD COLUMN has_start_attendance BOOLEAN DEFAULT FALSE NOT NULL"))
                    print('Added has_start_attendance')
                except OperationalError:
                    print('has_start_attendance may already exist or cannot be added')
                try:
                    conn.execute(text("ALTER TABLE attendance_sessions ADD COLUMN has_end_attendance BOOLEAN DEFAULT FALSE NOT NULL"))
                    print('Added has_end_attendance')
                except OperationalError:
                    print('has_end_attendance may already exist or cannot be added')
                # Attempt drop constraint - name used in migration may differ by DB, so this is best-effort
                try:
                    conn.execute(text("ALTER TABLE attendance_sessions DROP CONSTRAINT uq_session_per_class_per_day_bucket"))
                    print('Dropped unique constraint')
                except Exception:
                    print('Could not drop unique constraint automatically; please check DB and drop manually if required')

        except Exception as e:
            print('Schema change failed:', e)

if __name__ == '__main__':
    main()
