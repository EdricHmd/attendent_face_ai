import argparse
import csv
import json
import glob
import os
from datetime import datetime
from statistics import mean
from typing import List

import logging
import cv2
import numpy as np
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import Config
from ai.utils import load_yolo_model, detect_faces_yolo, get_face_encodings
from models import db, Student


logger = logging.getLogger(__name__)


def average_vectors(vectors: List[List[float]]) -> List[float]:
    arr = np.array(vectors, dtype=float)
    return arr.mean(axis=0).astype(float).tolist()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--student_id", type=int, required=True)
    parser.add_argument("--duration", type=int, default=10)
    parser.add_argument("--save-db", dest="save_db", type=lambda x: str(x).lower() in {"1","true","yes"}, default=True)
    args = parser.parse_args()

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    # Initialize YOLO model
    try:
        model = load_yolo_model(Config.YOLO_MODEL_PATH)
    except Exception as e:
        logger.exception("Failed to load YOLO model: %s", e)
        return

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        logger.error("Cannot open camera")
        return

    embeddings: List[List[float]] = []
    start_time = datetime.now()

    while (datetime.now() - start_time).seconds < args.duration:
        ret, frame = cap.read()
        if not ret:
            break
        boxes = detect_faces_yolo(model, frame)
        for (x1, y1, x2, y2) in boxes:
            face = frame[y1:y2, x1:x2]
            enc = get_face_encodings(face)
            if enc:
                embeddings.append(enc)
        cv2.imshow("Register Face", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    # Prepare status info
    status = {"ok": False, "student_id": args.student_id, "num_frames": len(embeddings), "saved": False, "message": ""}

    if not embeddings:
        logger.info("No embeddings captured")
        status["message"] = "No face embeddings captured"
        # write status file and exit
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(os.path.join(Config.UPLOAD_FOLDER, f"register_status_{args.student_id}_{ts}.json"), "w", encoding="utf-8") as f:
            json.dump(status, f)
        return

    avg_embedding = average_vectors(embeddings)

    # Save to DB
    if args.save_db:
        # Use app context for db
        from app import create_app
        app = create_app()
        with app.app_context():
            student = Student.query.get(args.student_id)
            if not student:
                logger.error("Student not found: %s", args.student_id)
                status["message"] = "Student not found"
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                with open(os.path.join(Config.UPLOAD_FOLDER, f"register_status_{args.student_id}_{ts}.json"), "w", encoding="utf-8") as f:
                    json.dump(status, f)
                return

            # Prevent duplicate face across different accounts
            from ai.face_attendance import euclidean_distance  # reuse
            dup_owner_id = None
            best_dist = 1e9
            for other in Student.query.all():
                vec = other.get_embedding()
                if not vec:
                    continue
                d = euclidean_distance(avg_embedding, vec)
                if d < best_dist:
                    best_dist = d
                    dup_owner_id = other.id

            # If closest match is another user and very close, block
            if dup_owner_id is not None and dup_owner_id != student.id and best_dist <= 0.45:
                status["message"] = f"Face already registered to student {dup_owner_id} (dist={best_dist:.3f})"
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                with open(os.path.join(Config.UPLOAD_FOLDER, f"register_status_{args.student_id}_{ts}.json"), "w", encoding="utf-8") as f:
                    json.dump(status, f)
                return

            # Overwrite or set own embedding
            student.set_embedding(avg_embedding)
            db.session.commit()
            logger.info("Saved embedding to DB for student %s", student.id)
            status["saved"] = True

    # Save metadata CSV
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(Config.UPLOAD_FOLDER, f"register_meta_{args.student_id}_{ts}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["student_id", "timestamp", "num_frames", "embedding_dim"])
        writer.writerow([args.student_id, ts, len(embeddings), len(avg_embedding)])
    logger.info("Saved metadata: %s", csv_path)

    # Write final status JSON
    status["ok"] = True
    status["message"] = "Registered successfully"
    with open(os.path.join(Config.UPLOAD_FOLDER, f"register_status_{args.student_id}_{ts}.json"), "w", encoding="utf-8") as f:
        json.dump(status, f)


if __name__ == "__main__":
    main()
