"""
Phone Monitor - Main Entry Point
Detects mobile phone usage via USB camera and displays warning.
"""

import sys
import argparse
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("logs/monitor.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("PhoneMonitor")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Phone Monitor - Detects phone usage while working"
    )
    parser.add_argument(
        "--camera", type=int, default=1,
        help="Camera device index (default: 1)"
    )
    parser.add_argument(
        "--confidence", type=float, default=0.35,
        help="Detection confidence threshold (0.0-1.0, default: 0.35)"
    )
    parser.add_argument(
        "--cooldown", type=int, default=3,
        help="Seconds between repeated warnings (default: 3)"
    )
    parser.add_argument(
        "--warning-duration", type=int, default=5,
        help="How long warning image shows in seconds (default: 5)"
    )
    parser.add_argument(
        "--no-gui", action="store_true",
        help="Run without GUI preview window (headless mode)"
    )
    parser.add_argument(
        "--model", type=str, default="yolov8m.pt",
        help="YOLO model to use (default: yolov8m.pt)"
    )
    parser.add_argument(
        "--monitor", type=int, default=1,
        help="Which monitor to show warning on: 0=left, 1=right (default: 1)"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    logger.info("=" * 50)
    logger.info("  Phone Monitor Starting Up")
    logger.info("=" * 50)
    logger.info(f"Camera index     : {args.camera}")
    logger.info(f"Confidence thresh: {args.confidence}")
    logger.info(f"Warning cooldown : {args.cooldown}s")
    logger.info(f"Warning duration : {args.warning_duration}s")
    logger.info(f"Headless mode    : {args.no_gui}")
    logger.info(f"Model            : {args.model}")
    logger.info(f"Warning monitor  : {args.monitor}")

    warning_img = Path("assets/warning.jpg")
    if not warning_img.exists():
        logger.error("Warning image not found at assets/warning.jpg")
        sys.exit(1)

    from core.detector import PhoneDetector
    from core.monitor import Monitor

    detector = PhoneDetector(
        model_path=args.model,
        confidence_threshold=args.confidence
    )

    monitor = Monitor(
        detector=detector,
        camera_index=args.camera,
        warning_image_path=str(warning_img),
        cooldown_seconds=args.cooldown,
        warning_duration=args.warning_duration,
        show_preview=not args.no_gui,
        warning_monitor=args.monitor,
    )

    try:
        logger.info("Monitor running. Press Ctrl+C or 'q' in preview to stop.")
        monitor.run()
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    finally:
        monitor.cleanup()
        logger.info("Phone Monitor shut down cleanly.")


if __name__ == "__main__":
    main()
