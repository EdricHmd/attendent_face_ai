# ...existing code...
import sys
from pathlib import Path

# đảm bảo project root trong sys.path
proj_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(proj_root))

from app import create_app
from models import create_sample_data

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        create_sample_data()
        print("Sample data created")