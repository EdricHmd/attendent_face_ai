import os, sys
sys.path.append(os.getcwd())
from app import create_app
from models import db, Student

app = create_app()
with app.app_context():
    s = Student.query.first()
    if not s:
        print('No student found in DB')
    else:
        emb = s.get_embedding()
        if emb:
            print('Student', s.id, 'has embedding length', len(emb))
            print('First 5 values:', emb[:5])
        else:
            print('Student', s.id, 'has NO embedding')
