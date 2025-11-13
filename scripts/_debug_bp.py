#!/usr/bin/env python3
import os, sys

sys.path.append(os.getcwd())

from app import create_app
from models import BackgroundProcess

app = create_app()

with app.app_context():
    rows = BackgroundProcess.query.filter_by(proc_type='register').order_by(BackgroundProcess.started_at.desc()).limit(10).all()
    if not rows:
        print('NO_REGISTER_ROWS')
    else:
        for r in rows:
            print('ID', r.id, 'PID', r.pid, 'TARGET', r.target_id, 'STATUS', r.status, 'STARTED', getattr(r, 'started_at', None), 'CMD', getattr(r, 'command', None))
