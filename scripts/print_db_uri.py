from app import create_app
app = create_app()
print('SQLALCHEMY_DATABASE_URI =', app.config.get('SQLALCHEMY_DATABASE_URI'))
from models import db
with app.app_context():
    try:
        engine = db.get_engine()
    except Exception:
        engine = db.engine
    print('Engine URL =', engine.url)
