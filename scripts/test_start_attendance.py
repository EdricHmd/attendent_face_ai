import sys
import os
sys.path.insert(0, os.getcwd())
from app import create_app

app = create_app()

with app.test_client() as c:
    # login as teacher (sample data uses username 'teacher' and password 'password123')
    login = c.post('/login', data={'username': 'teacher', 'password': 'password123'})
    print('login status', login.status_code, login.data[:200])
    r = c.post('/teacher/start_attendance/1')
    print('start status', r.status_code, r.get_data(as_text=True))
