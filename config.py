import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    MONGODB_URI = os.environ.get("MONGODB_URI")
    MONGODB_DATABASE = os.environ.get("MONGODB_DATABASE", "nexaflow_traffic")
    DATABASE_PATH = Path(os.environ.get("TRAFFIC_DATABASE", BASE_DIR / "database" / "traffic.db"))
    UPLOAD_FOLDER = Path(os.environ.get("TRAFFIC_UPLOAD_FOLDER", BASE_DIR / "instance" / "uploads"))
    PROCESSED_FOLDER = Path(os.environ.get("TRAFFIC_PROCESSED_FOLDER", BASE_DIR / "instance" / "processed"))
    MODEL_PATH = os.environ.get("YOLO_MODEL", "yolov8n.pt")
    CONFIDENCE_THRESHOLD = float(os.environ.get("YOLO_CONFIDENCE", "0.35"))
    LOW_TRAFFIC_MAX = int(os.environ.get("LOW_TRAFFIC_MAX", "5"))
    MEDIUM_TRAFFIC_MAX = int(os.environ.get("MEDIUM_TRAFFIC_MAX", "15"))
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024
    ALLOWED_VIDEO_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}
    SNAPSHOT_INTERVAL_SECONDS = 5
