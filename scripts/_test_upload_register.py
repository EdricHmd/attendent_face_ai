import io, os, sys
sys.path.append(os.getcwd())

from app import create_app
from models import db, User, Student
from flask import url_for
from PIL import Image
import numpy as np

app = create_app()
with app.app_context():
    client = app.test_client()

    # ensure there's a student user created by sample data
    try:
        from models import create_sample_data
        create_sample_data()
    except Exception:
        pass

    student = Student.query.first()
    if not student:
        print('No student in DB; cannot authenticate for test')
        sys.exit(1)

    # create a simple black image
    img = Image.new('RGB', (160, 120), color=(0,0,0))
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    buf.seek(0)

    data = {'images': (buf, 'frame.jpg')}

    # Authenticate test client by setting Flask-Login session keys
    with client.session_transaction() as sess:
        # Flask-Login stores the user id in key '_user_id' as a string
        sess['_user_id'] = str(student.user_id)
        sess['_fresh'] = True

    resp = client.post('/student/upload_register', data=data, content_type='multipart/form-data')
    print('STATUS', resp.status_code)
    print(resp.get_data(as_text=True))
