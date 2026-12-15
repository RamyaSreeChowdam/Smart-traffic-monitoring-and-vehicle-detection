import re
from dataclasses import dataclass
from threading import Lock
from typing import List, Tuple

import cv2


VEHICLE_CLASS_NAMES = {
    "car": ("Car", "car"),
    "motorcycle": ("Motorcycle", "bike"),
    "motor bike": ("Motorcycle", "bike"),
    "bike": ("Motorcycle", "bike"),
    "bus": ("Bus", "bus"),
    "truck": ("Truck", "truck"),
    "auto rickshaw": ("Auto-rickshaw", "auto_rickshaw"),
    "autorickshaw": ("Auto-rickshaw", "auto_rickshaw"),
    "tuk tuk": ("Auto-rickshaw", "auto_rickshaw"),
    "tuktuk": ("Auto-rickshaw", "auto_rickshaw"),
}


def _vehicle_class_map(model_names):
    if isinstance(model_names, dict):
        class_items = model_names.items()
    elif isinstance(model_names, (list, tuple)):
        class_items = enumerate(model_names)
    else:
        return {}
    class_map = {}
    for class_id, class_name in class_items:
        normalized_name = re.sub(r"[-_]+", " ", str(class_name).strip().lower())
        normalized_name = " ".join(normalized_name.split())
        if normalized_name in VEHICLE_CLASS_NAMES:
            class_map[int(class_id)] = VEHICLE_CLASS_NAMES[normalized_name]
    return class_map


@dataclass
class Detection:
    box: Tuple[int, int, int, int]
    category: str
    label: str
    confidence: float
    track_id: int = 0


class VehicleDetector:
    def __init__(self, model_path: str, confidence: float):
        self.model_path = model_path
        self.confidence = confidence
        self._model = None
        self._lock = Lock()

    def _load_model(self):
        if self._model is None:
            # Ultralytics downloads its official pretrained weights when the model
            # name is given and the file is not already present.
            try:
                from ultralytics import YOLO
            except ImportError as error:
                raise RuntimeError(
                    "Ultralytics is not installed. Install project dependencies with "
                    "'pip install -r requirements.txt' before running detection."
                ) from error
            self._model = YOLO(self.model_path)
        return self._model

    def detect(self, frame) -> List[Detection]:
        with self._lock:
            model = self._load_model()
            class_map = _vehicle_class_map(model.names)
            if not class_map:
                raise RuntimeError(
                    "The selected YOLO weights have no recognized vehicle classes. "
                    "Use COCO weights or train weights with supported vehicle class names."
                )
            results = model.predict(
                source=frame,
                conf=self.confidence,
                classes=list(class_map),
                verbose=False,
            )

        detections = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                class_id = int(box.cls.item())
                if class_id not in class_map:
                    continue
                x1, y1, x2, y2 = (int(value) for value in box.xyxy[0].tolist())
                label, category = class_map[class_id]
                detections.append(
                    Detection(
                        box=(x1, y1, x2, y2),
                        category=category,
                        label=label,
                        confidence=float(box.conf.item()),
                    )
                )
        return detections


def annotate_frame(frame, detections: List[Detection]):
    colors = {
        "car": (153, 94, 255),
        "bike": (255, 190, 75),
        "bus": (70, 215, 160),
        "truck": (255, 120, 115),
    }
    for detection in detections:
        x1, y1, x2, y2 = detection.box
        color = colors.get(detection.category, (153, 94, 255))
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        caption = f"{detection.label} #{detection.track_id} {detection.confidence:.0%}"
        text_y = max(y1 - 8, 18)
        cv2.putText(
            frame,
            caption,
            (x1, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2,
            cv2.LINE_AA,
        )
    return frame
