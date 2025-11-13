"""Small helper to download the YOLO face model if absent.

Usage:
    python scripts/download_model.py --url <model_url> --dest models/yolov8n-face.pt
"""
import argparse
import os
import logging

logger = logging.getLogger(__name__)


def download(url: str, dest: str) -> None:
    try:
        import requests
    except Exception:
        logger.error("requests not installed; run pip install requests")
        return

    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        logger.info("Model already exists at %s", dest)
        return

    logger.info("Downloading model from %s to %s", url, dest)
    r = requests.get(url, stream=True)
    r.raise_for_status()
    total = r.headers.get('content-length')
    with open(dest, 'wb') as f:
        for chunk in r.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
    logger.info("Download complete")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--dest", default="models/yolov8n-face.pt")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    download(args.url, args.dest)


if __name__ == "__main__":
    main()
