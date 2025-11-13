import os
import sys

# Ensure project root is on sys.path so we can import the app package
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from flask_migrate import upgrade

app = create_app()
with app.app_context():
    print('Applying alembic migrations via flask-migrate.upgrade()')
    upgrade()
    print('Migrations applied')
