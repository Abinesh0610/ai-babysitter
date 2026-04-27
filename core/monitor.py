"""
core/monitor.py
---------------
Main monitoring loop: reads frames from the USB camera,
feeds them to PhoneDetector, and triggers the warning overlay
when a phone is detected.

Uses tkinter for display (no GTK dependency required).
"""

import logging
import time
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from core.detector import PhoneDetector, Detection
from ui.warning_display import WarningDisplay

logger = logging.getLogger("PhoneMonitor.Monitor")


class Monitor:
    def __init__(
        self,
        detector: PhoneDetector,
        camera_index: int = 0,
        warning_image_path: str = "assets/warning.jpg",
        cooldown_seconds: int = 3,
        warning_duration: int = 5,
        show_preview: bool = True,
        warning_monitor: int = 1,
    ):
        self.detector = detector
        self.camera_index = camera_index
        self.warning_image_path = warning_image_path
        self.cooldown_seconds = cooldown_seconds
        self.warning_duration = warning_duration
        self.show_preview = show_preview
        self.warning_monitor = warning_monitor

        self._cap: Optional[cv2.VideoCapture] = None
        self._last_warning_time: float = 0.0
        self._stats = {
            "frames_processed": 0,
            "detections_total": 0,
            "warnings_shown": 0,
        }

        if not Path(warning_image_path).exists():
            raise FileNotFoundError(f"Warning image not found: {warning_image_path}")

        self._warning_display = WarningDisplay(
            monitor=warning_monitor,
            image_path=warning_image_path,
            display_duration=warning_duration,
        )

        self._tk_root = None
        self._tk_label = None
        self._tk_status = None
        self._stop_flag = False

        if self.show_preview:
            self._init_tk_preview()

    def _init_tk_preview(self):
        try:
            import tkinter as tk
            from PIL import Image, ImageTk

            self._tk = tk
            self._ImageTk = ImageTk
            self._Image = Image

            self._tk_root = tk.Tk()
            self._tk_root.title("Phone Monitor — Press Q or close window to quit")
            self._tk_root.configure(bg="#1a1a1a")
            self._tk_root.protocol("WM_DELETE_WINDOW", self._on_close)

            self._tk_status = tk.Label(
                self._tk_root,
                text="Initialising…",
                font=("Courier", 13, "bold"),
                bg="#1a1a1a",
                fg="#00ff88",
                pady=6,
            )
            self._tk_status.pack(fill="x")

            self._tk_label = tk.Label(self._tk_root, bg="#1a1a1a")
            self._tk_label.pack()

            self._tk_root.bind("<q>", lambda e: self._on_close())
            self._tk_root.bind("<Escape>", lambda e: self._on_close())

            logger.info("Tkinter preview window created.")
        except ImportError:
            logger.warning(
                "pillow not installed — disabling preview. "
                "Install with: pip install pillow"
            )
            self.show_preview = False
            self._tk_root = None

    def _on_close(self):
        self._stop_flag = True

    def _update_preview(self, frame: np.ndarray, detections: list, phone_found: bool):
        if self._tk_root is None or self._tk_label is None:
            return
        try:
            display = frame.copy()
            for det in detections:
                x1, y1, x2, y2 = det.bbox
                cv2.rectangle(display, (x1, y1), (x2, y2), (0, 0, 220), 2)
                label = f"Phone {det.confidence:.0%}"
                cv2.putText(display, label, (x1 + 2, y1 - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 220), 2)

            h, w = display.shape[:2]
            if w > 960:
                scale = 960 / w
                display = cv2.resize(display, (960, int(h * scale)))

            rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
            pil_img = self._Image.fromarray(rgb)
            tk_img = self._ImageTk.PhotoImage(image=pil_img)
            self._tk_label.config(image=tk_img)
            self._tk_label.image = tk_img

            status = (
                f"⚠  PHONE DETECTED  |  warnings: {self._stats['warnings_shown']}"
                if phone_found
                else f"✓ Working fine  |  frames: {self._stats['frames_processed']}  "
                     f"warnings: {self._stats['warnings_shown']}"
            )
            fg = "#ff3333" if phone_found else "#00ff88"
            self._tk_status.config(text=status, fg=fg)
            self._tk_root.update()
        except Exception as exc:
            logger.debug(f"Preview update error: {exc}")

    def _open_camera(self):
        logger.info(f"Opening camera {self.camera_index} …")
        self._cap = cv2.VideoCapture(self.camera_index)
        if not self._cap.isOpened():
            raise RuntimeError(
                f"Cannot open camera at index {self.camera_index}. "
                "Check that a USB camera is connected."
            )
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        logger.info("Camera opened successfully.")

    def _read_frame(self) -> Optional[np.ndarray]:
        if self._cap is None:
            return None
        ret, frame = self._cap.read()
        if not ret:
            logger.warning("Failed to read frame from camera.")
            return None
        return frame

    def _cooldown_expired(self) -> bool:
        return (time.time() - self._last_warning_time) >= self.cooldown_seconds

    def _trigger_warning(self):
        self._last_warning_time = time.time()
        self._stats["warnings_shown"] += 1
        logger.warning(
            f"📱 Phone detected! Showing warning "
            f"(total: {self._stats['warnings_shown']})"
        )
        self._warning_display.show()

    def run(self):
        self._open_camera()
        logger.info("Monitoring started. Watching for phone usage …")

        while not self._stop_flag:
            frame = self._read_frame()
            if frame is None:
                time.sleep(0.05)
                continue

            self._stats["frames_processed"] += 1
            detections = self.detector.detect(frame)
            phone_found = len(detections) > 0

            if phone_found:
                self._stats["detections_total"] += 1
                if self._cooldown_expired():
                    self._trigger_warning()

            if self.show_preview and self._tk_root:
                self._update_preview(frame, detections, phone_found)
            else:
                if self._stats["frames_processed"] % 100 == 0:
                    logger.info(
                        f"Frames: {self._stats['frames_processed']}  "
                        f"Detections: {self._stats['detections_total']}  "
                        f"Warnings: {self._stats['warnings_shown']}"
                    )

    def cleanup(self):
        if self._cap:
            self._cap.release()
        if self._tk_root:
            try:
                self._tk_root.destroy()
            except Exception:
                pass
        logger.info(f"Session stats: {self._stats}")
