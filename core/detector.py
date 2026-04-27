"""
core/detector.py
----------------
Phone detection using YOLOv8m (medium — much better accuracy than nano).

Also applies multi-scale inference and a lower confidence threshold
so it catches phones at angles, partially visible, dark-screened, etc.

COCO class 67 = 'cell phone'
"""

import logging
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np

logger = logging.getLogger("PhoneMonitor.Detector")

CELL_PHONE_CLASS_ID = 67

# Use medium model — ~50MB, far more accurate than nano on real-world phones
DEFAULT_MODEL = "yolov8m.pt"


@dataclass
class Detection:
    confidence: float
    bbox: Tuple[int, int, int, int]   # x1, y1, x2, y2
    timestamp: float = field(default_factory=time.time)

    @property
    def center(self) -> Tuple[int, int]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    @property
    def area(self) -> int:
        x1, y1, x2, y2 = self.bbox
        return (x2 - x1) * (y2 - y1)


class PhoneDetector:
    """
    YOLOv8-based phone detector with improved real-world accuracy.

    Improvements over the basic version
    ------------------------------------
    * Uses yolov8m.pt (medium) instead of nano — much better at detecting
      phones held at angles, in low light, partially occluded, dark-screened.
    * imgsz=640  — standard input size for best accuracy/speed balance.
    * augment=True — test-time augmentation (flips + scales), catches more poses.
    * Lower default confidence (0.35) so subtle detections aren't missed;
      still filterable by the caller.
    * iou=0.45   — slightly relaxed NMS to avoid dropping valid boxes.
    """

    def __init__(
        self,
        model_path: str = DEFAULT_MODEL,
        confidence_threshold: float = 0.35,   # lower = catch more phones
        device: Optional[str] = None,
        use_augmentation: bool = True,
    ):
        self.confidence_threshold = confidence_threshold
        self.use_augmentation = use_augmentation
        self._model = None
        self._model_path = model_path
        self._device = device
        self._load_model()

    def _load_model(self) -> None:
        try:
            from ultralytics import YOLO
            logger.info(f"Loading YOLO model: {self._model_path}  (auto-downloads if needed)")
            self._model = YOLO(self._model_path)
            if self._device:
                self._model.to(self._device)
            logger.info("Model loaded successfully.")
        except ImportError:
            raise ImportError("Run: pip install ultralytics")
        except Exception as exc:
            logger.error(f"Model load failed: {exc}")
            raise

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run inference on a BGR frame and return all phone detections.

        Uses test-time augmentation when enabled for better coverage of
        difficult poses (phone face-down, at 90°, partially behind hand).
        """
        if self._model is None:
            return []

        try:
            results = self._model(
                frame,
                conf=self.confidence_threshold,
                classes=[CELL_PHONE_CLASS_ID],
                imgsz=640,
                iou=0.45,
                augment=self.use_augmentation,   # TTA — flips + multi-scale
                verbose=False,
            )
        except Exception as exc:
            logger.warning(f"Inference error: {exc}")
            return []

        detections: List[Detection] = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf < self.confidence_threshold:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detections.append(Detection(confidence=conf, bbox=(x1, y1, x2, y2)))

        detections.sort(key=lambda d: d.confidence, reverse=True)
        return detections

    def phone_detected(self, frame: np.ndarray) -> bool:
        return len(self.detect(frame)) > 0
