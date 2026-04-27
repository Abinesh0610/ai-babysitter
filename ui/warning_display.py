"""
ui/warning_display.py
---------------------
Spawns a separate Python process for the warning popup.
Targets a SPECIFIC monitor in a dual/multi-monitor setup by
positioning the window at the correct X offset for that monitor.
"""

import logging
import subprocess
import sys
import threading
from pathlib import Path

logger = logging.getLogger("PhoneMonitor.WarningDisplay")

_POPUP_SCRIPT = r"""
import sys
import time
import tkinter as tk
from PIL import Image, ImageTk, ImageDraw, ImageFont

image_path   = sys.argv[1]
duration     = int(sys.argv[2])
monitor_idx  = int(sys.argv[3])   # 0 = left monitor, 1 = right monitor

root = tk.Tk()
root.withdraw()
root.update_idletasks()

total_w = root.winfo_screenwidth()
sh      = root.winfo_screenheight()

# Split total width equally across monitors
# Works for 2 monitors; extend list for 3+
num_monitors = 2
mon_w = total_w // num_monitors
x_offset = monitor_idx * mon_w   # 0 for left, mon_w for right

# Position window exactly on the chosen monitor
root.geometry(f"{mon_w}x{sh}+{x_offset}+0")
root.configure(bg="black")
root.attributes("-topmost", True)
root.overrideredirect(True)
root.deiconify()
root.update_idletasks()

sw = mon_w   # our "screen" is one monitor's width

# Load & scale image
img = Image.open(image_path).convert("RGB")
iw, ih = img.size

padding_top = 70
padding     = 20
max_w = sw - padding * 2
max_h = sh - padding_top - padding

scale = min(max_w / iw, max_h / ih)
new_w = int(iw * scale)
new_h = int(ih * scale)
img = img.resize((new_w, new_h), Image.LANCZOS)

# Canvas sized to ONE monitor
canvas = Image.new("RGB", (sw, sh), (0, 0, 0))
x_off  = (sw - new_w) // 2
y_off  = padding_top + (max_h - new_h) // 2
canvas.paste(img, (x_off, y_off))

draw = ImageDraw.Draw(canvas)

# Red banner
draw.rectangle([(0, 0), (sw, padding_top - 4)], fill=(200, 0, 0))
try:
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
except Exception:
    font = ImageFont.load_default()
draw.text((20, 14), "  PUT THE PHONE DOWN AND GET BACK TO WORK!", fill=(255,255,255), font=font)

# Red border
bw = 12
draw.rectangle([(bw, bw), (sw - bw, sh - bw)], outline=(255, 0, 0), width=bw)

# Tinted (flash) version
tint         = Image.new("RGB", (sw, sh), (160, 0, 0))
tinted       = Image.blend(canvas, tint, alpha=0.22)
base_photo   = ImageTk.PhotoImage(canvas)
tinted_photo = ImageTk.PhotoImage(tinted)

lbl = tk.Label(root, image=base_photo, bg="black", bd=0)
lbl.place(x=0, y=0, width=sw, height=sh)

root.bind("<Escape>", lambda e: root.destroy())
root.bind("<q>",      lambda e: root.destroy())

deadline    = time.time() + duration
flash_state = [True]

def flash():
    if time.time() >= deadline:
        root.destroy()
        return
    flash_state[0] = not flash_state[0]
    lbl.config(image=base_photo if flash_state[0] else tinted_photo)
    root.after(350, flash)

root.after(350, flash)
root.mainloop()
"""


class WarningDisplay:
    """
    Parameters
    ----------
    monitor : int
        Which monitor to show the warning on.
        0 = left / primary monitor
        1 = right / secondary monitor
    """

    def __init__(
        self,
        image_path: str,
        display_duration: int = 5,
        monitor: int = 1,          # default: RIGHT monitor
    ):
        self.image_path      = str(Path(image_path).resolve())
        self.display_duration = display_duration
        self.monitor          = monitor
        self._active          = False
        self._lock            = threading.Lock()

        self._script_path = Path(__file__).parent / "_popup_runner.py"
        self._script_path.write_text(_POPUP_SCRIPT)
        logger.info(f"Warning popup will appear on monitor {monitor} "
                    f"({'left/primary' if monitor == 0 else 'right/secondary'})")

    def _launch(self):
        with self._lock:
            if self._active:
                logger.debug("Warning already active — skipping duplicate.")
                return
            self._active = True
        try:
            proc = subprocess.Popen(
                [sys.executable, str(self._script_path),
                 self.image_path,
                 str(self.display_duration),
                 str(self.monitor)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            _, stderr = proc.communicate()
            if proc.returncode != 0 and stderr:
                logger.error(f"Popup error:\n{stderr.decode()}")
        except Exception as exc:
            logger.error(f"Failed to launch popup: {exc}")
        finally:
            with self._lock:
                self._active = False

    def show(self):
        t = threading.Thread(target=self._launch, daemon=True)
        t.start()

    @property
    def is_active(self) -> bool:
        with self._lock:
            return self._active
