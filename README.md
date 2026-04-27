# 📱 Phone Monitor

> **Detects mobile phone usage via USB camera and reminds you to get back to work.**

---

## How It Works

1. Reads frames from your USB (or built-in) camera in real time.
2. Runs **YOLOv8** object detection, looking specifically for *cell phones* (COCO class 67).
3. When a phone is detected with sufficient confidence, a **fullscreen warning image** pops up.
4. A cooldown timer prevents the warning from firing on every single frame.

---

## Package Structure

```
phone_monitor/
├── main.py                  ← Entry point (run this)
├── requirements.txt
├── README.md
│
├── assets/
│   └── warning.jpg          ← Warning image shown on detection
│
├── core/
│   ├── __init__.py
│   ├── detector.py          ← YOLOv8 phone detection wrapper
│   └── monitor.py           ← Camera loop + detection orchestration
│
├── ui/
│   ├── __init__.py
│   └── warning_display.py   ← Fullscreen warning overlay (threaded)
│
└── logs/
    └── monitor.log          ← Auto-created on first run
```

---

## Setup

### 1. Prerequisites
- Python 3.10+
- A USB camera (or built-in webcam)

### 2. Install dependencies
```bash
cd phone_monitor
pip install -r requirements.txt
```

> On first run, `ultralytics` will automatically download the YOLOv8 nano weights (~6 MB).

### 3. Run
```bash
python main.py
```

---

## CLI Options

```
usage: main.py [-h] [--camera CAMERA] [--confidence CONFIDENCE]
               [--cooldown COOLDOWN] [--warning-duration WARNING_DURATION]
               [--no-gui] [--model MODEL]

options:
  --camera INT            Camera device index (default: 0)
  --confidence FLOAT      Detection confidence threshold 0.0–1.0 (default: 0.5)
  --cooldown INT          Seconds between repeated warnings (default: 3)
  --warning-duration INT  Seconds the warning image stays visible (default: 5)
  --no-gui                Headless mode — no camera preview window
  --model STR             YOLOv8 model weights (default: yolov8n.pt)
```

### Examples

```bash
# Use camera index 1, stricter confidence
python main.py --camera 1 --confidence 0.65

# Headless server / no monitor attached
python main.py --no-gui

# More accurate (but slower) model
python main.py --model yolov8s.pt

# Aggressive: warn every 2 seconds, show image for 8 seconds
python main.py --cooldown 2 --warning-duration 8
```

---

## Preview Window Controls

| Key | Action |
|-----|--------|
| `Q` | Quit the monitor |
| `Esc` | Quit the monitor |

The preview window shows live bounding boxes around detected phones and a status badge in the top-left corner.

---

## Swapping the Warning Image

Replace `assets/warning.jpg` with any image you like. The display module will auto-scale it to fill the screen.

---

## Model Options (YOLOv8)

| Model | Speed | Accuracy |
|-------|-------|----------|
| `yolov8n.pt` | ⚡ Fastest | Good |
| `yolov8s.pt` | Fast | Better |
| `yolov8m.pt` | Medium | Best for most use cases |
| `yolov8l.pt` | Slow | High accuracy |

All models auto-download on first use.

---

## Troubleshooting

**Camera not found**
```
RuntimeError: Cannot open camera at index 0
```
Try `--camera 1` or `--camera 2`. On Linux you can list cameras with `ls /dev/video*`.

**CUDA / GPU errors**
The default CPU inference is sufficient for real-time phone detection. If you have a GPU, `ultralytics` will use it automatically.

**Warning image doesn't appear**
Make sure `assets/warning.jpg` exists. The app will error on startup if it's missing.
