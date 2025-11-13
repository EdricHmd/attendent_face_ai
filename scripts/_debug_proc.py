#!/usr/bin/env python3
import os
import sys
sys.path.append(os.getcwd())

from app import create_app
from models import BackgroundProcess
import psutil

app = create_app()

with app.app_context():
    rows = BackgroundProcess.query.order_by(BackgroundProcess.started_at.desc()).limit(20).all()
    if not rows:
        print('NO_BP_ROWS')
    for r in rows:
        info = {
            'id': r.id,
            'pid': r.pid,
            'proc_type': r.proc_type,
            'target_id': r.target_id,
            'status': r.status,
            'started_at': getattr(r, 'started_at', None),
            'command': getattr(r, 'command', None)
        }
        try:
            p = psutil.Process(r.pid)
            info['is_running'] = p.is_running()
            try:
                info['cmdline'] = p.cmdline()
            except Exception as e:
                info['cmdline'] = f'ERROR_CMDLINE: {e}'
        except Exception as e:
            info['is_running'] = False
            info['cmdline'] = None
        print(info)
