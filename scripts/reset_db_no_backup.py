#!/usr/bin/env python3
"""
Reset the application's SQLite database in-place (no backup).

This script imports the Flask app, drops all tables, recreates them and
calls `create_sample_data()` from `models` to populate initial rows.

Run with the project's Python interpreter (use the .venv one).
"""
import sys
import traceback
from pathlib import Path

# Ensure project root is on sys.path so `import app` works when running from scripts/
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

def main():
    try:
        from app import create_app
        from models import db, create_sample_data
    except Exception as e:
        print('Import failure:', e)
        traceback.print_exc()
        sys.exit(2)

    app = create_app()
    with app.app_context():
        try:
            db.drop_all()
            print('db.drop_all: OK')
        except Exception as e:
            print('db.drop_all: Exception:', e)
            traceback.print_exc()

        try:
            db.create_all()
            print('db.create_all: OK')
        except Exception as e:
            print('db.create_all: Exception:', e)
            traceback.print_exc()
            sys.exit(1)

        try:
            create_sample_data()
            print('create_sample_data: OK')
        except Exception as e:
            print('create_sample_data: Exception:', e)
            traceback.print_exc()

    print('Reset completed')


if __name__ == '__main__':
    main()
