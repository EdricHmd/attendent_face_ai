import sys, os
sys.path.insert(0, os.getcwd())
from app import create_app
app = create_app()
with app.test_client() as c:
    c.post('/login', data={'username':'teacher','password':'password123'})
    r = c.post('/teacher/stop_attendance/1')
    print('stop status', r.status_code, r.get_data(as_text=True))
