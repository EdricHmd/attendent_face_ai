import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
app = create_app()
print('ENV DATABASE_URL =', os.getenv('DATABASE_URL'))
print("app.config['SQLALCHEMY_DATABASE_URI'] =", app.config.get('SQLALCHEMY_DATABASE_URI'))
