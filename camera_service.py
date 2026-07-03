"""
Camera Service

Continuously captures frames from the Raspberry Pi camera and saves
the latest frame as shared_frame.jpg. Acts as the producer.
"""
import time
from pathlib import Path

import cv2
from picamera2 import Picamera2

PROJECT_ROOT = Path(__file__).resolve().parent
SHARED_FRAME = PROJECT_ROOT / "shared_frame.jpg"

cam = Picamera2()
cam.preview_configuration.main.size = (640, 480)
cam.preview_configuration.main.format = "RGB888"
cam.configure("preview")
cam.start()

print("Camera service running... Press Ctrl+C to stop.")

while True:
    try:
        frame = cam.capture_array()
        if frame is not None:
            cv2.imwrite(str(SHARED_FRAME), frame)
        time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nCamera service stopped.")
        break
    except Exception as e:
        print(f"Error capturing frame: {e}")

cam.close()
